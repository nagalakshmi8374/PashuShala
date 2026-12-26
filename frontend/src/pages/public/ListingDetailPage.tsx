import React, { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  AlertTriangle,
  ArrowLeft,
  Flag,
  Heart,
  MapPin,
  MessageSquare,
  ShoppingCart,
  ShieldCheck,
  Truck,
  Store,
  Info,
  Megaphone,
} from 'lucide-react'
import { api, FALLBACK_ANIMAL_IMAGE, formatINR, getApiError } from '../../services/api'
import { Listing } from '../../types'
import { useAuth } from '../../context/AuthContext'
import { useToast } from '../../context/ToastContext'
import {
  CommissionPreviewCard,
  ErrorState,
  PageLoader,
  RatingStars,
  StatusBadge,
  VerifiedBadge,
} from '../../components/common/CommonUI'
import { ModalDialog } from '../../components/common/ModalDialog'

export const ListingDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const { isAuthenticated, user } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()

  const [selectedImg, setSelectedImg] = useState(0)
  const [reqOpen, setReqOpen] = useState(false)
  const [reportOpen, setReportOpen] = useState(false)

  // Purchase request form state
  const [qty, setQty] = useState(1)
  const [proposedPrice, setProposedPrice] = useState('')
  const [fulfillment, setFulfillment] = useState<'collection' | 'delivery'>('collection')
  const [deliveryAddr, setDeliveryAddr] = useState('')
  const [reqMsg, setReqMsg] = useState('')
  const [submitting, setSubmitting] = useState(false)

  // Report form state
  const [reportCat, setReportCat] = useState('fraud')
  const [reportDesc, setReportDesc] = useState('')

  const { data: listing, isLoading, isError, refetch } = useQuery<Listing>({
    queryKey: ['listing-detail', id],
    queryFn: async () => (await api.get(`/listings/${id}`)).data.data,
    enabled: Boolean(id),
  })

  if (isLoading) return <PageLoader />
  if (isError || !listing) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-16">
        <ErrorState message="This listing could not be found or is no longer publicly available." />
        <div className="text-center mt-4">
          <Link to="/marketplace" className="fc-btn-primary">Back to Marketplace</Link>
        </div>
      </div>
    )
  }

  const images = listing.media?.length ? listing.media : [{ id: 'cover', url: listing.cover_image, alt_text: listing.title, is_cover: true, display_order: 0, media_type: 'image' }]
  const isOwner = user?.id === listing.seller_id

  const handleWishlist = async () => {
    if (!isAuthenticated) {
      navigate('/login')
      return
    }
    try {
      if (listing.is_wishlisted) {
        await api.delete(`/wishlist/${listing.id}`)
        toast.info('Removed from wishlist.')
      } else {
        await api.post('/wishlist', { listing_id: listing.id })
        toast.success('Saved to wishlist!')
      }
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  const handleAddToCart = async () => {
    if (!isAuthenticated) {
      navigate('/login')
      return
    }
    try {
      await api.post('/cart/items', { listing_id: listing.id, quantity: 1 })
      toast.success('Added to cart!')
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  const handleContactSeller = async () => {
    if (!isAuthenticated) {
      navigate('/login')
      return
    }
    try {
      const res = await api.post('/conversations', {
        recipient_id: listing.seller_id,
        listing_id: listing.id,
        subject: `Inquiry: ${listing.title}`,
        initial_message: `Namaste, I am interested in your listing "${listing.title}" (${formatINR(listing.price)}). Is it available for inspection?`,
      })
      const convId = res.data.data.id
      navigate(`/buyer/messages/${convId}`)
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  const openPurchaseRequest = () => {
    if (!isAuthenticated) {
      toast.info('Please log in to submit a purchase request.')
      navigate('/login')
      return
    }
    setProposedPrice(listing.price)
    setQty(1)
    setReqOpen(true)
  }

  const submitPurchaseRequest = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true)
    try {
      await api.post('/buyer/purchase-requests', {
        listing_id: listing.id,
        quantity: listing.allow_multi_quantity ? qty : 1,
        proposed_price: proposedPrice || listing.price,
        fulfillment_type: fulfillment,
        delivery_address: fulfillment === 'delivery' ? deliveryAddr : undefined,
        message: reqMsg,
        terms_accepted: true,
      })
      toast.success('Purchase request sent to seller!')
      setReqOpen(false)
      navigate('/buyer/purchase-requests')
    } catch (err) {
      toast.error(getApiError(err))
    } finally {
      setSubmitting(false)
    }
  }

  const submitReport = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true)
    try {
      await api.post(`/listings/${listing.id}/report`, {
        reason_category: reportCat,
        description: reportDesc,
      })
      toast.success('Report submitted. Thank you for keeping FarmConnect safe.')
      setReportOpen(false)
      setReportDesc('')
    } catch (err) {
      toast.error(getApiError(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      <div className="flex items-center justify-between gap-4">
        <Link to="/marketplace" className="inline-flex items-center gap-1.5 text-sm font-semibold text-forest hover:underline">
          <ArrowLeft className="h-4 w-4" /> Back to Marketplace
        </Link>
        <button
          type="button"
          onClick={() => setReportOpen(true)}
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-red-700 hover:underline"
        >
          <Flag className="h-3.5 w-3.5" /> Report Listing
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Image Gallery */}
        <div className="lg:col-span-7 space-y-3">
          <div className="fc-card overflow-hidden relative aspect-[4/3] bg-gray-100">
            <img
              src={images[selectedImg]?.url || FALLBACK_ANIMAL_IMAGE}
              alt={listing.title}
              onError={(e) => { (e.currentTarget as HTMLImageElement).src = FALLBACK_ANIMAL_IMAGE }}
              className="w-full h-full object-cover"
            />
            <div className="absolute top-3 left-3 flex gap-2">
              {listing.is_featured && (
                <span className="inline-flex items-center gap-1 rounded-full bg-harvest text-ink px-3 py-1 text-xs font-bold shadow">
                  <Megaphone className="h-3.5 w-3.5" /> Featured Advertisement
                </span>
              )}
              {listing.is_demo_data && (
                <span className="rounded-full bg-ink/80 text-white px-2.5 py-1 text-xs font-semibold">
                  Demonstration Data
                </span>
              )}
            </div>
          </div>

          {images.length > 1 && (
            <div className="flex gap-2.5 overflow-x-auto pb-1">
              {images.map((m, idx) => (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => setSelectedImg(idx)}
                  className={`h-20 w-24 shrink-0 rounded-xl overflow-hidden border-2 transition ${
                    selectedImg === idx ? 'border-forest' : 'border-transparent opacity-75 hover:opacity-100'
                  }`}
                >
                  <img src={m.url} alt="" className="w-full h-full object-cover" />
                </button>
              ))}
            </div>
          )}

          {/* Description & Details */}
          <div className="fc-card p-6 space-y-5">
            <div>
              <h2 className="text-lg font-bold text-ink">About this {listing.category_name || 'Animal'}</h2>
              <p className="text-sm text-ink/85 leading-relaxed mt-2 whitespace-pre-line">{listing.description}</p>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 pt-4 border-t border-gray-100 text-sm">
              <div><p className="text-xs text-muted">Breed</p><p className="font-semibold">{listing.breed}</p></div>
              <div><p className="text-xs text-muted">Age</p><p className="font-semibold">{listing.age_label || 'Not specified'}</p></div>
              <div><p className="text-xs text-muted">Gender</p><p className="font-semibold capitalize">{listing.gender || 'Not specified'}</p></div>
              {listing.milk_production_lpd && (
                <div><p className="text-xs text-muted">Milk Yield</p><p className="font-semibold">{listing.milk_production_lpd} L / day</p></div>
              )}
              {listing.weight_kg && (
                <div><p className="text-xs text-muted">Approx. Weight</p><p className="font-semibold">{listing.weight_kg} kg</p></div>
              )}
              {listing.color && (
                <div><p className="text-xs text-muted">Color</p><p className="font-semibold">{listing.color}</p></div>
              )}
              {listing.identification_number && (
                <div><p className="text-xs text-muted">Tag / ID</p><p className="font-semibold">{listing.identification_number}</p></div>
              )}
            </div>

            {/* Seller-provided health disclosure */}
            <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-4 space-y-2">
              <div className="flex items-start gap-2">
                <AlertTriangle className="h-4 w-4 text-amber-700 shrink-0 mt-0.5" aria-hidden="true" />
                <p className="text-xs font-semibold text-amber-900">
                  {listing.health_disclosure_note || 'Seller-provided information (not independently veterinary-verified)'}
                </p>
              </div>
              {listing.health_summary && <p className="text-sm text-ink"><strong>Health Notes:</strong> {listing.health_summary}</p>}
              {listing.vaccination_info && <p className="text-sm text-ink"><strong>Vaccination Info:</strong> {listing.vaccination_info}</p>}
            </div>
          </div>

          {/* Seller Reviews */}
          {listing.seller_reviews && listing.seller_reviews.length > 0 && (
            <div className="fc-card p-6 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-bold text-ink">Seller Reviews ({listing.seller_review_count})</h2>
                {listing.seller_avg_rating && (
                  <div className="flex items-center gap-1.5 text-sm font-bold text-ink">
                    <RatingStars rating={listing.seller_avg_rating} />
                    <span>{listing.seller_avg_rating} / 5</span>
                  </div>
                )}
              </div>
              <div className="space-y-3">
                {listing.seller_reviews.map((rev) => (
                  <div key={rev.id} className="border-t border-gray-100 pt-3">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-sm font-semibold text-ink">{rev.reviewer_name}</span>
                      <RatingStars rating={rev.rating} />
                    </div>
                    <p className="text-sm text-muted mt-1">{rev.comment}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Purchase Action Panel */}
        <div className="lg:col-span-5 space-y-4 lg:sticky lg:top-24">
          <div className="fc-card p-6 space-y-5">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-xs font-bold uppercase tracking-wide text-agri-medium">{listing.category_name}</p>
                <h1 className="text-2xl font-extrabold text-ink mt-1">{listing.title}</h1>
              </div>
              <StatusBadge status={listing.status} />
            </div>

            <div className="flex items-baseline gap-2">
              <span className="text-3xl font-extrabold text-forest">{formatINR(listing.price)}</span>
              <span className="text-sm text-muted">per {listing.unit_type}</span>
              {listing.negotiation_enabled && (
                <span className="ml-auto rounded-full bg-green-50 text-forest border border-green-200 px-2.5 py-0.5 text-xs font-semibold">
                  Negotiable
                </span>
              )}
            </div>

            <div className="text-sm space-y-2 text-ink/90">
              <p className="flex items-center gap-2"><MapPin className="h-4 w-4 text-earth" /> {listing.location_label}</p>
              <p className="flex items-center gap-2">
                <Store className="h-4 w-4 text-forest" />
                {listing.collection_available ? 'Self-collection available' : 'Collection not listed'}
              </p>
              <p className="flex items-center gap-2">
                <Truck className="h-4 w-4 text-forest" />
                {listing.delivery_available
                  ? `Seller delivery available (est. ${formatINR(listing.delivery_fee_estimate)})`
                  : 'Buyer self-collection only'}
              </p>
              <p className="flex items-center gap-2 text-xs text-muted">
                <Info className="h-4 w-4 shrink-0" />
                Availability: <strong className="text-ink">{listing.available_quantity}</strong> unit(s) available
              </p>
            </div>

            {listing.status === 'active' && !isOwner ? (
              <div className="space-y-2.5 pt-2">
                <button type="button" onClick={openPurchaseRequest} className="fc-btn-primary w-full py-3 text-base">
                  Request Purchase
                </button>
                <div className="grid grid-cols-2 gap-2.5">
                  <button type="button" onClick={handleContactSeller} className="fc-btn-secondary w-full">
                    <MessageSquare className="h-4 w-4" /> Contact Seller
                  </button>
                  <button type="button" onClick={handleAddToCart} className="fc-btn-secondary w-full">
                    <ShoppingCart className="h-4 w-4" /> Add to Cart
                  </button>
                </div>
                <button type="button" onClick={handleWishlist} className="w-full py-2 text-sm font-semibold text-muted hover:text-red-600 inline-flex items-center justify-center gap-1.5">
                  <Heart className={`h-4 w-4 ${listing.is_wishlisted ? 'fill-red-600 text-red-600' : ''}`} />
                  {listing.is_wishlisted ? 'Saved in Wishlist' : 'Save to Wishlist'}
                </button>
              </div>
            ) : isOwner ? (
              <div className="rounded-xl bg-green-50 border border-green-200 p-4 text-sm text-forest">
                This is your listing. <Link to={`/seller/listings/${listing.id}/edit`} className="font-bold underline">Manage listing →</Link>
              </div>
            ) : (
              <div className="rounded-xl bg-gray-100 p-4 text-sm text-muted font-medium">
                This listing is currently <strong>{listing.status}</strong> and unavailable for new purchase requests.
              </div>
            )}

            <CommissionPreviewCard
              price={listing.price}
              deliveryFee={listing.delivery_available ? listing.delivery_fee_estimate : 0}
            />
          </div>

          {/* Seller Card */}
          {listing.seller && (
            <div className="fc-card p-5 space-y-2.5">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-3">
                  <span className="h-11 w-11 rounded-full bg-forest text-white flex items-center justify-center font-bold">
                    {listing.seller.full_name.charAt(0).toUpperCase()}
                  </span>
                  <div>
                    <p className="text-sm font-bold text-ink">{listing.seller.farm_name || listing.seller.full_name}</p>
                    <p className="text-xs text-muted">{listing.seller.city}, {listing.seller.state}</p>
                  </div>
                </div>
                <VerifiedBadge verified={listing.seller.is_verified_seller} />
              </div>
              {listing.seller.farm_description && (
                <p className="text-xs text-muted leading-relaxed">{listing.seller.farm_description}</p>
              )}
              <p className="text-[11px] text-muted flex items-center gap-1">
                <ShieldCheck className="h-3.5 w-3.5 text-agri" />
                Private address and mobile number are protected until an order is confirmed.
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Purchase Request Modal */}
      <ModalDialog open={reqOpen} onClose={() => setReqOpen(false)} title="Submit Purchase Request">
        <form onSubmit={submitPurchaseRequest} className="space-y-4">
          <p className="text-sm text-muted">
            Requesting <strong>{listing.title}</strong> (Listed at {formatINR(listing.price)}).
          </p>

          {listing.allow_multi_quantity && (
            <div>
              <label htmlFor="pr-qty" className="fc-label">Quantity (Max {listing.available_quantity})</label>
              <input
                id="pr-qty"
                type="number"
                min={1}
                max={listing.available_quantity}
                value={qty}
                onChange={(e) => setQty(Math.max(1, Number(e.target.value)))}
                className="fc-input"
              />
            </div>
          )}

          <div>
            <label htmlFor="pr-price" className="fc-label">
              {listing.negotiation_enabled ? 'Proposed Unit Price (₹)' : 'Fixed Unit Price (₹)'}
            </label>
            <input
              id="pr-price"
              type="number"
              min={1}
              required
              disabled={!listing.negotiation_enabled}
              value={proposedPrice}
              onChange={(e) => setProposedPrice(e.target.value)}
              className="fc-input"
            />
          </div>

          <fieldset className="space-y-2">
            <legend className="fc-label">Fulfillment Preference</legend>
            <div className="flex flex-wrap gap-3">
              <label className="inline-flex items-center gap-2 text-sm font-medium cursor-pointer">
                <input
                  type="radio"
                  name="fulfillment"
                  checked={fulfillment === 'collection'}
                  onChange={() => setFulfillment('collection')}
                  className="accent-forest"
                />
                Self-Collection
              </label>
              {listing.delivery_available && (
                <label className="inline-flex items-center gap-2 text-sm font-medium cursor-pointer">
                  <input
                    type="radio"
                    name="fulfillment"
                    checked={fulfillment === 'delivery'}
                    onChange={() => setFulfillment('delivery')}
                    className="accent-forest"
                  />
                  Seller Delivery (+{formatINR(listing.delivery_fee_estimate)})
                </label>
              )}
            </div>
          </fieldset>

          {fulfillment === 'delivery' && (
            <div>
              <label htmlFor="pr-addr" className="fc-label">Delivery Address</label>
              <textarea
                id="pr-addr"
                required
                rows={2}
                value={deliveryAddr}
                onChange={(e) => setDeliveryAddr(e.target.value)}
                placeholder="Village / street, district, state, pincode"
                className="fc-input"
              />
            </div>
          )}

          <div>
            <label htmlFor="pr-msg" className="fc-label">Message to Seller (optional)</label>
            <textarea
              id="pr-msg"
              rows={2}
              value={reqMsg}
              onChange={(e) => setReqMsg(e.target.value)}
              placeholder="Preferred inspection date or questions..."
              className="fc-input"
            />
          </div>

          <CommissionPreviewCard
            price={(Number(proposedPrice) || Number(listing.price)) * (listing.allow_multi_quantity ? qty : 1)}
            deliveryFee={fulfillment === 'delivery' ? listing.delivery_fee_estimate : 0}
          />

          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setReqOpen(false)} className="fc-btn-secondary">Cancel</button>
            <button type="submit" disabled={submitting} className="fc-btn-primary">
              {submitting ? 'Submitting...' : 'Send Purchase Request'}
            </button>
          </div>
        </form>
      </ModalDialog>

      {/* Report Listing Modal */}
      <ModalDialog open={reportOpen} onClose={() => setReportOpen(false)} title="Report Listing">
        <form onSubmit={submitReport} className="space-y-4">
          <div>
            <label htmlFor="rep-cat" className="fc-label">Reason</label>
            <select id="rep-cat" value={reportCat} onChange={(e) => setReportCat(e.target.value)} className="fc-input">
              <option value="fraud">Fraud or misleading listing</option>
              <option value="animal_welfare">Animal welfare / cruelty concern</option>
              <option value="prohibited_species">Prohibited / protected species</option>
              <option value="misleading_health">Misleading health disclosure</option>
              <option value="duplicate">Duplicate listing</option>
              <option value="ownership">Ownership concern</option>
            </select>
          </div>
          <div>
            <label htmlFor="rep-desc" className="fc-label">Details</label>
            <textarea
              id="rep-desc"
              required
              minLength={10}
              rows={4}
              value={reportDesc}
              onChange={(e) => setReportDesc(e.target.value)}
              placeholder="Describe why you are reporting this listing (min 10 characters)..."
              className="fc-input"
            />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setReportOpen(false)} className="fc-btn-secondary">Cancel</button>
            <button type="submit" disabled={submitting} className="fc-btn-danger">
              {submitting ? 'Submitting...' : 'Submit Report'}
            </button>
          </div>
        </form>
      </ModalDialog>
    </div>
  )
}
