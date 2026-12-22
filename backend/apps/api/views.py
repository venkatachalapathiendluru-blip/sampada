from datetime import timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.contrib.auth import authenticate, get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncMonth
from django.http import FileResponse
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import CustomerProfile, ensure_customer_profile
from apps.cashback.calculator import (
    DEFAULT_COOLING_PERIOD_MONTHS,
    DEFAULT_INSTALMENT_COUNT,
    DEFAULT_TOTAL_PERCENTAGE,
    CalculatorError,
    compute_plan,
    serialize_plan,
)
from apps.cashback.models import CashbackFundingAllocation, CashbackInstalment, CashbackSchedule
from apps.cashback.services import (
    approve_instalment,
    approve_reversal,
    record_disbursement,
    generate_schedule,
    mark_due,
    request_reversal,
    submit_for_approval,
    record_funding,
)
from apps.compliance.models import CashbackPlan
from apps.compliance.services import (
    activate_cashback_plan,
    create_cashback_plan_version,
    deactivate_cashback_plan,
    grant_cashback_approval,
)
from apps.crm.models import Enquiry, Lead, LeadActivity, LeadAssignment, SiteVisit
from apps.crm.services import add_activity, assign_lead, schedule_site_visit
from apps.partners.models import AgentProfile, CommissionEntry, Developer, Partnership, PartnershipInventory, Referral
from apps.projects.models import Project
from apps.purchases.models import (
    CustomerPurchase,
    PurchaseApplication,
    PurchaseDocument,
    PurchasePayment,
    PurchasePaymentReceipt,
)
from apps.purchases.services import (
    approve_purchase,
    approve_purchase_payment_reversal,
    record_purchase_payment,
    reject_purchase,
    reject_purchase_payment,
    request_purchase_payment_reversal,
    review_purchase,
    submit_application,
    verify_purchase_document,
    verify_purchase_payment,
)
from apps.reporting.models import AccountStatement, FinancialLedgerEntry, ReconciliationRecord
from apps.reporting.services import reconcile_record
from apps.transactions.models import PaymentRecord

from .permissions import (
    IsAccountsOrAdmin,
    IsAccountsOrOwner,
    IsAdminRole,
    IsAgent,
    IsCashbackOps,
    IsCustomer,
    IsDocumentReviewer,
    IsDeveloper,
    IsLeadViewer,
    IsOwnerRole,
    IsPaymentRecorder,
    IsReportingOps,
    IsSalesOrAdmin,
    IsStaffRole,
)
from .serializers import (
    AccountStatementSerializer,
    CustomerProfileSerializer,
    ApprovalRecordSerializer,
    CalculatorInputSerializer,
    CashbackInstalmentSerializer,
    CashbackPlanAdminSerializer,
    CashbackPlanCreateSerializer,
    CashbackPlanPublicSerializer,
    CashbackScheduleSerializer,
    CommissionEntrySerializer,
    CustomerPurchaseSerializer,
    EnquirySerializer,
    LeadSerializer,
    LeadActivitySerializer,
    LeadAssignmentSerializer,
    PaymentRecordSerializer,
    PartnershipInventorySerializer,
    PartnershipSerializer,
    ProjectPublicSerializer,
    PurchaseApplicationCreateSerializer,
    PurchaseApplicationSerializer,
    PurchaseDocumentSerializer,
    PurchasePaymentReceiptSerializer,
    PurchasePaymentSerializer,
    ReconciliationRecordSerializer,
    ReferralSerializer,
    RegisterSerializer,
    UserSerializer,
    SiteVisitSerializer,
)

User = get_user_model()


