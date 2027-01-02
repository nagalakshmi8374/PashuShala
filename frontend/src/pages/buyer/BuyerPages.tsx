import React from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  ShoppingBag,
  Heart,
  ClipboardList,
  CheckCircle2,
  CreditCard,
  Trash2,
  ArrowRight,
} from 'lucide-react'
import { api, FALLBACK_ANIMAL_IMAGE, formatDate, formatINR, getApiError } from '../../services/api'
import { Listing, Order, Payment, PurchaseRequest } from '../../types'
import { useToast } from '../../context/ToastContext'
import {
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  StatCard,
  StatusBadge,
} from '../../components/common/CommonUI'
import { AnimalCard } from '../../components/marketplace/AnimalCard'

export const BuyerOverviewPage: React.FC = () => {
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['buyer-dashboard'],
    queryFn: async () => (await api.get('/buyer/dashboard')).data.data,
  })

  if (isLoading) return <LoadingSkeleton rows={5} />
  if (isError || !data) return <ErrorState onRetry={() => refetch()} />

  const m = data.metrics
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Total Orders" value={m.total_orders} icon={<ShoppingBag className="h-5 w-5" />} to="/buyer/orders" />
        <StatCard label="Pending Requests" value={m.pending_purchase_requests} accent="amber" icon={<ClipboardList className="h-5 w-5" />} to="/buyer/purchase-requests" />
        <StatCard label="Completed Orders" value={m.completed_orders} accent="green" icon={<CheckCircle2 className="h-5 w-5" />} to="/buyer/orders" />
        <StatCard label="Saved Wishlist" value={m.wishlist_count} accent="earth" icon={<Heart className="h-5 w-5" />} to="/buyer/wishlist" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 fc-card p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-ink">Recent Orders</h2>
            <Link to="/buyer/orders" className="text-xs font-semibold text-forest hover:underline">View all</Link>
          </div>
          {data.recent_orders?.length ? (
            <div className="divide-y divide-gray-100">
              {data.recent_orders.map((o: Order) => (
                <Link key={o.id} to={`/buyer/orders/${o.id}`} className="py-3 flex items-center justify-between gap-3 hover:bg-green-50/50 rounded-lg px-2 transition">
                  <div>
                    <p className="text-sm font-bold text-ink">{o.order_number}</p>
                    <p className="text-xs text-muted">{o.items[0]?.title} · {formatDate(o.created_at)}</p>
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-extrabold text-forest">{formatINR(o.total_amount)}</p>
                    <StatusBadge status={o.status} />
                  </div>
                </Link>
              ))}
            </div>
          ) : (
            <p className="text-sm text-muted py-4">No orders yet. Explore the marketplace to make your first purchase request!</p>
          )}
        </div>

        <div className="lg:col-span-5 fc-card p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-bold text-ink">Recent Notifications</h2>
            <Link to="/buyer/notifications" className="text-xs font-semibold text-forest hover:underline">View all</Link>
          </div>
          {data.recent_notifications?.length ? (
            <div className="space-y-2.5">
              {data.recent_notifications.slice(0, 4).map((n: { id: string; title: string; message: string; is_read: boolean }) => (
                <div key={n.id} className={`rounded-xl p-3 text-xs border ${!n.is_read ? 'bg-green-50/60 border-green-200' : 'bg-gray-50 border-gray-100'}`}>
                  <p className="font-bold text-ink">{n.title}</p>
                  <p className="text-muted mt-0.5 line-clamp-2">{n.message}</p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-muted py-4">You’re all caught up!</p>
          )}
        </div>
      </div>

      {data.recommended_listings?.length > 0 && (
        <section className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-ink">Recommended Animals</h2>
            <Link to="/buyer/explore" className="text-sm font-semibold text-forest hover:underline inline-flex items-center gap-1">
              Explore all <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {data.recommended_listings.map((l: Listing) => (
              <AnimalCard key={l.id} listing={l} onWishlistChange={() => refetch()} />
            ))}
          </div>
        </section>
      )}
    </div>
  )
}

export const BuyerWishlistPage: React.FC = () => {
  const { data: items = [], isLoading, refetch } = useQuery<Array<{ id: string; listing_id: string; listing: Listing }>>({
    queryKey: ['buyer-wishlist'],
    queryFn: async () => (await api.get('/wishlist')).data.data,
  })

  if (isLoading) return <LoadingSkeleton rows={4} cardGrid />
  if (!items.length) {
    return (
      <EmptyState
        title="Your wishlist is empty"
        description="Save dairy animals, goats, sheep, or poultry you like to compare later."
        action={<Link to="/marketplace" className="fc-btn-primary">Browse Marketplace</Link>}
      />
    )
  }

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
      {items.map((w) => (
        <AnimalCard key={w.id} listing={{ ...w.listing, is_wishlisted: true }} onWishlistChange={() => refetch()} />
      ))}
    </div>
  )
}

