# Business Rules & State Machines — FarmConnect

## 1. Fixed 10% Commission Model

- `eligible_animal_amount`: Final agreed order price (original listing price OR accepted negotiation counter-offer) × quantity.
- `commission_rate`: Fixed `0.1000` (10%), snapshotted per order.
- `commission_amount = round_half_up(eligible_animal_amount * 0.10, 2)`
- `seller_allocation = eligible_animal_amount - commission_amount` (90% standard share)
- **Delivery Fee**: Tracked separately (`delivery_fee`); 0% commission applied by default.
- **Payment Processing Cost**: Default assumption is FarmConnect bears processing charges (`fee_borne_by = "platform"`).

## 2. ₹500 Configurable Cancellation Fee

Default setting `cancellation_fee_inr = 500.00`.
- **Does NOT apply** to unpaid orders (`awaiting_payment`, `payment_failed`).
- **Does NOT apply** to failed payments or seller-caused cancellations (`seller_unavailable`, `animal_unavailable`, `incorrect_listing`, `health_concern`, `fraud_concern`).
- **Applies only** to eligible buyer-initiated cancellations after payment verification, and requires explicit checkbox confirmation before submission.

## 3. State Machines (`app/utils/state_machine.py`)

- **Listing**: `draft → submitted → under_review → approved → active → paused/reserved/sold/expired/removed`
- **Purchase Request**: `pending ↔ counter_offered → accepted → converted_to_order` (or `rejected/cancelled/expired`)
- **Order**: `created → awaiting_payment → paid → confirmed → ready_for_fulfillment → fulfilled → completed` (alternatives: `payment_failed`, `cancelled`, `refund_pending → refunded`, `disputed`)
- **Inventory**: `available → reserved → sold` (with atomic release on cancellation/full refund)
- **Advertisement**: `draft → pending → approved → scheduled → active → expired/paused/removed`
- **Refund**: `requested → under_review → approved → processing → completed/failed`
- **Complaint**: `open → under_review → awaiting_response/escalated → resolved → closed/reopened`

## 4. Animal Welfare & Compliance Assumptions

- Only legally permitted domesticated farm animals and birds are allowed.
- Protected wildlife and prohibited species are excluded from enabled categories.
- Health & vaccination details are explicitly marked as **seller-provided disclosures** (not independent veterinary certification).
- Verification badges reflect identity/farm review only, never veterinary clearance.
- Review all templates with qualified Indian legal, tax, and animal-welfare counsel prior to commercial launch.
