from django.urls import path

from . import views

urlpatterns = [
    # Auth
    path("auth/register/", views.register, name="api-register"),
    path("auth/login/", views.login, name="api-login"),
    path("auth/logout/", views.logout, name="api-logout"),
    path("auth/me/", views.me, name="api-me"),
    # Public
    path("public/projects/", views.public_projects, name="api-public-projects"),
    path("public/projects/<slug:slug>/", views.public_project_detail, name="api-public-project"),
    path("public/plans/", views.public_plans, name="api-public-plans"),
    path("public/calculator/", views.CalculatorView.as_view(), name="api-public-calculator"),
    path("public/enquiries/", views.EnquiryCreateView.as_view(), name="api-public-enquiries"),
    # Customer
    path("customer/dashboard/", views.customer_dashboard, name="api-customer-dashboard"),
    path("customer/purchases/", views.customer_purchases, name="api-customer-purchases"),
    path("customer/transactions/", views.customer_transactions, name="api-customer-transactions"),
    path(
        "customer/cashback-schedules/",
        views.customer_cashback_schedules,
        name="api-customer-cashback",
    ),
    path("customer/profile/", views.customer_profile, name="api-customer-profile"),
    path("customer/documents/", views.customer_documents, name="api-customer-documents"),
    path("customer/documents/<int:pk>/download/", views.customer_document_download, name="api-customer-document-download"),
    path("customer/statements/", views.customer_statements, name="api-customer-statements"),
    path("customer/receipts/", views.customer_receipts, name="api-customer-receipts"),
    path(
        "customer/receipts/<int:pk>/download/",
        views.customer_receipt_download,
        name="api-customer-receipt-download",
    ),
    # Agent
    path("agent/dashboard/", views.agent_dashboard, name="api-agent-dashboard"),
    path("agent/referrals/", views.agent_referrals, name="api-agent-referrals"),
    path("agent/leads/", views.agent_leads, name="api-agent-leads"),
    path("agent/leads/<int:pk>/", views.agent_lead_detail, name="api-agent-lead-detail"),
    path("agent/leads/<int:pk>/activity/", views.agent_lead_activity, name="api-agent-lead-activity"),
    path("agent/site-visits/", views.agent_site_visits, name="api-agent-site-visits"),
    path("agent/commissions/", views.agent_commissions, name="api-agent-commissions"),
    path("developer/dashboard/", views.developer_dashboard, name="api-developer-dashboard"),
    # Admin
    path("admin/dashboard/", views.admin_dashboard, name="api-admin-dashboard"),
    path("admin/leads/", views.admin_leads, name="api-admin-leads"),
    path("admin/leads/<int:pk>/assign/", views.admin_assign_lead, name="api-admin-assign-lead"),
    path("admin/purchases/", views.admin_purchases, name="api-admin-purchases"),
    path(
        "admin/purchases/<uuid:public_id>/review/",
        views.admin_review_purchase,
        name="api-admin-review-purchase",
    ),
    path(
        "admin/purchases/<uuid:public_id>/approve/",
        views.admin_approve_purchase,
        name="api-admin-approve-purchase",
    ),
    path(
        "admin/purchases/<uuid:public_id>/reject/",
        views.admin_reject_purchase,
        name="api-admin-reject-purchase",
    ),
    path(
        "admin/purchases/<uuid:purchase_public_id>/record-payment/",
        views.admin_record_payment,
        name="api-admin-record-payment",
    ),
    path("admin/payments/", views.admin_payments, name="api-admin-payments"),
    path(
        "admin/payments/<uuid:public_id>/verify/",
        views.admin_verify_payment,
        name="api-admin-verify-payment",
    ),
    path(
        "admin/payments/<uuid:public_id>/reject/",
        views.admin_reject_payment,
        name="api-admin-reject-payment",
    ),
    path(
        "admin/payments/<uuid:public_id>/request-reversal/",
        views.admin_request_payment_reversal,
        name="api-admin-request-payment-reversal",
    ),
    path(
        "admin/payments/<uuid:public_id>/approve-reversal/",
        views.admin_approve_payment_reversal,
        name="api-admin-approve-payment-reversal",
    ),
    path("admin/cashback-plans/", views.admin_cashback_plans, name="api-admin-cashback-plans"),
    path(
        "admin/cashback-plans/<int:pk>/",
        views.admin_cashback_plan_detail,
        name="api-admin-cashback-plan-detail",
    ),
    path(
        "admin/cashback-plans/<int:pk>/approvals/",
        views.admin_cashback_plan_approval,
        name="api-admin-cashback-plan-approval",
    ),
    path(
        "admin/cashback-plans/<int:pk>/activate/",
        views.admin_activate_cashback_plan,
        name="api-admin-activate-cashback-plan",
    ),
    path(
        "admin/cashback-plans/<int:pk>/publish/",
        views.admin_publish_cashback_plan,
        name="api-admin-publish-cashback-plan",
    ),
    path(
        "admin/cashback-plans/<int:pk>/deactivate/",
        views.admin_deactivate_cashback_plan,
        name="api-admin-deactivate-cashback-plan",
    ),
    path(
        "admin/cashback-plans/<int:pk>/new-version/",
        views.admin_new_cashback_plan_version,
        name="api-admin-new-cashback-plan-version",
    ),
    path(
        "admin/cashback-schedules/",
        views.admin_cashback_schedules,
        name="api-admin-cashback-schedules",
    ),
    path(
        "admin/reconciliations/",
        views.admin_reconciliations,
        name="api-admin-reconciliations",
    ),
    path(
        "admin/reconciliations/<int:pk>/reconcile/",
        views.admin_reconcile_record,
        name="api-admin-reconcile-record",
    ),
    path("admin/funding/", views.admin_record_cashback_funding, name="api-admin-record-funding"),
    path("admin/documents/", views.admin_documents, name="api-admin-documents"),
    path("admin/documents/<int:pk>/download/", views.admin_document_download, name="api-admin-document-download"),
    path(
        "admin/documents/<int:pk>/verify/",
        views.admin_verify_document,
        name="api-admin-verify-document",
    ),
    path("admin/cashback/", views.admin_cashback, name="api-admin-cashback"),
    path(
        "admin/cashback/<int:pk>/approve/",
        views.admin_approve_cashback,
        name="api-admin-approve-cashback",
    ),
    path(
        "admin/cashback/<int:pk>/record-disbursement/",
        views.admin_record_disbursement,
        name="api-admin-record-disbursement",
    ),
    path(
        "admin/purchases/<uuid:purchase_public_id>/generate-schedule/",
        views.admin_generate_schedule,
        name="api-admin-generate-schedule",
    ),
    path(
        "admin/approved-purchases/",
        views.admin_approved_purchases,
        name="api-admin-approved-purchases",
    ),
    path(
        "admin/cashback/<int:pk>/mark-due/",
        views.admin_mark_instalment_due,
        name="api-admin-mark-due",
    ),
    path(
        "admin/cashback/<int:pk>/submit-for-approval/",
        views.admin_submit_instalment,
        name="api-admin-submit-instalment",
    ),
    path(
        "admin/cashback/<int:pk>/request-reversal/",
        views.admin_request_reversal,
        name="api-admin-request-reversal",
    ),
    path(
        "admin/cashback/<int:pk>/approve-reversal/",
        views.admin_approve_reversal,
        name="api-admin-approve-reversal",
    ),
    # Owner
    path("owner/dashboard/", views.owner_dashboard, name="api-owner-dashboard"),
    path("owner/reports/", views.owner_reports, name="api-owner-reports"),
    path("owner/reports/export/", views.owner_report_export, name="api-owner-report-export"),
    path(
        "owner/project-financials/",
        views.owner_project_financials,
        name="api-owner-project-financials",
    ),
    path(
        "owner/cashback-liabilities/",
        views.owner_cashback_liabilities,
        name="api-owner-cashback-liabilities",
    ),
]