def money(value):
    if value is None:
        value = 0
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return str(value)
    return str(amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def service_error(exc):
    if isinstance(exc, PermissionDenied):
        return Response({"detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
    detail = getattr(exc, "message_dict", None) or str(exc)
    return Response({"detail": detail}, status=status.HTTP_400_BAD_REQUEST)


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------


@api_view(["POST"])
@permission_classes([AllowAny])
def register(request):
    serializer = RegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = serializer.save()
    token, _ = Token.objects.get_or_create(user=user)
    return Response(
        {"token": token.key, "user": UserSerializer(user).data},
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@permission_classes([AllowAny])
def login(request):
    username = request.data.get("username") or request.data.get("email")
    password = request.data.get("password")
    if not username or not password:
        return Response({"detail": "Username and password are required."}, status=400)
    user = authenticate(request, username=username, password=password)
    if user is None:
        return Response({"detail": "Invalid credentials."}, status=status.HTTP_401_UNAUTHORIZED)
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "user": UserSerializer(user).data})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout(request):
    Token.objects.filter(user=request.user).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def me(request):
    data = UserSerializer(request.user).data
    profile = getattr(request.user, "customer_profile", None)
    data["customer_profile"] = (
        {"public_id": str(profile.public_id), "verification_status": profile.verification_status}
        if profile
        else None
    )
    return Response(data)


# ---------------------------------------------------------------------------
# Public endpoints
# ---------------------------------------------------------------------------


@api_view(["GET"])
@permission_classes([AllowAny])
def public_projects(request):
    projects = Project.objects.filter(
        publication_status=Project.Publication.PUBLISHED,
        is_demo=False,
    ).exclude(
        relationship_type=Project.RelationshipType.PENDING_REVIEW,
    ).order_by(
        "display_order", "name"
    )
    return Response(
        ProjectPublicSerializer(projects, many=True, context={"request": request}).data
    )


@api_view(["GET"])
@permission_classes([AllowAny])
def public_project_detail(request, slug):
    project = get_object_or_404(
        Project.objects.filter(
            slug=slug,
            publication_status=Project.Publication.PUBLISHED,
            is_demo=False,
        ).exclude(relationship_type=Project.RelationshipType.PENDING_REVIEW)
    )
    return Response(ProjectPublicSerializer(project, context={"request": request}).data)


def _active_plan():
    return CashbackPlan.objects.filter(status=CashbackPlan.Status.ACTIVE).order_by("-updated_at").first()


@api_view(["GET"])
@permission_classes([AllowAny])
def public_plans(request):
    plans = CashbackPlan.objects.filter(
        status=CashbackPlan.Status.ACTIVE,
        publication_status=CashbackPlan.PublicationStatus.PUBLISHED,
    )
    return Response(
        {
            "plans": CashbackPlanPublicSerializer(plans, many=True).data,
            "illustrative_default": {
                "cooling_period_months": DEFAULT_COOLING_PERIOD_MONTHS,
                "payout_months": DEFAULT_INSTALMENT_COUNT,
                "proposed_total_percentage": str(DEFAULT_TOTAL_PERCENTAGE),
                "disclaimer": (
                    "Illustrative configuration only. The plan is not active or published "
                    "until independent legal and financial approvals are recorded."
                ),
            },
        }
    )


class CalculatorView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "public_calculator"

    def post(self, request):
        serializer = CalculatorInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        plan = _active_plan()
        if plan is not None:
            cooling = plan.cooling_period_months
            count = plan.payout_months
            percentage = plan.proposed_total_percentage
            source = "ACTIVE_PLAN"
        else:
            cooling = DEFAULT_COOLING_PERIOD_MONTHS
            count = DEFAULT_INSTALMENT_COUNT
            percentage = DEFAULT_TOTAL_PERCENTAGE
            source = "ILLUSTRATIVE_DEFAULT"
        try:
            computed = compute_plan(
                serializer.validated_data["purchase_amount"],
                cooling_period_months=cooling,
                instalment_count=count,
                total_percentage=percentage,
                start_date=serializer.validated_data.get("start_date"),
            )
        except CalculatorError as exc:
            return Response({"detail": str(exc)}, status=400)
        payload = serialize_plan(computed)
        payload["plan_source"] = source
        return Response(payload)


class EnquiryCreateView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "public_enquiry"

    def post(self, request):
        serializer = EnquirySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        enquiry = serializer.save()
        return Response({"id": enquiry.id, "status": enquiry.status}, status=201)


# ---------------------------------------------------------------------------
# Customer endpoints
# ---------------------------------------------------------------------------


@api_view(["GET"])
@permission_classes([IsCustomer])
def customer_dashboard(request):
    user = request.user
    purchases = CustomerPurchase.objects.filter(customer=user)
    payments = PurchasePayment.objects.filter(purchase__customer=user)
    schedules = CashbackSchedule.objects.filter(purchase__customer=user)
    instalments = CashbackInstalment.objects.filter(schedule__purchase__customer=user)

    verified_payment_statuses = [
        PurchasePayment.Status.VERIFIED,
        PurchasePayment.Status.REVERSAL_REQUESTED,
        PurchasePayment.Status.REVERSED,
    ]
    next_instalment = (
        instalments.filter(
            status__in=[CashbackInstalment.Status.SCHEDULED, CashbackInstalment.Status.DUE]
        )
        .order_by("due_date")
        .first()
    )
    schedule = schedules.first()

    return Response(
        {
            "profile": UserSerializer(user).data,
            "total_purchase_value": money(
                purchases.aggregate(total=Sum("purchase_amount"))["total"]
            ),
            "active_purchase_count": purchases.filter(status=CustomerPurchase.Status.ACTIVE).count(),
            "purchase_application_count": PurchaseApplication.objects.filter(customer=user).count(),
            "total_payments_recorded": money(
                payments.filter(
                    status__in=[
                        PurchasePayment.Status.RECORDED,
                        PurchasePayment.Status.PENDING_VERIFICATION,
                    ]
                ).aggregate(total=Sum("amount"))["total"]
            ),
            "total_payments_verified": money(
                payments.filter(status__in=verified_payment_statuses).aggregate(
                    total=Sum("amount")
                )["total"]
            ),
            "proposed_cashback": money(schedules.aggregate(total=Sum("total_amount"))["total"]),
            "cashback_paid": money(
                instalments.filter(status=CashbackInstalment.Status.PAID).aggregate(
                    total=Sum("amount")
                )["total"]
            ),
            "cashback_pending_approval": money(
                instalments.filter(
                    status__in=[
                        CashbackInstalment.Status.PENDING_APPROVAL,
                        CashbackInstalment.Status.APPROVED,
                    ]
                ).aggregate(total=Sum("amount"))["total"]
            ),
            "cooling_period_status": (
                "SCHEDULE_ACTIVE" if schedule and schedule.status == CashbackSchedule.Status.ACTIVE else "NOT_STARTED"
            ),
            "cooling_period_months": schedule.cooling_period_months if schedule else None,
            "next_instalment": (
                {
                    "number": next_instalment.number,
                    "due_date": next_instalment.due_date.isoformat(),
                    "amount": money(next_instalment.amount),
                    "status": next_instalment.status,
                }
                if next_instalment
                else None
            ),
        }
    )


@api_view(["GET", "POST"])
@permission_classes([IsCustomer])
def customer_purchases(request):
    user = request.user
    if request.method == "GET":
        purchases = CustomerPurchase.objects.filter(customer=user).order_by("-created_at")
        applications = PurchaseApplication.objects.filter(customer=user).order_by("-created_at")
        return Response(
            {
                "purchases": CustomerPurchaseSerializer(purchases, many=True).data,
                "applications": PurchaseApplicationSerializer(applications, many=True).data,
            }
        )
    serializer = PurchaseApplicationCreateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    data = serializer.validated_data
    try:
        application = submit_application(
            actor=user,
            customer=user,
            project=data["project"],
            allocation=data.get("allocation"),
            amount=data["amount"],
            plan=data.get("plan"),
            source=PurchaseApplication.Source.WEB,
            referral_code=data.get("referral_code", ""),
            notes=data.get("notes", ""),
        )
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(PurchaseApplicationSerializer(application).data, status=201)


@api_view(["GET"])
@permission_classes([IsCustomer])
def customer_transactions(request):
    user = request.user
    purchase_payments = PurchasePayment.objects.filter(purchase__customer=user).order_by(
        "-created_at"
    )
    legacy = PaymentRecord.objects.filter(booking__customer=user).order_by("-created_at")
    return Response(
        {
            "purchase_payments": PurchasePaymentSerializer(purchase_payments, many=True).data,
            "legacy_payments": PaymentRecordSerializer(legacy, many=True).data,
        }
    )


@api_view(["GET"])
@permission_classes([IsCustomer])
def customer_cashback_schedules(request):
    schedules = CashbackSchedule.objects.filter(purchase__customer=request.user).order_by(
        "-created_at"
    )
    return Response(
        CashbackScheduleSerializer(schedules, many=True).data
    )


@api_view(["GET", "PATCH"])
@permission_classes([IsCustomer])
def customer_profile(request):
    profile = ensure_customer_profile(request.user)
    if request.method == "PATCH":
        serializer = CustomerProfileSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        profile = serializer.save(consent_updated_at=timezone.now() if "contact_consent" in request.data else profile.consent_updated_at)
    return Response(CustomerProfileSerializer(profile).data)


@api_view(["GET"])
@permission_classes([IsCustomer])
def customer_documents(request):
    documents = PurchaseDocument.objects.filter(
        purchase__customer=request.user
    ) | PurchaseDocument.objects.filter(application__customer=request.user)
    return Response(PurchaseDocumentSerializer(documents.distinct(), many=True).data)


@api_view(["GET"])
@permission_classes([IsCustomer])
def customer_document_download(request, pk):
    document = get_object_or_404(
        PurchaseDocument.objects.filter(
            Q(purchase__customer=request.user) | Q(application__customer=request.user)
        ),
        pk=pk,
    )
    if not document.file:
        return Response({"detail": "No document file is available."}, status=404)
    return FileResponse(document.file.open("rb"), as_attachment=True, filename=document.title)


@api_view(["GET"])
@permission_classes([IsCustomer])
def customer_statements(request):
    statements = AccountStatement.objects.filter(customer=request.user).order_by("-period_end")
    return Response(AccountStatementSerializer(statements, many=True).data)


# ---------------------------------------------------------------------------
# Agent endpoints
# ---------------------------------------------------------------------------


def _agent_profile(user):
    return AgentProfile.objects.filter(user=user).first()


def _lead_scope(user):
    """AGENT accounts are isolated to their own leads; SALES/admin roles see the queue."""
    if getattr(user, "role", None) == "AGENT":
        return Lead.objects.filter(agent=user)
    return Lead.objects.all()


def _can_access_lead(user, lead):
    if getattr(user, "is_superuser", False):
        return True
    if getattr(user, "role", None) == "AGENT":
        return lead.agent_id == user.pk
    return getattr(user, "role", None) in ("SALES", "ADMIN", "OWNER")


@api_view(["GET"])
@permission_classes([IsAgent])
def agent_dashboard(request):
    profile = _agent_profile(request.user)
    referrals = Referral.objects.filter(agent_profile=profile) if profile else Referral.objects.none()
    leads = _lead_scope(request.user)
    commissions = (
        CommissionEntry.objects.filter(agent_profile=profile)
        if profile
        else CommissionEntry.objects.none()
    )
    return Response(
        {
            "agent": UserSerializer(request.user).data,
            "agent_code": profile.agent_code if profile else None,
            "verification_status": profile.verification_status if profile else "NOT_REGISTERED",
            "referral_count": referrals.count(),
            "converted_referrals": referrals.filter(status=Referral.Status.CONVERTED).count(),
            "lead_count": leads.count(),
            "commission_entries": CommissionEntrySerializer(commissions, many=True).data,
            "commission_status_note": (
                "Commission calculations and payouts remain disabled until approved "
                "commission policy and legal/financial approvals are recorded."
            ),
        }
    )


@api_view(["GET", "POST"])
@permission_classes([IsAgent])
def agent_referrals(request):
    profile = _agent_profile(request.user)
    if profile is None:
        return Response({"detail": "No agent profile is configured for this account."}, status=400)
    if request.method == "GET":
        referrals = Referral.objects.filter(agent_profile=profile).order_by("-created_at")
        return Response(ReferralSerializer(referrals, many=True).data)
    serializer = ReferralSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    referral = serializer.save(agent_profile=profile, code=profile.agent_code)
    return Response(ReferralSerializer(referral).data, status=201)


@api_view(["GET", "POST"])
@permission_classes([IsAgent])
def agent_leads(request):
    if request.method == "GET":
        leads = _lead_scope(request.user).order_by("-created_at")
        return Response(LeadSerializer(leads, many=True).data)
    serializer = LeadSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    lead = serializer.save(
        source="AGENT",
        agent=request.user,
        assigned_agent_label=request.user.get_full_name() or request.user.username,
    )
    return Response(LeadSerializer(lead).data, status=201)


@api_view(["GET", "PATCH"])
@permission_classes([IsLeadViewer])
def agent_lead_detail(request, pk):
    lead = get_object_or_404(Lead, pk=pk)
    if not _can_access_lead(request.user, lead):
        raise PermissionDenied("You do not have access to this lead.")
    if request.method == "PATCH":
        new_status = request.data.get("status")
        allowed = {choice for choice, _ in Lead.Status.choices}
        if new_status is not None:
            if new_status not in allowed:
                return Response({"status": ["Invalid lead status."]}, status=400)
            lead.status = new_status
        message = request.data.get("message")
        if message is not None:
            lead.message = message
        lead.save()
    payload = LeadSerializer(lead).data
    payload["activities"] = LeadActivitySerializer(lead.activities.all(), many=True).data
    payload["assignments"] = LeadAssignmentSerializer(lead.assignments.all(), many=True).data
    payload["site_visits"] = SiteVisitSerializer(lead.site_visits.all(), many=True).data
    return Response(payload)


@api_view(["POST"])
@permission_classes([IsAgent])
def agent_lead_activity(request, pk):
    lead = get_object_or_404(Lead, pk=pk)
    if not _can_access_lead(request.user, lead):
        raise PermissionDenied("You do not have access to this lead.")
    serializer = LeadActivitySerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        activity = add_activity(actor=request.user, lead=lead, **serializer.validated_data)
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(LeadActivitySerializer(activity).data, status=201)


@api_view(["GET", "POST"])
@permission_classes([IsAgent])
def agent_site_visits(request):
    visits = SiteVisit.objects.filter(agent=request.user).select_related("lead", "project")
    if request.method == "GET":
        return Response(SiteVisitSerializer(visits, many=True).data)
    serializer = SiteVisitSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    visit_data = dict(serializer.validated_data)
    visit_data.pop("selected_plots", None)
    lead = get_object_or_404(Lead, pk=visit_data.pop("lead").pk)
    if not _can_access_lead(request.user, lead):
        raise PermissionDenied("You can only schedule visits for your assigned leads.")
    try:
        visit = schedule_site_visit(actor=request.user, lead=lead, agent=request.user, **visit_data)
        selected_plots = serializer.validated_data.get("selected_plots")
        if selected_plots:
            visit.selected_plots.set(selected_plots)
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(SiteVisitSerializer(visit).data, status=201)


@api_view(["GET"])
@permission_classes([IsLeadViewer])
def admin_leads(request):
    qs = Lead.objects.select_related("agent", "interested_project").order_by("-created_at")
    if request.query_params.get("status"):
        qs = qs.filter(status=request.query_params["status"])
    if request.query_params.get("unassigned") == "true":
        qs = qs.filter(agent__isnull=True)
    return Response(LeadSerializer(qs, many=True).data)


@api_view(["POST"])
@permission_classes([IsSalesOrAdmin])
def admin_assign_lead(request, pk):
    lead = get_object_or_404(Lead, pk=pk)
    agent = get_object_or_404(User, pk=request.data.get("agent"), role=User.Role.AGENT)
    try:
        updated = assign_lead(
            actor=request.user, lead=lead, agent=agent,
            notes=request.data.get("notes", ""), reassign=bool(request.data.get("reassign", False)),
        )
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(LeadSerializer(updated).data)


@api_view(["GET"])
@permission_classes([IsAgent])
def agent_commissions(request):
    profile = _agent_profile(request.user)
    entries = (
        CommissionEntry.objects.filter(agent_profile=profile)
        if profile
        else CommissionEntry.objects.none()
    )
    return Response(
        {
            "entries": CommissionEntrySerializer(entries, many=True).data,
            "note": "Commission payouts are disabled pending approval configuration.",
        }
    )


@api_view(["GET"])
@permission_classes([IsDeveloper])
def developer_dashboard(request):
    developer = Developer.objects.filter(user=request.user).first()
    if developer is None:
        return Response({"detail": "No developer profile is configured for this account."}, status=404)
    partnerships = Partnership.objects.filter(developer=developer).prefetch_related("project_links__project")
    inventory = PartnershipInventory.objects.filter(partnership__developer=developer).select_related("allocation", "allocation__project")
    return Response({
        "developer": {"id": developer.id, "name": developer.name, "verification_status": developer.verification_status, "account_status": developer.account_status},
        "partnerships": PartnershipSerializer(partnerships, many=True).data,
        "inventory": PartnershipInventorySerializer(inventory, many=True).data,
        "commissions": CommissionEntrySerializer(CommissionEntry.objects.filter(partnership__developer=developer), many=True).data,
    })


# ---------------------------------------------------------------------------
# Admin endpoints
# ---------------------------------------------------------------------------


@api_view(["GET"])
@permission_classes([IsAdminRole])
def admin_dashboard(request):
    now = timezone.now()
    thirty_days_ago = now - timedelta(days=30)
    app_status = PurchaseApplication.Status
    pay_status = PurchasePayment.Status
    inst_status = CashbackInstalment.Status
    admin_unpaid = [inst_status.SCHEDULED, inst_status.DUE, inst_status.PENDING_APPROVAL, inst_status.APPROVED]
    admin_funding = CashbackFundingAllocation.objects.aggregate(funded=Sum("actual_funded_amount"), allocated=Sum("allocated_amount"))
    return Response(
        {
            "total_customers": User.objects.filter(role=User.Role.CUSTOMER).count(),
            "new_customers_30d": User.objects.filter(
                role=User.Role.CUSTOMER, date_joined__gte=thirty_days_ago
            ).count(),
            "purchase_applications": PurchaseApplication.objects.count(),
            "pending_purchase_approvals": PurchaseApplication.objects.filter(
                status__in=[app_status.SUBMITTED, app_status.UNDER_REVIEW]
            ).count(),
            "approved_purchases": CustomerPurchase.objects.filter(
                status=CustomerPurchase.Status.ACTIVE
            ).count(),
            "payments_awaiting_verification": PurchasePayment.objects.filter(
                status__in=[pay_status.RECORDED, pay_status.PENDING_VERIFICATION]
            ).count(),
            "active_cashback_schedules": CashbackSchedule.objects.filter(
                status=CashbackSchedule.Status.ACTIVE
            ).count(),
            "cashback_pending_approval": CashbackInstalment.objects.filter(
                status=inst_status.PENDING_APPROVAL
            ).count(),
            "cashback_paid": money(
                CashbackInstalment.objects.filter(status=inst_status.PAID).aggregate(
                    total=Sum("amount")
                )["total"]
            ),
            "upcoming_obligations": money(
                CashbackInstalment.objects.filter(
                    status__in=[inst_status.SCHEDULED, inst_status.DUE]
                ).aggregate(total=Sum("amount"))["total"]
            ),
            "project_allocation_summary": list(
                Project.objects.values("name").annotate(
                    allocations=Count("allocations")
                ).order_by("name")
            ),
            "agent_count": AgentProfile.objects.count(),
        }
    )


@api_view(["GET"])
@permission_classes([IsSalesOrAdmin])
def admin_purchases(request):
    status_filter = request.query_params.get("status")
    qs = PurchaseApplication.objects.select_related("customer", "project").order_by("-created_at")
    if status_filter:
        qs = qs.filter(status=status_filter)
    return Response(PurchaseApplicationSerializer(qs, many=True).data)


@api_view(["POST"])
@permission_classes([IsAdminRole])
def admin_approve_purchase(request, public_id):
    application = get_object_or_404(PurchaseApplication, public_id=public_id)
    try:
        purchase = approve_purchase(
            actor=request.user, application=application,
            approved_amount=request.data.get("approved_amount"),
        )
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(CustomerPurchaseSerializer(purchase).data)


@api_view(["POST"])
@permission_classes([IsAdminRole])
def admin_reject_purchase(request, public_id):
    application = get_object_or_404(PurchaseApplication, public_id=public_id)
    try:
        application = reject_purchase(
            actor=request.user, application=application, reason=request.data.get("reason", "")
        )
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(PurchaseApplicationSerializer(application).data)


@api_view(["GET"])
@permission_classes([IsAccountsOrAdmin])
def admin_payments(request):
    qs = PurchasePayment.objects.select_related("purchase").order_by("-created_at")
    status_filter = request.query_params.get("status")
    if status_filter:
        qs = qs.filter(status=status_filter)
    return Response(PurchasePaymentSerializer(qs, many=True).data)


@api_view(["POST"])
@permission_classes([IsAccountsOrOwner])
def admin_verify_payment(request, public_id):
    payment = get_object_or_404(PurchasePayment, public_id=public_id)
    try:
        payment = verify_purchase_payment(actor=request.user, payment=payment)
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(PurchasePaymentSerializer(payment).data)


@api_view(["GET"])
@permission_classes([IsCashbackOps])
def admin_cashback(request):
    qs = CashbackInstalment.objects.select_related("schedule").order_by("due_date")
    status_filter = request.query_params.get("status")
    if status_filter:
        qs = qs.filter(status=status_filter)
    return Response(CashbackInstalmentSerializer(qs, many=True).data)


@api_view(["POST"])
@permission_classes([IsAdminRole])
def admin_approve_cashback(request, pk):
    instalment = get_object_or_404(CashbackInstalment, pk=pk)
    try:
        instalment = approve_instalment(
            actor=request.user, instalment=instalment,
            reference=request.data.get("reference", ""),
        )
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(CashbackInstalmentSerializer(instalment).data)


@api_view(["POST"])
@permission_classes([IsAccountsOrOwner])
def admin_record_disbursement(request, pk):
    instalment = get_object_or_404(CashbackInstalment, pk=pk)
    try:
        instalment = record_disbursement(
            actor=request.user, instalment=instalment,
            reference=request.data.get("reference", ""),
            mode=request.data.get("mode", ""),
        )
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(CashbackInstalmentSerializer(instalment).data)


@api_view(["POST"])
@permission_classes([IsCashbackOps])
def admin_generate_schedule(request, purchase_public_id):
    purchase = get_object_or_404(CustomerPurchase, public_id=purchase_public_id)
    try:
        schedule = generate_schedule(actor=request.user, purchase=purchase)
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(CashbackScheduleSerializer(schedule).data, status=201)


@api_view(["GET"])
@permission_classes([IsCashbackOps])
def admin_approved_purchases(request):
    purchases = CustomerPurchase.objects.select_related("project", "customer").order_by("-created_at")
    return Response(CustomerPurchaseSerializer(purchases, many=True).data)


@api_view(["POST"])
@permission_classes([IsCashbackOps])
def admin_mark_instalment_due(request, pk):
    instalment = get_object_or_404(CashbackInstalment, pk=pk)
    try:
        instalment = mark_due(actor=request.user, instalment=instalment)
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(CashbackInstalmentSerializer(instalment).data)


@api_view(["POST"])
@permission_classes([IsCashbackOps])
def admin_submit_instalment(request, pk):
    instalment = get_object_or_404(CashbackInstalment, pk=pk)
    try:
        instalment = submit_for_approval(actor=request.user, instalment=instalment)
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(CashbackInstalmentSerializer(instalment).data)


@api_view(["POST"])
@permission_classes([IsOwnerRole])
def admin_request_reversal(request, pk):
    instalment = get_object_or_404(CashbackInstalment, pk=pk)
    try:
        instalment = request_reversal(
            actor=request.user, instalment=instalment, reason=request.data.get("reason", "")
        )
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(CashbackInstalmentSerializer(instalment).data)


@api_view(["POST"])
@permission_classes([IsOwnerRole])
def admin_approve_reversal(request, pk):
    instalment = get_object_or_404(CashbackInstalment, pk=pk)
    try:
        instalment = approve_reversal(
            actor=request.user, instalment=instalment, reason=request.data.get("reason", "")
        )
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(CashbackInstalmentSerializer(instalment).data)


@api_view(["POST"])
@permission_classes([IsSalesOrAdmin])
def admin_review_purchase(request, public_id):
    application = get_object_or_404(PurchaseApplication, public_id=public_id)
    try:
        application = review_purchase(actor=request.user, application=application)
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(PurchaseApplicationSerializer(application).data)


@api_view(["POST"])
@permission_classes([IsPaymentRecorder])
def admin_record_payment(request, purchase_public_id):
    purchase = get_object_or_404(CustomerPurchase, public_id=purchase_public_id)
    try:
        payment = record_purchase_payment(
            actor=request.user,
            purchase=purchase,
            amount=request.data.get("amount"),
            reference=request.data.get("reference", ""),
            payment_mode=request.data.get("payment_mode", ""),
            currency=request.data.get("currency", "INR"),
        )
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(PurchasePaymentSerializer(payment).data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([IsAccountsOrOwner])
def admin_reject_payment(request, public_id):
    payment = get_object_or_404(PurchasePayment, public_id=public_id)
    try:
        payment = reject_purchase_payment(
            actor=request.user, payment=payment, reason=request.data.get("reason", "")
        )
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(PurchasePaymentSerializer(payment).data)


@api_view(["POST"])
@permission_classes([IsAccountsOrOwner])
def admin_request_payment_reversal(request, public_id):
    payment = get_object_or_404(PurchasePayment, public_id=public_id)
    try:
        payment = request_purchase_payment_reversal(
            actor=request.user, payment=payment, reason=request.data.get("reason", "")
        )
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(PurchasePaymentSerializer(payment).data)


@api_view(["POST"])
@permission_classes([IsOwnerRole])
def admin_approve_payment_reversal(request, public_id):
    payment = get_object_or_404(PurchasePayment, public_id=public_id)
    try:
        reversal = approve_purchase_payment_reversal(actor=request.user, payment=payment)
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(PurchasePaymentSerializer(reversal).data, status=status.HTTP_201_CREATED)


def _plan_payload(plan):
    payload = CashbackPlanAdminSerializer(plan).data
    payload["approvals"] = ApprovalRecordSerializer(plan.approvals.all(), many=True).data
    return payload


@api_view(["GET", "POST"])
@permission_classes([IsAdminRole])
def admin_cashback_plans(request):
    if request.method == "GET":
        plans = CashbackPlan.objects.select_related("created_by").order_by("-created_at")
        status_filter = request.query_params.get("status")
        if status_filter:
            plans = plans.filter(status=status_filter)
        return Response(CashbackPlanAdminSerializer(plans, many=True).data)
    serializer = CashbackPlanCreateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    plan = CashbackPlan.objects.create(
        **serializer.validated_data,
        status=CashbackPlan.Status.DRAFT,
        created_by=request.user,
        is_demo=False,
    )
    return Response(_plan_payload(plan), status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([IsAdminRole])
def admin_cashback_plan_detail(request, pk):
    plan = get_object_or_404(
        CashbackPlan.objects.select_related("created_by").prefetch_related("approvals"), pk=pk
    )
    return Response(_plan_payload(plan))


@api_view(["POST"])
@permission_classes([IsCashbackOps])
def admin_cashback_plan_approval(request, pk):
    plan = get_object_or_404(CashbackPlan, pk=pk)
    try:
        approval = grant_cashback_approval(
            actor=request.user,
            plan=plan,
            approval_type=request.data.get("approval_type"),
            reference=request.data.get("reference", ""),
            notes=request.data.get("notes", ""),
        )
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(ApprovalRecordSerializer(approval).data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([IsAdminRole])
def admin_activate_cashback_plan(request, pk):
    plan = get_object_or_404(CashbackPlan, pk=pk)
    try:
        plan = activate_cashback_plan(actor=request.user, plan=plan)
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(_plan_payload(plan))


@api_view(["POST"])
@permission_classes([IsAdminRole])
def admin_publish_cashback_plan(request, pk):
    plan = get_object_or_404(CashbackPlan, pk=pk)
    if plan.status != CashbackPlan.Status.ACTIVE:
        return Response({"detail": "Only an active approved offer can be published."}, status=400)
    plan.publication_status = CashbackPlan.PublicationStatus.PUBLISHED
    plan.save(update_fields=["publication_status", "updated_at"])
    return Response(_plan_payload(plan))


@api_view(["POST"])
@permission_classes([IsAdminRole])
def admin_deactivate_cashback_plan(request, pk):
    plan = get_object_or_404(CashbackPlan, pk=pk)
    try:
        plan = deactivate_cashback_plan(
            actor=request.user,
            plan=plan,
            new_status=request.data.get("status", "PAUSED"),
            reason=request.data.get("reason", ""),
        )
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(_plan_payload(plan))


@api_view(["POST"])
@permission_classes([IsAdminRole])
def admin_new_cashback_plan_version(request, pk):
    plan = get_object_or_404(CashbackPlan, pk=pk)
    overrides = {
        key: request.data[key]
        for key in (
            "name",
            "description",
            "duration_months",
            "cooling_period_months",
            "payout_months",
            "proposed_total_percentage",
            "minimum_purchase_amount",
            "maximum_purchase_amount",
            "calculation_method",
            "instalment_frequency",
            "terms_and_conditions",
            "funding_source_classification",
            "offer_start_date",
            "offer_end_date",
        )
        if key in request.data
    }
    try:
        replacement = create_cashback_plan_version(actor=request.user, plan=plan, **overrides)
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(_plan_payload(replacement), status=status.HTTP_201_CREATED)


@api_view(["GET"])
@permission_classes([IsCashbackOps])
def admin_cashback_schedules(request):
    schedules = CashbackSchedule.objects.select_related("purchase").prefetch_related(
        "instalments"
    ).order_by("-created_at")
    status_filter = request.query_params.get("status")
    if status_filter:
        schedules = schedules.filter(status=status_filter)
    return Response(CashbackScheduleSerializer(schedules, many=True).data)


@api_view(["GET"])
@permission_classes([IsReportingOps])
def admin_reconciliations(request):
    records = ReconciliationRecord.objects.order_by("-created_at")
    status_filter = request.query_params.get("status")
    if status_filter:
        records = records.filter(status=status_filter)
    return Response(ReconciliationRecordSerializer(records, many=True).data)


@api_view(["POST"])
@permission_classes([IsReportingOps])
def admin_reconcile_record(request, pk):
    record = get_object_or_404(ReconciliationRecord, pk=pk)
    try:
        record = reconcile_record(
            actor=request.user,
            record=record,
            status=request.data.get("status"),
            notes=request.data.get("notes", ""),
        )
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(ReconciliationRecordSerializer(record).data)


@api_view(["POST"])
@permission_classes([IsReportingOps])
def admin_record_cashback_funding(request):
    plan = get_object_or_404(CashbackPlan, pk=request.data.get("plan"))
    try:
        funding = record_funding(
            actor=request.user,
            plan=plan,
            legal_entity=request.data.get("legal_entity", ""),
            funding_source=request.data.get("funding_source", ""),
            approved_amount=Decimal(str(request.data.get("approved_amount", 0))),
            actual_funded_amount=Decimal(str(request.data.get("actual_funded_amount", 0))),
            evidence_reference=request.data.get("evidence_reference", ""),
            notes=request.data.get("notes", ""),
        )
    except (ValidationError, PermissionDenied, InvalidOperation) as exc:
        return service_error(exc)
    return Response({
        "id": funding.pk, "plan": funding.plan_id, "status": funding.status,
        "approved_amount": money(funding.approved_amount),
        "actual_funded_amount": money(funding.actual_funded_amount),
        "available_balance": money(funding.remaining_balance),
    }, status=201)


@api_view(["GET"])
@permission_classes([IsStaffRole])
def admin_documents(request):
    documents = PurchaseDocument.objects.select_related("purchase", "application").order_by(
        "-created_at"
    )
    return Response(PurchaseDocumentSerializer(documents, many=True).data)


@api_view(["GET"])
@permission_classes([IsStaffRole])
def admin_document_download(request, pk):
    document = get_object_or_404(PurchaseDocument, pk=pk)
    if not document.file:
        return Response({"detail": "No document file is available."}, status=404)
    return FileResponse(document.file.open("rb"), as_attachment=True, filename=document.title)


@api_view(["POST"])
@permission_classes([IsDocumentReviewer])
def admin_verify_document(request, pk):
    document = get_object_or_404(PurchaseDocument, pk=pk)
    try:
        document = verify_purchase_document(actor=request.user, document=document)
    except (ValidationError, PermissionDenied) as exc:
        return service_error(exc)
    return Response(PurchaseDocumentSerializer(document).data)


@api_view(["GET"])
@permission_classes([IsCustomer])
def customer_receipts(request):
    receipts = PurchasePaymentReceipt.objects.filter(
        payment__purchase__customer=request.user
    ).select_related("payment").order_by("-created_at")
    return Response(PurchasePaymentReceiptSerializer(receipts, many=True).data)


@api_view(["GET"])
@permission_classes([IsCustomer])
def customer_receipt_download(request, pk):
    receipt = get_object_or_404(
        PurchasePaymentReceipt.objects.select_related("payment__purchase"),
        pk=pk,
        payment__purchase__customer=request.user,
    )
    if not receipt.file:
        return Response({"detail": "No receipt file is available."}, status=404)
    return FileResponse(receipt.file.open("rb"), as_attachment=True)


# ---------------------------------------------------------------------------
# Owner endpoints
# ---------------------------------------------------------------------------


@api_view(["GET"])
@permission_classes([IsOwnerRole])
def owner_dashboard(request):
    purchases = CustomerPurchase.objects.all()
    instalments = CashbackInstalment.objects.all()
    payments = PurchasePayment.objects.all()
    inst_status = CashbackInstalment.Status
    pay_status = PurchasePayment.Status
    today = timezone.localdate()
    unpaid_statuses = [inst_status.SCHEDULED, inst_status.DUE, inst_status.PENDING_APPROVAL, inst_status.APPROVED]
    approved_obligation = instalments.filter(status__in=unpaid_statuses).aggregate(total=Sum("amount"))["total"] or 0
    funding = CashbackFundingAllocation.objects.aggregate(funded=Sum("actual_funded_amount"), allocated=Sum("allocated_amount"))
    received_commission = CommissionEntry.objects.filter(status="PAID").aggregate(total=Sum("amount"))["total"] or 0
    actual_income = FinancialLedgerEntry.objects.filter(kind=FinancialLedgerEntry.Kind.INCOME).aggregate(total=Sum("amount"))["total"] or 0
    actual_expenses = FinancialLedgerEntry.objects.filter(kind=FinancialLedgerEntry.Kind.EXPENSE).aggregate(total=Sum("amount"))["total"] or 0
    return Response(
        {
            "total_applications": PurchaseApplication.objects.count(),
            "total_approved_purchase_value": money(
                purchases.aggregate(total=Sum("purchase_amount"))["total"]
            ),
            "verified_funds_received": money(
                payments.filter(status=pay_status.VERIFIED).aggregate(total=Sum("amount"))["total"]
            ),
            "unverified_submissions": money(
                payments.filter(
                    status__in=[pay_status.RECORDED, pay_status.PENDING_VERIFICATION]
                ).aggregate(total=Sum("amount"))["total"]
            ),
            "scheduled_cashback_obligations": money(
                instalments.exclude(status=inst_status.REVERSED).aggregate(
                    total=Sum("amount")
                )["total"]
            ),
            "remaining_cashback_liability": money(CashbackInstalment.objects.filter(status__in=admin_unpaid).aggregate(total=Sum("amount"))["total"]),
            "available_reconciled_funds": money((admin_funding["funded"] or 0) - (admin_funding["allocated"] or 0)),
            "failed_payments": PurchasePayment.objects.filter(status__in=[pay_status.FAILED, pay_status.REJECTED]).count(),
            "approved_cashback_obligations": money(
                instalments.filter(
                    status__in=[inst_status.APPROVED, inst_status.PAID]
                ).aggregate(total=Sum("amount"))["total"]
            ),
            "paid_cashback": money(
                instalments.filter(status=inst_status.PAID).aggregate(total=Sum("amount"))["total"]
            ),
            "overdue_obligations": money(
                instalments.filter(
                    status__in=[inst_status.DUE, inst_status.PENDING_APPROVAL],
                    due_date__lt=today,
                ).aggregate(total=Sum("amount"))["total"]
            ),
            "upcoming_obligations": money(
                instalments.filter(
                    status__in=[inst_status.SCHEDULED, inst_status.DUE], due_date__gte=today
                ).aggregate(total=Sum("amount"))["total"]
            ),
            "reconciliation_pending": ReconciliationRecord.objects.filter(
                status=ReconciliationRecord.Status.PENDING
            ).count(),
            "reconciliation_discrepancies": ReconciliationRecord.objects.filter(
                status=ReconciliationRecord.Status.DISCREPANCY
            ).count(),
            "remaining_cashback_liability": money(approved_obligation),
            "payments_due_this_month": money(instalments.filter(status__in=unpaid_statuses, due_date__year=today.year, due_date__month=today.month).aggregate(total=Sum("amount"))["total"]),
            "failed_payments": payments.filter(status=pay_status.REJECTED).count(),
            "available_reconciled_funds": money((funding["funded"] or 0) - (funding["allocated"] or 0)),
            "commission_income_received": money(received_commission),
            "actual_property_income": money(actual_income),
            "actual_property_expenses": money(actual_expenses),
            "funding_shortfall": (funding["funded"] or 0) - (funding["allocated"] or 0) < approved_obligation,
        }
    )


@api_view(["GET"])
@permission_classes([IsOwnerRole])
def owner_project_financials(request):
    rows = (
        CustomerPurchase.objects.values("project__name")
        .annotate(
            allocation_value=Sum("purchase_amount"),
            customers=Count("id"),
        )
        .order_by("project__name")
    )
    return Response(
        [
            {
                "project": row["project__name"],
                "allocation_value": money(row["allocation_value"]),
                "customers": row["customers"],
            }
            for row in rows
        ]
    )


@api_view(["GET"])
@permission_classes([IsOwnerRole])
def owner_cashback_liabilities(request):
    rows = (
        CashbackInstalment.objects.values("due_date")
        .annotate(amount=Sum("amount"), count=Count("id"))
        .order_by("due_date")
    )
    return Response(
        [
            {"due_date": row["due_date"].isoformat(), "amount": money(row["amount"]), "count": row["count"]}
            for row in rows
        ]
    )


@api_view(["GET"])
@permission_classes([IsOwnerRole])
def owner_reports(request):
    monthly_purchases = (
        CustomerPurchase.objects.annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(total=Sum("purchase_amount"), count=Count("id"))
        .order_by("month")
    )
    monthly_disbursements = (
        CashbackInstalment.objects.filter(status=CashbackInstalment.Status.PAID)
        .annotate(month=TruncMonth("paid_at"))
        .values("month")
        .annotate(total=Sum("amount"))
        .order_by("month")
    )
    response = {
            "monthly_purchase_volume": [
                {
                    "month": row["month"].date().isoformat() if row["month"] else None,
                    "total": money(row["total"]),
                    "count": row["count"],
                }
                for row in monthly_purchases
            ],
            "monthly_disbursements": [
                {
                    "month": row["month"].date().isoformat() if row["month"] else None,
                    "total": money(row["total"]),
                }
                for row in monthly_disbursements
            ],
            "actual_income": money(FinancialLedgerEntry.objects.filter(kind=FinancialLedgerEntry.Kind.INCOME).aggregate(total=Sum("amount"))["total"]),
            "actual_expenses": money(FinancialLedgerEntry.objects.filter(kind=FinancialLedgerEntry.Kind.EXPENSE).aggregate(total=Sum("amount"))["total"]),
            "commission_received": money(CommissionEntry.objects.filter(status="PAID").aggregate(total=Sum("amount"))["total"]),
        }
    return Response(
        response
    )


@api_view(["GET"])
@permission_classes([IsReportingOps])
def owner_report_export(request):
    report = request.query_params.get("report", "cash-flow")
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="edr-{report}.csv"'
    writer = __import__("csv").writer(response)
    if report == "cashback":
        writer.writerow(["Customer", "Project", "Plot", "Due date", "Amount", "Status"])
        for item in CashbackInstalment.objects.select_related("schedule__purchase__customer", "schedule__purchase__project", "schedule__purchase__allocation"):
            purchase = item.schedule.purchase
            writer.writerow([purchase.customer.username, purchase.project.name, getattr(purchase.allocation, "code", ""), item.due_date, item.amount, item.status])
    else:
        writer.writerow(["Date", "Kind", "Project", "Amount", "Reference", "Reconciled"])
        for item in FinancialLedgerEntry.objects.select_related("project"):
            writer.writerow([item.entry_date, item.kind, item.project.name if item.project else "", item.amount, item.reference, item.is_reconciled])
    return response
