import React, { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  CreditCard,
  ShieldCheck,
  Truck,
  XCircle,
  Star,
} from 'lucide-react'
import { api, FALLBACK_ANIMAL_IMAGE, formatDateTime, formatINR, getApiError } from '../../services/api'
import { Order } from '../../types'
import { useAuth } from '../../context/AuthContext'
import { useToast } from '../../context/ToastContext'
import { CommissionPreviewCard, ErrorState, PageLoader, StatusBadge } from '../../components/common/CommonUI'
import { ModalDialog } from '../../components/common/ModalDialog'

export const OrderDetailPage: React.FC<{ role: 'buyer' | 'seller' | 'admin' }> = ({ role }) => {
  const { id } = useParams<{ id: string }>()
  const { user } = useAuth()
  const toast = useToast()

  const [payModalOpen, setPayModalOpen] = useState(false)
  const [activePaymentId, setActivePaymentId] = useState<string | null>(null)
  const [checkoutData, setCheckoutData] = useState<Record<string, unknown> | null>(null)
  const [busy, setBusy] = useState(false)

  const [cancelModalOpen, setCancelModalOpen] = useState(false)
  const [cancelPreview, setCancelPreview] = useState<{ fee_applies: boolean; applicable_fee: string; estimated_refund: string; policy_note: string } | null>(null)
  const [cancelReason, setCancelReason] = useState('buyer_changed_mind')
  const [cancelNote, setCancelNote] = useState('')
  const [acceptFee, setAcceptFee] = useState(false)

  const [reviewModalOpen, setReviewModalOpen] = useState(false)
  const [revRating, setRevRating] = useState(5)
  const [revComment, setRevComment] = useState('')

  const { data: order, isLoading, isError, refetch } = useQuery<Order>({
    queryKey: ['order-detail', id],
    queryFn: async () => (await api.get(`/orders/${id}`)).data.data,
    enabled: Boolean(id),
  })

  if (isLoading) return <PageLoader />
  if (isError || !order) return <ErrorState message="Order not found or you do not have access." />

  const isBuyer = user?.id === order.buyer_id
  const isSeller = user?.id === order.seller_id
  const backUrl = role === 'admin' ? '/admin/orders' : role === 'seller' ? '/seller/orders' : '/buyer/orders'

  const startMockCheckout = async () => {
    setBusy(true)
    try {
      const res = await api.post('/payments/create-order', { order_id: order.id, payment_type: 'full' })
      setActivePaymentId(res.data.data.payment.id)
      setCheckoutData(res.data.data.checkout)
      setPayModalOpen(true)
    } catch (err) {
      toast.error(getApiError(err))
    } finally {
      setBusy(false)
    }
  }

  const completeMockOutcome = async (outcome: 'success' | 'failure' | 'cancelled' | 'timeout') => {
    if (!activePaymentId) return
    setBusy(true)
    try {
      const res = await api.post('/payments/verify', {
        payment_id: activePaymentId,
        outcome,
        method: 'mock_upi',
      })
      if (outcome === 'success') {
        toast.success('Mock payment verified! 10% commission and 90% seller share recorded.')
      } else {
        toast.error(res.data.message || `Simulated payment ${outcome}.`)
      }
      setPayModalOpen(false)
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    } finally {
      setBusy(false)
    }
  }

  const openCancelModal = async () => {
    try {
      const res = await api.get(`/orders/${order.id}/cancellation-preview`)
      setCancelPreview(res.data.data)
      setCancelModalOpen(true)
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  const submitCancel = async (e: React.FormEvent) => {
    e.preventDefault()
    setBusy(true)
    try {
      await api.post(`/orders/${order.id}/cancel`, {
        reason: cancelReason,
        note: cancelNote,
        accept_cancellation_fee: acceptFee,
      })
      toast.success('Order cancellation processed.')
      setCancelModalOpen(false)
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    } finally {
      setBusy(false)
    }
  }

  const sellerFulfill = async (status: string, deliveryStatus?: string) => {
    setBusy(true)
    try {
      await api.post(`/seller/orders/${order.id}/fulfill`, {
        status,
        delivery_status: deliveryStatus,
        welfare_acknowledged: true,
        note: `Updated by seller to ${status}`,
      })
      toast.success('Fulfillment status updated!')
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    } finally {
      setBusy(false)
    }
  }

  const buyerConfirmReceipt = async () => {
    setBusy(true)
    try {
      await api.post(`/orders/${order.id}/confirm-receipt`)
      toast.success('Order completed! You can now leave a review.')
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    } finally {
      setBusy(false)
    }
  }

  const submitReview = async (e: React.FormEvent) => {
    e.preventDefault()
    setBusy(true)
    try {
      await api.post('/reviews', {
        order_id: order.id,
        rating: revRating,
        comment: revComment,
        communication_rating: revRating,
        accuracy_rating: revRating,
      })
      toast.success('Review submitted! Thank you.')
      setReviewModalOpen(false)
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link to={backUrl} className="inline-flex items-center gap-1.5 text-sm font-semibold text-forest hover:underline">
          <ArrowLeft className="h-4 w-4" /> Back to Orders
        </Link>
        <div className="flex flex-wrap gap-2">
          <StatusBadge status={order.status} />
          <StatusBadge status={order.payment_status} />
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-8 space-y-5">
          {/* Header & Items */}
          <div className="fc-card p-6 space-y-4">
            <div className="flex flex-wrap justify-between gap-2 border-b border-gray-100 pb-3">
              <div>
                <h2 className="text-xl font-extrabold text-ink">{order.order_number}</h2>
                <p className="text-xs text-muted">Created {formatDateTime(order.created_at)} · {order.fulfillment_type === 'delivery' ? 'Seller Delivery' : 'Buyer Self-Collection'}</p>
              </div>
              <div className="text-right text-xs text-muted">
                <p>Buyer: <strong className="text-ink">{order.buyer_name}</strong></p>
                <p>Seller: <strong className="text-ink">{order.seller_farm || order.seller_name}</strong></p>
              </div>
            </div>

            {order.items.map((item) => (
              <div key={item.id} className="flex items-center gap-4">
                <img
                  src={item.image || FALLBACK_ANIMAL_IMAGE}
                  alt={item.title}
                  onError={(e) => { (e.currentTarget as HTMLImageElement).src = FALLBACK_ANIMAL_IMAGE }}
                  className="h-20 w-24 rounded-xl object-cover bg-gray-100"
                />
                <div className="flex-1 min-w-0">
                  <Link to={`/listing/${item.listing_id}`} className="font-bold text-ink hover:text-forest">{item.title}</Link>
                  <p className="text-xs text-muted">{item.breed} · Qty: {item.quantity}</p>
                </div>
                <p className="font-extrabold text-forest">{formatINR(item.subtotal)}</p>
              </div>
            ))}
          </div>

          {/* Action Bar */}
          <div className="fc-card p-5 flex flex-wrap gap-3 items-center justify-between">
            <div className="flex flex-wrap gap-2.5">
              {isBuyer && order.payment_status !== 'successful' && !['cancelled', 'refunded'].includes(order.status) && (
                <button type="button" onClick={startMockCheckout} disabled={busy} className="fc-btn-primary">
                  <CreditCard className="h-4 w-4" /> Pay {formatINR(order.total_amount)} (Mock Checkout)
                </button>
              )}

              {isSeller && order.status === 'paid' && (
                <button type="button" onClick={() => sellerFulfill('ready_for_fulfillment', 'ready')} disabled={busy} className="fc-btn-agri">
                  <Truck className="h-4 w-4" /> Mark Ready for Handover
                </button>
              )}

              {isSeller && ['paid', 'confirmed', 'ready_for_fulfillment'].includes(order.status) && (
                <button type="button" onClick={() => sellerFulfill('confirm_handover', 'delivered')} disabled={busy} className="fc-btn-primary">
                  <CheckCircle2 className="h-4 w-4" /> Confirm Handover
                </button>
              )}

              {isBuyer && ['fulfilled', 'ready_for_fulfillment'].includes(order.status) && order.payment_status === 'successful' && (
                <button type="button" onClick={buyerConfirmReceipt} disabled={busy} className="fc-btn-primary">
                  <CheckCircle2 className="h-4 w-4" /> Confirm Receipt & Complete
                </button>
              )}

              {order.status === 'completed' && (isBuyer || isSeller) && (
                <button type="button" onClick={() => setReviewModalOpen(true)} className="fc-btn-secondary">
                  <Star className="h-4 w-4 text-harvest fill-harvest" /> Leave Review
                </button>
              )}
            </div>

            {!['cancelled', 'refunded', 'completed', 'refund_pending'].includes(order.status) && (
              <button type="button" onClick={openCancelModal} className="fc-btn-danger">
                <XCircle className="h-4 w-4" /> Cancel Order
              </button>
            )}
          </div>

          {/* Fulfillment & Status History */}
          {order.delivery && (
            <div className="fc-card p-5 space-y-2 text-sm">
              <div className="flex items-center justify-between">
                <h3 className="font-bold text-ink">Delivery Details</h3>
                <StatusBadge status={order.delivery.status} />
              </div>
              <p className="text-muted">{order.delivery.delivery_address || 'Address provided at handover'}</p>
              <p className="text-[11px] text-amber-800">{order.delivery.tracking_note}</p>
            </div>
          )}

          {order.collection && (
            <div className="fc-card p-5 space-y-2 text-sm">
              <div className="flex items-center justify-between">
                <h3 className="font-bold text-ink">Self-Collection Details</h3>
                <StatusBadge status={order.collection.status} />
              </div>
              <p className="text-muted"><strong>Location:</strong> {order.collection.collection_location}</p>
              {order.collection.seller_handover_at && <p className="text-xs text-muted">Seller handover: {formatDateTime(order.collection.seller_handover_at)}</p>}
              {order.collection.buyer_confirmed_at && <p className="text-xs text-muted">Buyer confirmed: {formatDateTime(order.collection.buyer_confirmed_at)}</p>}
            </div>
          )}

          {order.status_history && order.status_history.length > 0 && (
            <div className="fc-card p-6 space-y-3">
              <h3 className="font-bold text-ink">Order Timeline</h3>
              <ol className="space-y-3 border-l-2 border-green-200 pl-4">
                {order.status_history.map((h) => (
                  <li key={h.id} className="relative">
                    <span className="absolute -left-[21px] top-1.5 h-2.5 w-2.5 rounded-full bg-agri" />
                    <div className="flex items-center justify-between gap-2">
                      <StatusBadge status={h.to_status} />
                      <span className="text-[11px] text-muted">{formatDateTime(h.created_at)}</span>
                    </div>
                    {h.reason && <p className="text-xs text-muted mt-1">{h.reason}</p>}
                  </li>
                ))}
              </ol>
            </div>
          )}
        </div>

        {/* Financial Breakdown */}
        <div className="lg:col-span-4 space-y-4">
          <div className="fc-card p-5 space-y-3">
            <h3 className="font-bold text-ink">Payment & Commission Summary</h3>
            <CommissionPreviewCard price={order.eligible_amount} deliveryFee={order.delivery_fee} />
            <div className="text-xs space-y-1.5 pt-2 border-t border-gray-100">
              <div className="flex justify-between"><span className="text-muted">Buyer Total Payable</span><strong className="text-ink">{formatINR(order.total_amount)}</strong></div>
              <div className="flex justify-between"><span className="text-muted">Amount Paid</span><strong className="text-forest">{formatINR(order.paid_amount)}</strong></div>
              <div className="flex justify-between"><span className="text-muted">Settlement Status</span><StatusBadge status={order.settlement_status} /></div>
              {Number(order.cancellation_fee) > 0 && (
                <div className="flex justify-between text-red-700"><span>Cancellation Fee</span><strong>{formatINR(order.cancellation_fee)}</strong></div>
              )}
            </div>
          </div>

          {order.payments && order.payments.length > 0 && (
            <div className="fc-card p-5 space-y-3">
              <h3 className="font-bold text-ink text-sm">Payment Records</h3>
              {order.payments.map((p) => (
                <div key={p.id} className="rounded-xl bg-gray-50 p-3 text-xs space-y-1">
                  <div className="flex justify-between items-center">
                    <span className="font-bold">{formatINR(p.amount)}</span>
                    <StatusBadge status={p.status} />
                  </div>
                  <p className="text-muted font-mono truncate">{p.provider_payment_id || p.provider_order_id}</p>
                  {p.is_mock && <span className="inline-block text-[10px] font-semibold text-amber-800 bg-amber-100 px-1.5 py-0.5 rounded">TEST MODE</span>}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Mock Checkout Modal */}
      <ModalDialog open={payModalOpen} onClose={() => setPayModalOpen(false)} title="Development Mock Checkout">
        <div className="space-y-4">
          <div className="rounded-xl bg-amber-50 border border-amber-200 p-3.5 text-xs text-amber-900 flex gap-2">
            <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
            <div>
              <strong>DEVELOPMENT / TEST PAYMENT MODE</strong>
              <p className="mt-0.5">No real money is charged. Simulate a gateway outcome to test commission splitting (10% / 90%), failure recovery, or cancellation.</p>
            </div>
          </div>
          <div className="rounded-xl bg-gray-50 p-4 text-sm space-y-1">
            <div className="flex justify-between"><span className="text-muted">Order Ref</span><span className="font-mono font-bold">{order.order_number}</span></div>
            <div className="flex justify-between"><span className="text-muted">Session</span><span className="font-mono text-xs">{String(checkoutData?.payment_session_id || '')}</span></div>
            <div className="flex justify-between border-t border-gray-200 pt-2 mt-2"><span className="font-bold">Total Amount</span><span className="font-extrabold text-forest">{formatINR(order.total_amount)}</span></div>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <button type="button" disabled={busy} onClick={() => completeMockOutcome('success')} className="fc-btn-primary w-full">
              <ShieldCheck className="h-4 w-4" /> Simulate Success
            </button>
            <button type="button" disabled={busy} onClick={() => completeMockOutcome('failure')} className="fc-btn-danger w-full">
              Simulate Failure
            </button>
            <button type="button" disabled={busy} onClick={() => completeMockOutcome('cancelled')} className="fc-btn-secondary w-full">
              Simulate Cancel
            </button>
            <button type="button" disabled={busy} onClick={() => completeMockOutcome('timeout')} className="fc-btn-secondary w-full">
              Simulate Timeout
            </button>
          </div>
        </div>
      </ModalDialog>

      {/* Cancellation Modal */}
      <ModalDialog open={cancelModalOpen} onClose={() => setCancelModalOpen(false)} title="Cancel Order">
        <form onSubmit={submitCancel} className="space-y-4">
          {cancelPreview && (
            <div className="rounded-xl bg-amber-50 border border-amber-200 p-3.5 text-xs text-amber-900 space-y-1">
              <p>{cancelPreview.policy_note}</p>
              <p className="font-bold">Applicable Fee: {formatINR(cancelPreview.applicable_fee)} · Estimated Refund: {formatINR(cancelPreview.estimated_refund)}</p>
            </div>
          )}
          <div>
            <label htmlFor="cx-reason" className="fc-label">Reason</label>
            <select id="cx-reason" value={cancelReason} onChange={(e) => setCancelReason(e.target.value)} className="fc-input">
              <option value="buyer_changed_mind">Buyer changed mind</option>
              <option value="seller_unavailable">Seller unavailable</option>
              <option value="animal_unavailable">Animal unavailable</option>
              <option value="incorrect_listing">Incorrect listing information</option>
              <option value="delivery_issue">Delivery issue</option>
              <option value="health_concern">Health concern</option>
              <option value="mutual_agreement">Mutual agreement</option>
            </select>
          </div>
          <div>
            <label htmlFor="cx-note" className="fc-label">Notes</label>
            <textarea id="cx-note" rows={2} value={cancelNote} onChange={(e) => setCancelNote(e.target.value)} className="fc-input" />
          </div>
          {cancelPreview?.fee_applies && (
            <label className="flex items-start gap-2 text-xs text-ink cursor-pointer">
              <input type="checkbox" required checked={acceptFee} onChange={(e) => setAcceptFee(e.target.checked)} className="mt-0.5 accent-forest" />
              <span>I acknowledge the configurable {formatINR(cancelPreview.applicable_fee)} cancellation fee policy.</span>
            </label>
          )}
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setCancelModalOpen(false)} className="fc-btn-secondary">Keep Order</button>
            <button type="submit" disabled={busy} className="fc-btn-danger">Confirm Cancellation</button>
          </div>
        </form>
      </ModalDialog>

      {/* Review Modal */}
      <ModalDialog open={reviewModalOpen} onClose={() => setReviewModalOpen(false)} title="Leave Transaction Review">
        <form onSubmit={submitReview} className="space-y-4">
          <div>
            <label className="fc-label">Overall Rating</label>
            <div className="flex gap-2">
              {[1, 2, 3, 4, 5].map((n) => (
                <button
                  key={n}
                  type="button"
                  onClick={() => setRevRating(n)}
                  className={`p-2 rounded-xl border ${revRating >= n ? 'border-harvest bg-amber-50' : 'border-gray-200'}`}
                  aria-label={`${n} stars`}
                >
                  <Star className={`h-5 w-5 ${revRating >= n ? 'fill-harvest text-harvest' : 'text-gray-300'}`} />
                </button>
              ))}
            </div>
          </div>
          <div>
            <label htmlFor="rev-comment" className="fc-label">Comment</label>
            <textarea id="rev-comment" required minLength={5} rows={3} value={revComment} onChange={(e) => setRevComment(e.target.value)} placeholder="Share your honest experience..." className="fc-input" />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setReviewModalOpen(false)} className="fc-btn-secondary">Cancel</button>
            <button type="submit" disabled={busy} className="fc-btn-primary">Submit Review</button>
          </div>
        </form>
      </ModalDialog>
    </div>
  )
}