export const BuyerCartPage: React.FC = () => {
  const toast = useToast()
  const navigate = useNavigate()
  const { data, isLoading, refetch } = useQuery({
    queryKey: ['buyer-cart'],
    queryFn: async () => (await api.get('/cart')).data.data,
  })

  const remove = async (itemId: string) => {
    try {
      await api.delete(`/cart/items/${itemId}`)
      toast.info('Removed from cart.')
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  const updateQty = async (itemId: string, quantity: number) => {
    try {
      await api.patch(`/cart/items/${itemId}`, { quantity })
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  const checkoutItem = async (listingId: string, quantity: number) => {
    try {
      const res = await api.post('/orders', { listing_id: listingId, quantity, fulfillment_type: 'collection' })
      toast.success('Order created and inventory reserved!')
      refetch()
      navigate(`/buyer/orders/${res.data.data.id}`)
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  if (isLoading) return <LoadingSkeleton rows={3} />
  const items = data?.items || []

  if (!items.length) {
    return (
      <EmptyState
        title="Your cart is empty"
        description="Add eligible livestock or poultry listings from the marketplace to start checkout."
        action={<Link to="/marketplace" className="fc-btn-primary">Explore Animals</Link>}
      />
    )
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
      <div className="lg:col-span-8 space-y-3">
        {items.map((ci: { id: string; listing_id: string; quantity: number; subtotal: string; is_available: boolean; listing: Listing }) => (
          <div key={ci.id} className="fc-card p-4 flex flex-col sm:flex-row sm:items-center gap-4">
            <img
              src={ci.listing?.cover_image || FALLBACK_ANIMAL_IMAGE}
              alt={ci.listing?.title}
              onError={(e) => { (e.currentTarget as HTMLImageElement).src = FALLBACK_ANIMAL_IMAGE }}
              className="h-24 w-28 rounded-xl object-cover shrink-0 bg-gray-100"
            />
            <div className="flex-1 min-w-0 space-y-1">
              <Link to={`/listing/${ci.listing_id}`} className="font-bold text-ink hover:text-forest">{ci.listing?.title}</Link>
              <p className="text-xs text-muted">{ci.listing?.breed} · {ci.listing?.location_label}</p>
              {!ci.is_available && <p className="text-xs font-semibold text-red-600">Currently unavailable</p>}
              {ci.listing?.allow_multi_quantity && (
                <div className="flex items-center gap-2 pt-1">
                  <label className="text-xs text-muted">Qty:</label>
                  <input
                    type="number"
                    min={1}
                    max={ci.listing.available_quantity}
                    value={ci.quantity}
                    onChange={(e) => updateQty(ci.id, Math.max(1, Number(e.target.value)))}
                    className="w-20 rounded-lg border border-gray-300 px-2 py-1 text-xs"
                  />
                </div>
              )}
            </div>
            <div className="flex sm:flex-col items-center sm:items-end gap-2">
              <p className="text-lg font-extrabold text-forest">{formatINR(ci.subtotal)}</p>
              <div className="flex gap-2">
                <button
                  type="button"
                  disabled={!ci.is_available}
                  onClick={() => checkoutItem(ci.listing_id, ci.quantity)}
                  className="fc-btn-primary py-1.5 px-3 text-xs min-h-[34px]"
                >
                  Create Order
                </button>
                <button type="button" onClick={() => remove(ci.id)} aria-label="Remove item" className="p-2 rounded-lg text-red-600 hover:bg-red-50">
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="lg:col-span-4 fc-card p-6 space-y-4">
        <h2 className="font-bold text-ink">Cart Summary</h2>
        <div className="flex justify-between text-sm">
          <span className="text-muted">Items ({items.length})</span>
          <span className="font-bold text-forest">{formatINR(data?.estimated_total)}</span>
        </div>
        <p className="text-xs text-muted">
          Note: Live animals use listing-level reservation checks. Creating an order locks availability before checkout.
        </p>
        <Link to="/marketplace" className="fc-btn-secondary w-full">Continue Shopping</Link>
      </div>
    </div>
  )
}

export const BuyerPurchaseRequestsPage: React.FC = () => {
  const toast = useToast()
  const navigate = useNavigate()
  const { data, isLoading, refetch } = useQuery({
    queryKey: ['buyer-requests'],
    queryFn: async () => (await api.get('/buyer/purchase-requests')).data.data,
  })

  const items: PurchaseRequest[] = data || []

  const acceptCounter = async (prId: string) => {
    try {
      const res = await api.post(`/buyer/purchase-requests/${prId}/accept-counter`)
      toast.success('Counter-offer accepted! Order created.')
      refetch()
      navigate(`/buyer/orders/${res.data.data.order.id}`)
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  const cancelReq = async (prId: string) => {
    try {
      await api.patch(`/buyer/purchase-requests/${prId}/cancel`)
      toast.info('Purchase request cancelled.')
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  if (isLoading) return <LoadingSkeleton rows={4} />
  if (!items.length) {
    return (
      <EmptyState
        title="No purchase requests yet"
        description="Submit a purchase request or price offer from any listing detail page."
        action={<Link to="/marketplace" className="fc-btn-primary">Explore Animals</Link>}
      />
    )
  }

  return (
    <div className="space-y-4">
      {items.map((pr) => (
        <div key={pr.id} className="fc-card p-5 space-y-3">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="flex items-center gap-3">
              <img
                src={pr.listing_image || FALLBACK_ANIMAL_IMAGE}
                alt={pr.listing_title}
                onError={(e) => { (e.currentTarget as HTMLImageElement).src = FALLBACK_ANIMAL_IMAGE }}
                className="h-16 w-20 rounded-xl object-cover bg-gray-100"
              />
              <div>
                <Link to={`/listing/${pr.listing_id}`} className="font-bold text-ink hover:text-forest">{pr.listing_title}</Link>
                <p className="text-xs text-muted">Seller: {pr.seller_farm || pr.seller_name} · Qty: {pr.quantity}</p>
                <p className="text-xs text-muted">
                  Listed: {formatINR(pr.original_listing_price)} · Your Offer: <strong className="text-ink">{formatINR(pr.requested_unit_price)}</strong>
                </p>
              </div>
            </div>
            <StatusBadge status={pr.status} />
          </div>

          {pr.offers?.length > 0 && (
            <div className="rounded-xl bg-gray-50 p-3 space-y-1.5 text-xs">
              <p className="font-bold text-muted uppercase tracking-wide text-[10px]">Negotiation History</p>
              {pr.offers.map((o) => (
                <div key={o.id} className="flex justify-between gap-2">
                  <span>
                    <strong className="capitalize">{o.offered_by_role}</strong> ({o.offered_by_name}): <strong className="text-forest">{formatINR(o.unit_price)}</strong>
                    {o.message && <span className="text-muted"> — {o.message}</span>}
                  </span>
                  <StatusBadge status={o.status} />
                </div>
              ))}
            </div>
          )}

          <div className="flex flex-wrap gap-2 justify-end">
            {pr.status === 'counter_offered' && (
              <button type="button" onClick={() => acceptCounter(pr.id)} className="fc-btn-primary">
                Accept Counter-Offer & Create Order
              </button>
            )}
            {pr.order_id && (
              <Link to={`/buyer/orders/${pr.order_id}`} className="fc-btn-agri">Open Order →</Link>
            )}
            {['pending', 'counter_offered'].includes(pr.status) && (
              <button type="button" onClick={() => cancelReq(pr.id)} className="fc-btn-secondary">Cancel Request</button>
            )}
          </div>
        </div>
      ))}
    </div>
  )
}

export const BuyerOrdersPage: React.FC = () => {
  const { data, isLoading } = useQuery({
    queryKey: ['buyer-orders'],
    queryFn: async () => (await api.get('/buyer/orders')).data.data,
  })
  const orders: Order[] = data || []
  if (isLoading) return <LoadingSkeleton rows={4} />
  if (!orders.length) {
    return (
      <EmptyState
        title="No orders yet"
        description="Accepted purchase requests and direct orders appear here for payment and tracking."
        action={<Link to="/marketplace" className="fc-btn-primary">Explore Animals</Link>}
      />
    )
  }
  return (
    <div className="fc-card overflow-hidden">
      <div tabIndex={0} role="region" aria-label="Buyer orders table" className="fc-table-wrapper">
        <table className="fc-responsive-table text-sm">
          <thead>
            <tr className="text-left text-xs uppercase tracking-wider text-muted">
              <th className="px-4 py-3 font-semibold">Order</th>
              <th className="px-4 py-3 font-semibold">Item</th>
              <th className="px-4 py-3 font-semibold">Seller</th>
              <th className="px-4 py-3 font-semibold">Total</th>
              <th className="px-4 py-3 font-semibold">Payment</th>
              <th className="px-4 py-3 font-semibold">Status</th>
              <th className="px-4 py-3 font-semibold text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {orders.map((o) => (
              <tr key={o.id} className="hover:bg-green-50/40">
                <td data-label="Order" className="px-4 py-3 font-mono font-bold text-xs">{o.order_number}</td>
                <td data-label="Item" className="px-4 py-3 font-medium">{o.items[0]?.title}</td>
                <td data-label="Seller" className="px-4 py-3 text-muted">{o.seller_farm || o.seller_name}</td>
                <td data-label="Total" className="px-4 py-3 font-bold text-forest">{formatINR(o.total_amount)}</td>
                <td data-label="Payment" className="px-4 py-3"><StatusBadge status={o.payment_status} /></td>
                <td data-label="Status" className="px-4 py-3"><StatusBadge status={o.status} /></td>
                <td data-label="Action" className="px-4 py-3 text-right">
                  <Link to={`/buyer/orders/${o.id}`} className="text-xs font-bold text-forest hover:underline">Manage →</Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export const BuyerPaymentsPage: React.FC = () => {
  const { data, isLoading } = useQuery({
    queryKey: ['buyer-payments'],
    queryFn: async () => (await api.get('/buyer/payments')).data.data,
  })
  const payments: Payment[] = data || []
  if (isLoading) return <LoadingSkeleton rows={4} />
  if (!payments.length) {
    return <EmptyState title="No payments yet" description="Verified checkout receipts will be listed here." icon={<CreditCard className="h-6 w-6" />} />
  }
  return (
    <div className="fc-card overflow-hidden">
      <div tabIndex={0} role="region" aria-label="Buyer payment history" className="fc-table-wrapper">
        <table className="fc-responsive-table text-sm">
          <thead>
            <tr className="text-left text-xs uppercase tracking-wider text-muted">
              <th className="px-4 py-3 font-semibold">Order</th>
              <th className="px-4 py-3 font-semibold">Reference</th>
              <th className="px-4 py-3 font-semibold">Amount</th>
              <th className="px-4 py-3 font-semibold">Mode</th>
              <th className="px-4 py-3 font-semibold">Status</th>
              <th className="px-4 py-3 font-semibold">Date</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {payments.map((p) => (
              <tr key={p.id}>
                <td data-label="Order" className="px-4 py-3 font-mono text-xs font-bold">{p.order_number}</td>
                <td data-label="Reference" className="px-4 py-3 font-mono text-xs text-muted">{p.provider_payment_id || p.provider_order_id}</td>
                <td data-label="Amount" className="px-4 py-3 font-bold text-forest">{formatINR(p.amount)}</td>
                <td data-label="Mode" className="px-4 py-3 text-xs">{p.is_mock ? 'MOCK TEST' : 'LIVE'}</td>
                <td data-label="Status" className="px-4 py-3"><StatusBadge status={p.status} /></td>
                <td data-label="Date" className="px-4 py-3 text-xs text-muted">{formatDate(p.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
