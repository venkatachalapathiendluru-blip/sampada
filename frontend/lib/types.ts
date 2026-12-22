export type UserRole =
  | "OWNER"
  | "ADMIN"
  | "SALES"
  | "ACCOUNTS"
  | "DOCUMENTS"
  | "AGENT"
  | "CUSTOMER"
  | "DEVELOPER";

export type AuthUser = {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  role: UserRole;
  phone?: string;
  is_verified: boolean;
};

export type AuthResponse = {
  token: string;
  user?: AuthUser;
};

export type ProjectLocation = {
  address: string;
  city: string;
  district: string;
  state: string;
  postal_code: string;
  latitude: string | null;
  longitude: string | null;
  map_url: string;
  coordinates_verified: boolean;
};

export type ProjectDocumentPublic = {
  id: number;
  document_type: string;
  title: string;
  reference: string;
  verified: boolean;
  file: string;
};

export type Project = {
  id: number;
  name: string;
  slug: string;
  location: string;
  short_description: string;
  description: string;
  property_type: string;
  relationship_type: "COMPANY_OWNED" | "DEVELOPER_PARTNERSHIP" | "MARKETING_ONLY" | "PENDING_REVIEW";
  legal_owner_name?: string;
  seller_name?: string;
  edr_role?: string;
  hero_image_url: string;
  publication_status: string;
  is_demo: boolean;
  verified_title_status: string;
  documents_status: string;
  structured_location: ProjectLocation | null;
  documents: ProjectDocumentPublic[];
  developer_name?: string;
  survey_numbers?: string;
  land_area_sqyd?: string | null;
  land_area_sqft?: string | null;
  layout_approval_status?: string;
  layout_approval_reference?: string;
  rera_status?: string;
  rera_number?: string;
  images?: { id: number; image: string; alt_text: string; caption: string }[];
  allocations?: PropertyAllocation[];
};

export type PropertyAllocation = {
  public_id: string;
  plot_number: string;
  code: string;
  label: string;
  dimensions: string;
  area_sqyd: string | null;
  area_sqft: string | null;
  facing: string;
  road_width: string | null;
  base_price: string | null;
  additional_charges: string;
  total_customer_price: string | null;
  allocation_value: string | null;
  status: "AVAILABLE" | "RESERVED" | "UNDER_REVIEW" | "BOOKED" | "SOLD" | "BLOCKED";
  cashback_offer: CashbackPlanOption | null;
};

export type Instalment = {
  id?: number;
  number: number;
  due_date: string;
  amount: string;
  status?: string;
  approved_at?: string | null;
  paid_at?: string | null;
  payment_reference?: string;
  notes?: string;
};

export type Calculation = {
  purchase_amount: string;
  total_cashback: string;
  monthly_amount: string;
  final_instalment_amount: string;
  cooling_period_months: number;
  instalment_count: number;
  total_months: number;
  start_date: string;
  first_payment_date: string;
  final_payment_date: string;
  instalments: Instalment[];
  disclaimer: string;
  plan_source: "ACTIVE_PLAN" | "ILLUSTRATIVE_DEFAULT";
};

export type Application = {
  public_id: string;
  customer_username: string;
  project: number;
  project_name: string;
  allocation: string | null;
  allocation_code: string | null;
  plan: number | null;
  plan_name: string | null;
  amount: string;
  currency: string;
  status: string;
  source: string;
  notes: string;
  submitted_at: string;
  reviewed_at: string | null;
  rejection_reason: string;
  created_at: string;
  assigned_agent_label?: string;
};

export type Purchase = {
  public_id: string;
  customer_username: string;
  project: number;
  project_name: string;
  allocation: string | null;
  plan: number | null;
  plan_name: string | null;
  plan_version: number | null;
  purchase_amount: string;
  currency: string;
  status: string;
  cooling_period_months: number;
  instalment_count: number;
  approved_at: string;
  created_at: string;
};

export type PaymentReceipt = {
  id: number;
  payment: number;
  payment_public_id: string;
  reference: string;
  file: string;
  file_available: boolean;
  is_verified: boolean;
  created_at: string;
};

export type PurchasePayment = {
  public_id: string;
  purchase_public_id: string;
  amount: string;
  currency: string;
  payment_mode: string;
  reference: string;
  status: string;
  verified_at: string | null;
  rejection_reason: string;
  reversal_of: string | null;
  reversed_at: string | null;
  created_at: string;
  receipts?: PaymentReceipt[];
};

export type CashbackPlanOption = {
  id: number;
  name: string;
  description: string;
  duration_months: number;
  cooling_period_months: number;
  payout_months: number;
  proposed_total_percentage: string;
  status: string;
};

export type CashbackPlanAdmin = CashbackPlanOption & {
  family_id: string;
  version: number;
  supersedes: number | null;
  created_by: number | null;
  created_by_username: string | null;
  created_at: string;
  approvals?: {
    id: number;
    approval_type: string;
    approver_username: string;
    approved_at: string;
    reference: string;
  }[];
};

