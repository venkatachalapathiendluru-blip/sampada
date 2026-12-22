from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from apps.accounts.models import CustomerProfile
from apps.cashback.models import CashbackInstalment, CashbackSchedule
from apps.compliance.models import ApprovalRecord, CashbackPlan
from apps.crm.models import Enquiry, Lead, LeadActivity, LeadAssignment, SiteVisit
from apps.inventory.models import PropertyAllocation
from apps.partners.models import CommissionEntry, Developer, Partnership, PartnershipInventory, Referral
from apps.projects.models import Project, ProjectDocument, ProjectImage, ProjectLocation
from apps.purchases.models import (
    CustomerPurchase,
    PurchaseApplication,
    PurchaseDocument,
    PurchasePayment,
    PurchasePaymentReceipt,
)
from apps.reporting.models import AccountStatement, ReconciliationRecord
from apps.transactions.models import PaymentRecord

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name", "role", "phone", "is_verified"]
        read_only_fields = fields


class CustomerProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerProfile
        fields = [
            "public_id", "verification_status", "address", "city", "state", "postal_code",
            "preferred_property_type", "preferred_project", "budget_min", "budget_max",
            "plot_size_requirement", "purchase_purpose", "expected_purchase_timeline",
            "communication_preference", "contact_consent", "consent_updated_at",
        ]
        read_only_fields = ["public_id", "verification_status", "consent_updated_at"]


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    email = serializers.EmailField(required=False, allow_blank=True)
    password = serializers.CharField(write_only=True)
    phone = serializers.CharField(max_length=20, required=False, allow_blank=True)
    first_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    last_name = serializers.CharField(max_length=150, required=False, allow_blank=True)

    def validate_username(self, value):
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("That username is already taken.")
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data["username"],
            email=validated_data.get("email", ""),
            password=validated_data["password"],
            phone=validated_data.get("phone", ""),
            first_name=validated_data.get("first_name", ""),
            last_name=validated_data.get("last_name", ""),
            role=User.Role.CUSTOMER,
        )
        CustomerProfile.objects.get_or_create(user=user)
        return user


class ProjectDocumentPublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectDocument
        fields = ["id", "document_type", "title", "reference", "verified", "file"]


class ProjectLocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectLocation
        fields = [
            "address", "city", "district", "state", "postal_code",
            "latitude", "longitude", "map_url", "coordinates_verified",
        ]


class DeveloperSerializer(serializers.ModelSerializer):
    class Meta:
        model = Developer
        fields = ["id", "name", "contact_person", "phone", "email", "office_address", "registration_reference", "verification_status", "account_status"]
        read_only_fields = ["verification_status", "account_status"]


class PartnershipSerializer(serializers.ModelSerializer):
    developer_name = serializers.CharField(source="developer.name", read_only=True)

    class Meta:
        model = Partnership
        fields = ["id", "developer", "developer_name", "partnership_type", "agreement_reference", "start_date", "expiry_date", "marketing_authorized", "inventory_authorized", "commission_basis", "payment_trigger", "payment_schedule", "status"]
        read_only_fields = ["status"]


class PartnershipInventorySerializer(serializers.ModelSerializer):
    allocation_code = serializers.CharField(source="allocation.code", read_only=True)
    project_name = serializers.CharField(source="allocation.project.name", read_only=True)

    class Meta:
        model = PartnershipInventory
        fields = ["id", "partnership", "allocation", "allocation_code", "project_name", "authorized_at", "notes"]
        read_only_fields = ["authorized_at"]


class ProjectImagePublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectImage
        fields = ["id", "image", "alt_text", "caption"]


