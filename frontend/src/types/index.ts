export interface ApiResponse<T> {
  success: boolean
  message?: string
  data: T
  metadata?: {
    page?: number
    per_page?: number
    total?: number
    total_pages?: number
    has_next?: boolean
    has_prev?: boolean
    unread_count?: number
  }
  error_code?: string
  field_errors?: Record<string, string>
}

export interface UserProfile {
  id: string
  avatar_url?: string | null
  bio?: string | null
  state?: string | null
  district?: string | null
  city?: string | null
  postal_code?: string | null
  farm_name?: string | null
  farm_description?: string | null
  years_of_experience?: number | null
  business_type?: string | null
  animal_categories?: string[]
  seller_policies?: string | null
  operating_hours?: string | null
  seller_verification_status: string
  payment_onboarding_status: string
  is_verified_seller: boolean
  privacy_show_phone?: boolean
  privacy_show_email?: boolean
}

export interface User {
  id: string
  full_name: string
  mobile?: string
  email?: string | null
  roles: string[]
  status: string
  preferred_language: string
  is_mobile_verified: boolean
  is_email_verified: boolean
  is_demo_data?: boolean
  created_at?: string
  last_login_at?: string
  profile?: UserProfile | null
}

export interface Category {
  id: string
  name: string
  slug: string
  group_name: string
  parent_id?: string | null
  description?: string | null
  image_url?: string | null
  display_order: number
  is_enabled: boolean
  is_restricted: boolean
  allow_multi_quantity: boolean
  active_listing_count?: number
  fields?: CategoryField[]
}

export interface CategoryField {
  id: string
  field_key: string
  label: string
  field_type: string
  options: string[]
  unit?: string | null
  is_required: boolean
}

export interface PublicSeller {
  id: string
  full_name: string
  farm_name?: string | null
  business_type?: string | null
  city?: string | null
  district?: string | null
  state?: string | null
  avatar_url?: string | null
  seller_verification_status: string
  years_of_experience?: number | null
  farm_description?: string | null
  is_verified_seller: boolean
  is_demo_data?: boolean
}

export interface ListingMedia {
  id: string
  url: string
  media_type: string
  alt_text?: string | null
  is_cover: boolean
  display_order: number
}

export interface Listing {
  id: string
  seller_id: string
  category_id: string
  category_name?: string | null
  category_slug?: string | null
  category_group?: string | null
  allow_multi_quantity: boolean
  title: string
  breed: string
  gender?: string | null
  age_months?: number | null
  age_label?: string | null
  color?: string | null
  identification_number?: string | null
  description: string
  health_summary?: string | null
  health_disclosure_note?: string
  vaccination_info?: string | null
  milk_production_lpd?: string | null
  weight_kg?: string | null
  price: string
  unit_type: string
  currency: string
  negotiation_enabled: boolean
  min_acceptable_price?: string | null
  quantity: number
  available_quantity: number
  reserved_quantity: number
  sold_quantity: number
  inventory_status: string
  collection_available: boolean
  delivery_available: boolean
  delivery_fee_estimate: string
  delivery_terms?: string | null
  state: string
  district: string
  city: string
  postal_code?: string | null
  private_collection_address?: string | null
  location_label: string
  status: string
  moderation_reason?: string | null
  is_featured?: boolean
  active_ad_id?: string | null
  is_wishlisted?: boolean
  is_demo_data?: boolean
  views_count: number
  clicks_count: number
  cover_image: string
  media: ListingMedia[]
  attributes: Record<string, string>
  seller?: PublicSeller
  seller_reviews?: Review[]
  seller_avg_rating?: number | null
  seller_review_count?: number
  published_at?: string | null
  created_at?: string
}

export interface NegotiationOffer {
  id: string
  offered_by_id: string
  offered_by_name?: string
  offered_by_role: string
  unit_price: string
  message?: string | null
  status: string
  created_at: string
}

export interface PurchaseRequest {
  id: string
  listing_id: string
  listing_title?: string
  listing_breed?: string
  listing_image?: string
  listing_status?: string
  buyer_id: string
  buyer_name?: string
  seller_id: string
  seller_name?: string
  seller_farm?: string
  quantity: number
  original_listing_price: string
  requested_unit_price: string
  agreed_unit_price?: string | null
  total_estimated: string
  currency: string
  fulfillment_type: string
  delivery_address?: string | null
  delivery_fee: string
  requested_date?: string | null
  message?: string | null
  status: string
  order_id?: string | null
  offers: NegotiationOffer[]
  created_at: string
}

export interface OrderItem {
  id: string
  listing_id: string
  title: string
  breed?: string
  image?: string
  quantity: number
  unit_price: string
  subtotal: string
}