export type ReconciliationRecord = {
  id: number;
  reference: string;
  kind: string;
  amount: string;
  currency: string;
  status: string;
  notes: string;
  detail: Record<string, unknown>;
  created_at: string;
};

export type CashbackSchedule = {
  public_id: string;
  purchase_public_id: string;
  plan: number;
  plan_version: number;
  plan_percentage: string;
  cooling_period_months: number;
  instalment_count: number;
  total_amount: string;
  monthly_amount: string;
  final_instalment_amount: string;
  start_date: string;
  status: string;
  generated_at: string;
  instalments: Instalment[];
};

export type PurchaseDocument = {
  id: number;
  document_type: string;
  title: string;
  is_verified: boolean;
  created_at: string;
};

export type AccountStatement = {
  public_id: string;
  period_start: string;
  period_end: string;
  status: string;
  summary: Record<string, unknown> | null;
  created_at: string;
};

export type LegacyPayment = {
  id: number;
  booking: string;
  amount: string;
  currency: string;
  payment_mode: string;
  reference: string;
  status: string;
  verified_at: string | null;
  created_at: string;
};

export type CustomerDashboard = {
  profile: AuthUser;
  total_purchase_value: string;
  active_purchase_count: number;
  purchase_application_count: number;
  total_payments_recorded: string;
  total_payments_verified: string;
  proposed_cashback: string;
  cashback_paid: string;
  cashback_pending_approval: string;
  cooling_period_status: "SCHEDULE_ACTIVE" | "NOT_STARTED";
  cooling_period_months: number | null;
  next_instalment: {
    number: number;
    due_date: string;
    amount: string;
    status: string;
  } | null;
};

export type AdminDashboard = {
  total_customers: number;
  new_customers_30d: number;
  purchase_applications: number;
  pending_purchase_approvals: number;
  approved_purchases: number;
  payments_awaiting_verification: number;
  active_cashback_schedules: number;
  cashback_pending_approval: number;
  cashback_paid: string;
  upcoming_obligations: string;
  project_allocation_summary: { name: string; allocations: number }[];
  agent_count: number;
};

export type OwnerDashboard = {
  total_applications: number;
  total_approved_purchase_value: string;
  verified_funds_received: string;
  unverified_submissions: string;
  scheduled_cashback_obligations: string;
  approved_cashback_obligations: string;
  paid_cashback: string;
  overdue_obligations: string;
  upcoming_obligations: string;
  reconciliation_pending: number;
  reconciliation_discrepancies: number;
  remaining_cashback_liability: string;
  payments_due_this_month: string;
  failed_payments: number;
  available_reconciled_funds: string;
  commission_income_received: string;
  actual_property_income: string;
  actual_property_expenses: string;
  funding_shortfall: boolean;
};

export type OwnerReport = {
  monthly_purchase_volume: { month: string | null; total: string; count: number }[];
  monthly_disbursements: { month: string | null; total: string }[];
  note?: string;
  actual_income?: string;
  actual_expenses?: string;
  commission_received?: string;
};

export type OwnerProjectFinancial = {
  project: string;
  allocation_value: string;
  customers: number;
};

export type OwnerLiability = {
  due_date: string;
  amount: string;
  count: number;
};

export type AgentDashboard = {
  agent: AuthUser;
  agent_code: string | null;
  verification_status: string;
  referral_count: number;
  converted_referrals: number;
  lead_count: number;
  commission_entries: CommissionEntry[];
  commission_status_note: string;
};

export type Referral = {
  id: number;
  code: string;
  customer: number | null;
  status: string;
  notes: string;
  created_at: string;
};

export type Lead = {
  id: number;
  full_name: string;
  phone: string;
  email: string;
  interested_project: number | null;
  interested_project_name: string | null;
  message: string;
  source: string;
  status: string;
  consent_to_contact: boolean;
  created_at: string;
  assigned_agent_label?: string;
  priority?: string;
  budget_min?: string | null;
  budget_max?: string | null;
  requirements?: string;
  next_follow_up_at?: string | null;
  interested_property?: number | null;
};

export type CustomerProfile = {
  public_id: string;
  verification_status: string;
  address: string;
  city: string;
  state: string;
  postal_code: string;
  preferred_property_type: string;
  preferred_project: number | null;
  budget_min: string | null;
  budget_max: string | null;
  plot_size_requirement: string;
  purchase_purpose: string;
  expected_purchase_timeline: string;
  communication_preference: string;
  contact_consent: boolean;
  consent_updated_at: string | null;
};

export type SiteVisit = {
  id: number;
  lead: number;
  project: number;
  project_name: string;
  starts_at: string;
  ends_at: string | null;
  meeting_location: string;
  status: string;
  customer_feedback: string;
  next_action: string;
};

export type CommissionEntry = {
  id: number;
  purchase: string | null;
  amount: string;
  status: string;
  reference: string;
  created_at: string;
};

export type EnquiryPayload = {
  full_name: string;
  phone: string;
  email?: string;
  project?: string;
  message?: string;
  consent_to_contact: boolean;
};