class PropertyAllocationPublicSerializer(serializers.ModelSerializer):
    cashback_offer = serializers.SerializerMethodField()
    plot_number = serializers.CharField(source="code", read_only=True)

    class Meta:
        model = PropertyAllocation
        fields = [
            "public_id", "plot_number", "code", "label", "area_sqyd", "area_sqft",
            "dimensions", "facing", "road_width", "base_price", "additional_charges",
            "total_customer_price", "allocation_value", "status", "cashback_offer",
        ]

    def get_cashback_offer(self, obj):
        plan = obj.cashback_plan
        if not plan or not plan.is_publicly_applicable(project=obj.project, allocation=obj, amount=obj.total_customer_price):
            return None
        return {
            "id": plan.id,
            "name": plan.name,
            "duration_months": plan.duration_months,
            "cooling_period_months": plan.cooling_period_months,
            "payout_months": plan.payout_months,
            "proposed_total_percentage": str(plan.proposed_total_percentage),
        }


class ProjectPublicSerializer(serializers.ModelSerializer):
    documents = serializers.SerializerMethodField()
    structured_location = ProjectLocationSerializer(read_only=True)
    images = serializers.SerializerMethodField()
    allocations = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = [
            "id", "name", "slug", "location", "short_description", "description",
            "property_type", "hero_image_url", "publication_status", "is_demo",
            "relationship_type", "legal_owner_name", "seller_name", "edr_role",
            "developer_name", "survey_numbers", "land_area_sqyd", "land_area_sqft",
            "layout_approval_status", "layout_approval_reference", "rera_status", "rera_number",
            "verified_title_status", "documents_status", "structured_location", "documents",
            "images", "allocations",
        ]

    def get_documents(self, obj):
        docs = obj.documents.filter(is_public=True, verified=True)
        return ProjectDocumentPublicSerializer(docs, many=True, context=self.context).data

    def get_images(self, obj):
        images = obj.images.filter(is_public=True, verified=True)
        return ProjectImagePublicSerializer(images, many=True, context=self.context).data

    def get_allocations(self, obj):
        allocations = obj.allocations.filter(
            is_public=True,
            status__in=[
                PropertyAllocation.Status.AVAILABLE,
                PropertyAllocation.Status.RESERVED,
                PropertyAllocation.Status.UNDER_REVIEW,
            ],
        )
        return PropertyAllocationPublicSerializer(allocations, many=True, context=self.context).data


class CashbackPlanPublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = CashbackPlan
        fields = [
            "id", "name", "description", "duration_months", "cooling_period_months",
            "payout_months", "proposed_total_percentage", "status",
        ]


class CashbackPlanAdminSerializer(serializers.ModelSerializer):
    supersedes = serializers.IntegerField(source="supersedes_id", read_only=True, default=None)
    created_by_username = serializers.CharField(
        source="created_by.username", read_only=True, default=None
    )

    class Meta:
        model = CashbackPlan
        fields = [
            "id", "family_id", "version", "supersedes", "name", "description",
            "duration_months", "cooling_period_months", "payout_months",
            "proposed_total_percentage", "status", "created_by", "created_by_username",
            "created_at", "minimum_purchase_amount", "maximum_purchase_amount", "calculation_method",
            "instalment_frequency", "terms_and_conditions", "funding_source_classification",
            "offer_start_date", "offer_end_date", "publication_status",
        ]
        read_only_fields = fields


class CashbackPlanCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CashbackPlan
        fields = [
            "name", "description", "duration_months", "cooling_period_months",
            "payout_months", "proposed_total_percentage",
            "minimum_purchase_amount", "maximum_purchase_amount", "calculation_method",
            "instalment_frequency", "terms_and_conditions", "funding_source_classification",
            "offer_start_date", "offer_end_date", "publication_status",
        ]

    def validate(self, attrs):
        duration = attrs.get("duration_months", 25)
        cooling = attrs.get("cooling_period_months", 1)
        payout = attrs.get("payout_months", 24)
        percentage = attrs.get("proposed_total_percentage", Decimal("100"))
        if cooling < 0:
            raise serializers.ValidationError({"cooling_period_months": "Must not be negative."})
        if payout < 1 or payout > 60:
            raise serializers.ValidationError({"payout_months": "Must be between 1 and 60."})
        if duration != cooling + payout:
            raise serializers.ValidationError(
                {"duration_months": "Duration must equal cooling period plus payout months."}
            )
        if percentage <= 0:
            raise serializers.ValidationError(
                {"proposed_total_percentage": "Percentage must be greater than zero."}
            )
        return attrs