export interface Order {
  id: string
  order_number: string
  buyer_id: string
  buyer_name?: string
  seller_id: string
  seller_name?: string
  seller_farm?: string
  currency: string
  eligible_amount: string
  delivery_fee: string
  total_amount: string
  commission_rate: string
  commission_amount: string
  seller_allocation: string
  paid_amount: string
  cancellation_fee: string
  status: string
  payment_status: string
  fulfillment_type: string
  settlement_status: string
  cancellation_reason?: string | null
  cancellation_note?: string | null
  items: OrderItem[]
  status_history?: Array<{ id: string; from_status?: string; to_status: string; reason?: string; created_at: string }>
  delivery?: {
    id: string
    status: string
    delivery_address?: string
    delivery_fee: string
    transport_details?: string
    welfare_acknowledged: boolean
    tracking_note: string
    history: Array<{ id: string; status: string; note?: string; created_at: string }>
  } | null
  collection?: {
    id: string
    collection_location?: string
    scheduled_date?: string
    status: string
    seller_handover_at?: string
    buyer_confirmed_at?: string
    notes?: string
  } | null
  payments?: Payment[]
  commission?: Commission | null
  settlement?: Settlement | null
  is_demo_data?: boolean
  created_at: string
}

export interface Payment {
  id: string
  order_id: string
  order_number?: string
  buyer_id: string
  buyer_name?: string
  seller_id: string
  seller_name?: string
  payment_type: string
  provider: string
  is_mock: boolean
  mode_label: string
  provider_order_id?: string
  provider_payment_id?: string
  payment_method?: string
  amount: string
  eligible_animal_amount: string
  delivery_amount: string
  status: string
  reconciliation_status: string
  failure_reason?: string | null
  paid_at?: string | null
  created_at: string
}

export interface Commission {
  id: string
  order_id: string
  order_number?: string
  seller_id: string
  seller_name?: string
  category_name?: string
  eligible_sale_amount: string
  commission_rate: string
  gross_commission: string
  refunded_commission: string
  net_commission: string
  seller_allocation: string
  seller_adjustment: string
  status: string
  is_mock: boolean
  effective_at: string
}

export interface Settlement {
  id: string
  order_id: string
  order_number?: string
  seller_id: string
  seller_name?: string
  provider: string
  provider_transfer_ref?: string | null
  gross_seller_share: string
  adjustments: string
  net_payable: string
  status: string
  notes?: string | null
  is_mock: boolean
  settled_at?: string | null
  created_at: string
}

export interface Refund {
  id: string
  order_id: string
  order_number?: string
  payment_id: string
  requested_by_name?: string
  provider_refund_id?: string | null
  refund_type: string
  amount: string
  commission_reversal: string
  seller_adjustment: string
  reason: string
  admin_note?: string | null
  status: string
  is_mock: boolean
  processed_at?: string | null
  created_at: string
}

export interface AdvertisementPackage {
  id: string
  name: string
  slug: string
  description?: string
  duration_days: number
  price: string
  placement: string
  priority: number
  is_sample_pricing: boolean
}

export interface Advertisement {
  id: string
  seller_id: string
  seller_name?: string
  listing_id: string
  listing_title?: string
  package_name?: string
  duration_days?: number
  placement: string
  fee_amount: string
  payment_status: string
  status: string
  starts_at?: string | null
  ends_at?: string | null
  impressions_count: number
  clicks_count: number
  listing?: Listing
  created_at: string
}

export interface Conversation {
  id: string
  subject?: string | null
  listing_id?: string | null
  listing_title?: string | null
  participants: Array<{ id: string; full_name: string; farm_name?: string | null; roles: string[] }>
  unread_count: number
  is_blocked: boolean
  last_message?: Message | null
  last_message_at: string
}

export interface Message {
  id: string
  conversation_id: string
  sender_id: string
  sender_name?: string
  body: string
  is_reported: boolean
  created_at: string
}

export interface AppNotification {
  id: string
  type: string
  title: string
  message: string
  link?: string | null
  is_read: boolean
  created_at: string
}

export interface Review {
  id: string
  order_id: string
  order_number?: string
  listing_id?: string | null
  listing_title?: string | null
  reviewer_id: string
  reviewer_name?: string
  target_user_id: string
  target_user_name?: string
  direction: string
  rating: number
  communication_rating?: number | null
  accuracy_rating?: number | null
  comment: string
  status: string
  is_demo_data?: boolean
  responses: Array<{ id: string; responder_name?: string; body: string; created_at: string }>
  created_at: string
}

export interface Complaint {
  id: string
  ticket_number: string
  user_id: string
  user_name?: string
  order_id?: string | null
  listing_id?: string | null
  category: string
  subject: string
  description: string
  priority: string
  status: string
  admin_response?: string | null
  internal_notes?: string | null
  messages: Array<{ id: string; sender_name?: string; is_admin: boolean; body: string; created_at: string }>
  created_at: string
}