class ApprovalRecordSerializer(serializers.ModelSerializer):
    approver_username = serializers.CharField(source="approver.username", read_only=True)

    class Meta:
        model = ApprovalRecord
        fields = [
            "id", "approval_type", "approver", "approver_username", "approved_at",
            "reference", "notes",
        ]
        read_only_fields = fields


class CalculatorInputSerializer(serializers.Serializer):
    purchase_amount = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("1"))
    start_date = serializers.DateField(required=False)


class EnquirySerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=160)
    phone = serializers.CharField(max_length=20)
    email = serializers.EmailField(required=False, allow_blank=True)
    project = serializers.SlugRelatedField(
        slug_field="slug", queryset=Project.objects.all(), required=False, allow_null=True
    )
    message = serializers.CharField(required=False, allow_blank=True)
    consent_to_contact = serializers.BooleanField()

    def validate_consent_to_contact(self, value):
        if not value:
            raise serializers.ValidationError("Contact consent is required to submit an enquiry.")
        return value

    def create(self, validated_data):
        return Enquiry.objects.create(**validated_data, source="WEBSITE")


class PurchaseApplicationCreateSerializer(serializers.Serializer):
    project = serializers.SlugRelatedField(slug_field="slug", queryset=Project.objects.all())
    allocation = serializers.SlugRelatedField(
        slug_field="public_id", queryset=PropertyAllocation.objects.all(),
        required=False, allow_null=True,
    )
    amount = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("1"))
    plan = serializers.PrimaryKeyRelatedField(
        queryset=CashbackPlan.objects.all(), required=True, allow_null=False
    )
    notes = serializers.CharField(required=False, allow_blank=True)
    referral_code = serializers.CharField(required=False, allow_blank=True, max_length=32)


class PurchaseApplicationSerializer(serializers.ModelSerializer):
    project_name = serializers.CharField(source="project.name", read_only=True)
    customer_username = serializers.CharField(source="customer.username", read_only=True)
    allocation_code = serializers.CharField(source="allocation.code", read_only=True, default=None)
    plan_name = serializers.CharField(source="plan.name", read_only=True, default=None)

    class Meta:
        model = PurchaseApplication
        fields = [
            "public_id", "customer_username", "project", "project_name", "allocation",
            "allocation_code", "plan", "plan_name", "amount", "currency", "status",
            "source", "notes", "submitted_at", "reviewed_at", "rejection_reason",
            "created_at",
        ]
        read_only_fields = fields


class CustomerPurchaseSerializer(serializers.ModelSerializer):
    project_name = serializers.CharField(source="project.name", read_only=True)
    customer_username = serializers.CharField(source="customer.username", read_only=True)
    plan_name = serializers.CharField(source="plan.name", read_only=True, default=None)
    plan_version = serializers.IntegerField(source="plan.version", read_only=True, default=None)

    class Meta:
        model = CustomerPurchase
        fields = [
            "public_id", "customer_username", "project", "project_name", "allocation",
            "plan", "plan_name", "plan_version", "purchase_amount", "currency", "status",
            "cooling_period_months", "instalment_count", "approved_at", "created_at",
        ]
        read_only_fields = fields


class PurchasePaymentReceiptSerializer(serializers.ModelSerializer):
    payment_public_id = serializers.CharField(source="payment.public_id", read_only=True)
    file_available = serializers.SerializerMethodField()

    class Meta:
        model = PurchasePaymentReceipt
        fields = [
            "id", "payment", "payment_public_id", "reference", "file", "file_available",
            "is_verified", "created_at",
        ]
        read_only_fields = fields

    def get_file_available(self, obj):
        return bool(obj.file)


class PurchasePaymentSerializer(serializers.ModelSerializer):
    purchase_public_id = serializers.CharField(source="purchase.public_id", read_only=True)
    receipts = PurchasePaymentReceiptSerializer(many=True, read_only=True)

    class Meta:
        model = PurchasePayment
        fields = [
            "public_id", "purchase_public_id", "amount", "currency", "payment_mode",
            "reference", "status", "verified_at", "rejection_reason",
            "reversal_of", "reversed_at", "created_at", "receipts",
        ]
        read_only_fields = fields


class ReconciliationRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReconciliationRecord
        fields = [
            "id", "reference", "kind", "amount", "currency", "status", "notes",
            "detail", "created_at",
        ]
        read_only_fields = fields


class CashbackInstalmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = CashbackInstalment
        fields = [
            "id", "number", "due_date", "amount", "status", "approved_at",
            "paid_at", "payment_reference", "notes",
        ]
        read_only_fields = fields


class CashbackScheduleSerializer(serializers.ModelSerializer):
    instalments = CashbackInstalmentSerializer(many=True, read_only=True)
    purchase_public_id = serializers.CharField(source="purchase.public_id", read_only=True)

    class Meta:
        model = CashbackSchedule
        fields = [
            "public_id", "purchase_public_id", "plan", "plan_version", "plan_percentage",
            "cooling_period_months", "instalment_count", "total_amount", "monthly_amount",
            "final_instalment_amount", "start_date", "status", "generated_at", "instalments",
        ]
        read_only_fields = fields


class PurchaseDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseDocument
        fields = ["id", "document_type", "title", "is_verified", "created_at"]
        read_only_fields = fields


class AccountStatementSerializer(serializers.ModelSerializer):
    class Meta:
        model = AccountStatement
        fields = ["public_id", "period_start", "period_end", "status", "summary", "created_at"]
        read_only_fields = fields


class PaymentRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentRecord
        fields = [
            "id", "booking", "amount", "currency", "payment_mode", "reference",
            "status", "verified_at", "created_at",
        ]
        read_only_fields = fields


class LeadSerializer(serializers.ModelSerializer):
    interested_project_name = serializers.CharField(
        source="interested_project.name", read_only=True, default=None
    )

    class Meta:
        model = Lead
        fields = [
            "id", "full_name", "phone", "email", "interested_project",
            "interested_project_name", "message", "source", "status", "agent",
            "assigned_agent_label", "consent_to_contact", "created_at", "priority", "budget_min",
            "budget_max", "requirements", "next_follow_up_at", "last_contacted_at", "interested_property",
        ]
        read_only_fields = ["id", "status", "agent", "assigned_agent_label", "created_at"]

    def validate_consent_to_contact(self, value):
        if not value:
            raise serializers.ValidationError("Contact consent is required.")
        return value


class ReferralSerializer(serializers.ModelSerializer):
    class Meta:
        model = Referral
        fields = ["id", "code", "customer", "status", "notes", "created_at"]
        read_only_fields = ["id", "status", "created_at"]


class LeadAssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeadAssignment
        fields = ["id", "lead", "agent", "assigned_by", "notes", "created_at"]
        read_only_fields = fields


class LeadActivitySerializer(serializers.ModelSerializer):
    class Meta:
        model = LeadActivity
        fields = ["id", "lead", "agent", "activity_type", "occurred_at", "summary", "next_action", "next_follow_up_at", "created_at"]
        read_only_fields = ["id", "lead", "agent", "created_at"]


class SiteVisitSerializer(serializers.ModelSerializer):
    project_name = serializers.CharField(source="project.name", read_only=True)

    class Meta:
        model = SiteVisit
        fields = ["id", "lead", "customer", "project", "project_name", "selected_plots", "agent", "starts_at", "ends_at", "meeting_location", "status", "customer_feedback", "next_action", "created_at"]
        read_only_fields = ["id", "customer", "agent", "status", "created_at"]


class CommissionEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = CommissionEntry
        fields = ["id", "purchase", "partnership", "project", "allocation", "amount", "base_amount", "commission_rate", "calculation_basis", "tax_deduction", "status", "reference", "payment_reference", "earned_at", "approved_at", "paid_at", "created_at"]
        read_only_fields = fields


class ProjectAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = [
            "id", "name", "slug", "location", "short_description", "description",
            "property_type", "hero_image_url", "publication_status", "verified_title_status",
            "documents_status", "display_order", "is_demo",
        ]
