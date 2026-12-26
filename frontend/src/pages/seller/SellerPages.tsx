import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  PlusCircle,
  Package,
  ClipboardList,
  Wallet,
  TrendingUp,
  Pause,
  Play,
  Megaphone,
  Upload,
  CheckCircle2,
  Trash2,
} from 'lucide-react'
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts'
import { api, FALLBACK_ANIMAL_IMAGE, formatDate, formatINR, getApiError } from '../../services/api'
import { Advertisement, AdvertisementPackage, Category, Listing, Order, PurchaseRequest, Settlement } from '../../types'
import { useToast } from '../../context/ToastContext'
import {
  CommissionPreviewCard,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  StatCard,
  StatusBadge,
} from '../../components/common/CommonUI'
import { ModalDialog } from '../../components/common/ModalDialog'

export const SellerOverviewPage: React.FC = () => {
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['seller-dashboard'],
    queryFn: async () => (await api.get('/seller/dashboard')).data.data,
  })
  if (isLoading) return <LoadingSkeleton rows={5} />
  if (isError || !data) return <ErrorState onRetry={() => refetch()} />
  const m = data.metrics

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm text-muted">Live database-backed farm performance & commission overview.</p>
        <Link to="/seller/listings/new" className="fc-btn-primary">
          <PlusCircle className="h-4 w-4" /> Add New Listing
        </Link>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Active Listings" value={m.active_listings} subtitle={`${m.pending_approval} pending approval`} icon={<Package className="h-5 w-5" />} />
        <StatCard label="Open Requests" value={m.new_purchase_requests} subtitle={`${m.active_orders} active orders`} accent="amber" icon={<ClipboardList className="h-5 w-5" />} />
        <StatCard label="Gross Sales" value={formatINR(m.gross_sales)} subtitle={`10% fee: ${formatINR(m.platform_commission)}`} accent="blue" icon={<TrendingUp className="h-5 w-5" />} />
        <StatCard label="Seller Earnings (90%)" value={formatINR(m.seller_earnings)} subtitle={`Pending payout: ${formatINR(m.pending_settlements)}`} accent="green" icon={<Wallet className="h-5 w-5" />} />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <StatCard label="Available Animals" value={m.available_animals} />
        <StatCard label="Reserved" value={m.reserved_animals} accent="amber" />
        <StatCard label="Sold" value={m.sold_animals} accent="earth" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="fc-card p-5 space-y-3">
          <div className="flex justify-between items-center">
            <h2 className="font-bold text-ink">Recent Purchase Requests</h2>
            <Link to="/seller/purchase-requests" className="text-xs font-semibold text-forest hover:underline">Manage all</Link>
          </div>
          {data.recent_requests?.length ? (
            <div className="divide-y divide-gray-100">
              {data.recent_requests.map((r: PurchaseRequest) => (
                <div key={r.id} className="py-3 flex items-center justify-between gap-2 text-sm">
                  <div>
                    <p className="font-bold text-ink">{r.listing_title}</p>
                    <p className="text-xs text-muted">{r.buyer_name} · Offer {formatINR(r.requested_unit_price)}</p>
                  </div>
                  <StatusBadge status={r.status} />
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-muted">No purchase requests yet.</p>
          )}
        </div>

        <div className="fc-card p-5 space-y-3">
          <div className="flex justify-between items-center">
            <h2 className="font-bold text-ink">Recent Orders</h2>
            <Link to="/seller/orders" className="text-xs font-semibold text-forest hover:underline">View all</Link>
          </div>
          {data.recent_orders?.length ? (
            <div className="divide-y divide-gray-100">
              {data.recent_orders.map((o: Order) => (
                <Link key={o.id} to={`/seller/orders/${o.id}`} className="py-3 flex items-center justify-between gap-2 text-sm hover:bg-green-50/40 rounded-lg px-2">
                  <div>
                    <p className="font-bold text-ink">{o.order_number}</p>
                    <p className="text-xs text-muted">{o.buyer_name} · Share {formatINR(o.seller_allocation)}</p>
                  </div>
                  <StatusBadge status={o.status} />
                </Link>
              ))}
            </div>
          ) : (
            <p className="text-sm text-muted">No orders yet.</p>
          )}
        </div>
      </div>
    </div>
  )
}

export const AddListingPage: React.FC = () => {
  const toast = useToast()
  const navigate = useNavigate()
  const [step, setStep] = useState(1)
  const [submitting, setSubmitting] = useState(false)
  const [uploading, setUploading] = useState(false)

  const { data: categories = [] } = useQuery<Category[]>({
    queryKey: ['public-categories'],
    queryFn: async () => (await api.get('/categories')).data.data,
  })

  const [form, setForm] = useState({
    category_id: '',
    title: '',
    breed: '',
    gender: 'female',
    age_months: '',
    age_label: '',
    color: '',
    quantity: '1',
    identification_number: '',
    description: '',
    milk_production_lpd: '',
    weight_kg: '',
    health_summary: '',
    vaccination_info: '',
    price: '',
    unit_type: 'animal',
    negotiation_enabled: true,
    collection_available: true,
    delivery_available: false,
    delivery_fee_estimate: '0',
    state: 'Telangana',
    district: '',
    city: '',
    postal_code: '',
    private_collection_address: '',
    seller_declaration_accepted: false,
    commission_terms_accepted: false,
  })
  const [media, setMedia] = useState<Array<{ url: string; alt_text: string; is_cover: boolean }>>([])

  const selectedCat = categories.find((c) => c.id === form.category_id)

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploading(true)
    const fd = new FormData()
    fd.append('file', file)
    try {
      const res = await api.post('/seller/media/upload', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      setMedia((prev) => [...prev, { url: res.data.data.url, alt_text: form.title || 'Animal photo', is_cover: prev.length === 0 }])
      toast.success('Photo uploaded!')
    } catch (err) {
      toast.error(getApiError(err))
    } finally {
      setUploading(false)
    }
  }

  const handleSubmit = async (submitNow: boolean) => {
    setSubmitting(true)
    try {
      await api.post('/seller/listings', {
        ...form,
        price: Number(form.price),
        quantity: Number(form.quantity || 1),
        delivery_fee_estimate: Number(form.delivery_fee_estimate || 0),
        media,
        submit_now: submitNow,
      })
      toast.success(submitNow ? 'Listing submitted for admin approval!' : 'Draft saved!')
      navigate('/seller/listings')
    } catch (err) {
      toast.error(getApiError(err))
    } finally {
      setSubmitting(false)
    }
  }

  const steps = ['Basic Info', 'Health & Media', 'Price & Location', 'Review & Submit']

  return (
    <div className="max-w-3xl space-y-6">
      <nav aria-label="Listing creation progress">
        <ol className="grid grid-cols-2 sm:grid-cols-4 gap-2">
          {steps.map((s, idx) => {
            const num = idx + 1
            const active = step === num
            const done = step > num
            return (
              <li
                key={s}
                aria-current={active ? 'step' : undefined}
                className={`rounded-xl border px-3 py-2.5 text-xs font-bold flex items-center gap-2 ${
                  active ? 'bg-forest text-white border-forest' : done ? 'bg-agri-soft text-forest border-agri/30' : 'bg-white text-muted border-gray-200'
                }`}
              >
                <span className="h-5 w-5 rounded-full border border-current flex items-center justify-center text-[10px] shrink-0">
                  {done ? '✓' : num}
                </span>
                <span className="truncate">{s}</span>
              </li>
            )
          })}
        </ol>
      </nav>

      <div className="fc-card p-6 space-y-5">
        {step === 1 && (
          <div className="space-y-4">
            <h2 className="text-lg font-bold text-ink">Step 1: Basic Animal / Bird Information</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label htmlFor="nl-cat" className="fc-label">Category *</label>
                <select id="nl-cat" required value={form.category_id} onChange={(e) => setForm({ ...form, category_id: e.target.value })} className="fc-input">
                  <option value="">Select category...</option>
                  {categories.map((c) => <option key={c.id} value={c.id}>{c.name} ({c.group_name})</option>)}
                </select>
              </div>
              <div><label htmlFor="nl-breed" className="fc-label">Breed *</label><input id="nl-breed" required value={form.breed} onChange={(e) => setForm({ ...form, breed: e.target.value })} placeholder="e.g. Gir, Murrah, Osmanabadi" className="fc-input" /></div>
            </div>
            <div><label htmlFor="nl-title" className="fc-label">Listing Title *</label><input id="nl-title" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="e.g. Healthy Gir Dairy Cow — 2nd Lactation" className="fc-input" /></div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label htmlFor="nl-gender" className="fc-label">Gender</label>
                <select id="nl-gender" value={form.gender} onChange={(e) => setForm({ ...form, gender: e.target.value })} className="fc-input">
                  <option value="female">Female</option>
                  <option value="male">Male</option>
                  <option value="mixed">Mixed (Flock)</option>
                </select>
              </div>
              <div><label htmlFor="nl-age" className="fc-label">Age Label</label><input id="nl-age" value={form.age_label} onChange={(e) => setForm({ ...form, age_label: e.target.value })} placeholder="e.g. 3.5 years" className="fc-input" /></div>
              <div><label htmlFor="nl-qty" className="fc-label">Quantity</label><input id="nl-qty" type="number" min={1} disabled={!selectedCat?.allow_multi_quantity} value={form.quantity} onChange={(e) => setForm({ ...form, quantity: e.target.value })} className="fc-input" /></div>
            </div>
            <div><label htmlFor="nl-desc" className="fc-label">Description *</label><textarea id="nl-desc" rows={3} required value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} placeholder="Share temperament, feeding habits, farm environment..." className="fc-input" /></div>
          </div>
        )}

        {step === 2 && (
          <div className="space-y-4">
            <h2 className="text-lg font-bold text-ink">Step 2: Health Disclosures & Photos</h2>
            <p className="text-xs text-amber-800 bg-amber-50 border border-amber-200 rounded-xl p-3">
              All health and vaccination details are clearly labeled to buyers as seller-provided disclosures (not veterinary certification).
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div><label htmlFor="nl-milk" className="fc-label">Milk Production (L/day, optional)</label><input id="nl-milk" type="number" step="0.1" value={form.milk_production_lpd} onChange={(e) => setForm({ ...form, milk_production_lpd: e.target.value })} className="fc-input" /></div>
              <div><label htmlFor="nl-wt" className="fc-label">Approx. Weight (kg, optional)</label><input id="nl-wt" type="number" step="0.1" value={form.weight_kg} onChange={(e) => setForm({ ...form, weight_kg: e.target.value })} className="fc-input" /></div>
            </div>
            <div><label htmlFor="nl-health" className="fc-label">Health Summary</label><textarea id="nl-health" rows={2} value={form.health_summary} onChange={(e) => setForm({ ...form, health_summary: e.target.value })} className="fc-input" /></div>
            <div><label htmlFor="nl-vax" className="fc-label">Vaccination Notes</label><input id="nl-vax" value={form.vaccination_info} onChange={(e) => setForm({ ...form, vaccination_info: e.target.value })} className="fc-input" /></div>

            <div className="pt-2 space-y-2">
              <span className="fc-label">Upload Animal Photos</span>
              <label className="inline-flex items-center gap-2 fc-btn-secondary cursor-pointer">
                <Upload className="h-4 w-4" /> {uploading ? 'Uploading...' : 'Choose Image (PNG/JPG/WEBP)'}
                <input type="file" accept="image/png,image/jpeg,image/webp" onChange={handleFileUpload} className="sr-only" />
              </label>
              {media.length > 0 && (
                <div className="flex flex-wrap gap-3 pt-2">
                  {media.map((m, idx) => (
                    <div key={idx} className="relative h-24 w-28 rounded-xl overflow-hidden border border-gray-200">
                      <img src={m.url} alt="" className="h-full w-full object-cover" />
                      <button
                        type="button"
                        onClick={() => setMedia((prev) => prev.filter((_, i) => i !== idx))}
                        className="absolute top-1 right-1 bg-black/60 text-white rounded-full p-1"
                        aria-label="Remove photo"
                      >
                        <Trash2 className="h-3 w-3" />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {step === 3 && (
          <div className="space-y-4">
            <h2 className="text-lg font-bold text-ink">Step 3: Pricing, Fulfillment & Location</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div><label htmlFor="nl-price" className="fc-label">Asking Price (₹) *</label><input id="nl-price" type="number" min={1} required value={form.price} onChange={(e) => setForm({ ...form, price: e.target.value })} className="fc-input" /></div>
              <div>
                <label htmlFor="nl-unit" className="fc-label">Unit Type</label>
                <select id="nl-unit" value={form.unit_type} onChange={(e) => setForm({ ...form, unit_type: e.target.value })} className="fc-input">
                  <option value="animal">Per animal</option>
                  <option value="bird">Per bird</option>
                  <option value="pair">Per pair</option>
                  <option value="lot">Per lot</option>
                </select>
              </div>
            </div>
            <div className="flex flex-wrap gap-4">
              <label className="inline-flex items-center gap-2 text-sm"><input type="checkbox" checked={form.negotiation_enabled} onChange={(e) => setForm({ ...form, negotiation_enabled: e.target.checked })} className="accent-forest" /> Allow price negotiation</label>
              <label className="inline-flex items-center gap-2 text-sm"><input type="checkbox" checked={form.collection_available} onChange={(e) => setForm({ ...form, collection_available: e.target.checked })} className="accent-forest" /> Self-collection</label>
              <label className="inline-flex items-center gap-2 text-sm"><input type="checkbox" checked={form.delivery_available} onChange={(e) => setForm({ ...form, delivery_available: e.target.checked })} className="accent-forest" /> Seller delivery</label>
            </div>
            {form.delivery_available && (
              <div><label htmlFor="nl-dfee" className="fc-label">Estimated Delivery Fee (₹, separate from commission)</label><input id="nl-dfee" type="number" min={0} value={form.delivery_fee_estimate} onChange={(e) => setForm({ ...form, delivery_fee_estimate: e.target.value })} className="fc-input" /></div>
            )}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div><label htmlFor="nl-state" className="fc-label">State *</label><input id="nl-state" required value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value })} className="fc-input" /></div>
              <div><label htmlFor="nl-dist" className="fc-label">District *</label><input id="nl-dist" required value={form.district} onChange={(e) => setForm({ ...form, district: e.target.value })} className="fc-input" /></div>
              <div><label htmlFor="nl-city" className="fc-label">City / Village *</label><input id="nl-city" required value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} className="fc-input" /></div>
            </div>
            <div><label htmlFor="nl-paddr" className="fc-label">Exact Collection Address (Kept Private)</label><input id="nl-paddr" value={form.private_collection_address} onChange={(e) => setForm({ ...form, private_collection_address: e.target.value })} className="fc-input" /></div>
          </div>
        )}

        {step === 4 && (
          <div className="space-y-4">
            <h2 className="text-lg font-bold text-ink">Step 4: Commission Preview & Declaration</h2>
            <div className="rounded-xl bg-gray-50 p-4 text-sm space-y-1">
              <p><strong>{form.title || 'Untitled Listing'}</strong> · {form.breed}</p>
              <p className="text-muted">{form.city}, {form.district}, {form.state}</p>
            </div>
            <CommissionPreviewCard price={form.price || 0} deliveryFee={form.delivery_available ? form.delivery_fee_estimate : 0} />
            <div className="space-y-2.5 pt-2">
              <label className="flex items-start gap-2.5 text-xs text-ink cursor-pointer">
                <input type="checkbox" checked={form.seller_declaration_accepted} onChange={(e) => setForm({ ...form, seller_declaration_accepted: e.target.checked })} className="mt-0.5 accent-forest" />
                <span>I confirm this animal/bird category is legally permitted, all information is accurate, and I will follow animal welfare rules.</span>
              </label>
              <label className="flex items-start gap-2.5 text-xs text-ink cursor-pointer">
                <input type="checkbox" checked={form.commission_terms_accepted} onChange={(e) => setForm({ ...form, commission_terms_accepted: e.target.checked })} className="mt-0.5 accent-forest" />
                <span>I accept FarmConnect’s fixed 10% marketplace commission on eligible completed sales (90% seller share).</span>
              </label>
            </div>
          </div>
        )}

        <div className="flex flex-wrap justify-between gap-3 pt-4 border-t border-gray-100">
          {step > 1 ? (
            <button type="button" onClick={() => setStep((s) => s - 1)} className="fc-btn-secondary">Previous</button>
          ) : <div />}

          <div className="flex gap-2">
            {step < 4 ? (
              <button type="button" onClick={() => setStep((s) => s + 1)} className="fc-btn-primary">Next Step</button>
            ) : (
              <>
                <button type="button" disabled={submitting} onClick={() => handleSubmit(false)} className="fc-btn-secondary">Save Draft</button>
                <button type="button" disabled={submitting || !form.seller_declaration_accepted || !form.commission_terms_accepted} onClick={() => handleSubmit(true)} className="fc-btn-primary">
                  <CheckCircle2 className="h-4 w-4" /> Submit for Approval
                </button>
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

export const SellerListingsPage: React.FC = () => {
  const toast = useToast()
  const { data, isLoading, refetch } = useQuery({
    queryKey: ['seller-listings'],
    queryFn: async () => (await api.get('/seller/listings')).data.data,
  })
  const items: Listing[] = data || []

  const action = async (id: string, ep: string, msg: string) => {
    try {
      await api.post(`/seller/listings/${id}/${ep}`)
      toast.success(msg)
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  if (isLoading) return <LoadingSkeleton rows={4} />
  if (!items.length) {
    return (
      <EmptyState
        title="No listings yet"
        description="Add your first dairy cow, buffalo, goat, sheep, poultry, or farm bird listing."
        action={<Link to="/seller/listings/new" className="fc-btn-primary">Add New Listing</Link>}
      />
    )
  }

  return (
    <div className="space-y-4">
      <div className="flex justify-end">
        <Link to="/seller/listings/new" className="fc-btn-primary"><PlusCircle className="h-4 w-4" /> Add Listing</Link>
      </div>
      <div className="fc-card overflow-hidden">
        <div tabIndex={0} role="region" aria-label="Seller listings table" className="fc-table-wrapper">
          <table className="fc-responsive-table text-sm">
            <thead>
              <tr className="text-left text-xs uppercase tracking-wider text-muted">
                <th className="px-4 py-3 font-semibold">Listing</th>
                <th className="px-4 py-3 font-semibold">Price</th>
                <th className="px-4 py-3 font-semibold">Avail</th>
                <th className="px-4 py-3 font-semibold">Status</th>
                <th className="px-4 py-3 font-semibold text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {items.map((l) => (
                <tr key={l.id}>
                  <td data-label="Listing" className="px-4 py-3">
                    <div className="flex items-center gap-3">
                      <img src={l.cover_image || FALLBACK_ANIMAL_IMAGE} alt="" className="h-11 w-14 rounded-lg object-cover bg-gray-100" />
                      <div>
                        <p className="font-bold text-ink">{l.title}</p>
                        <p className="text-xs text-muted">{l.breed} · {l.views_count} views</p>
                      </div>
                    </div>
                  </td>
                  <td data-label="Price" className="px-4 py-3 font-bold text-forest">{formatINR(l.price)}</td>
                  <td data-label="Avail" className="px-4 py-3 text-xs">{l.available_quantity} / {l.quantity}</td>
                  <td data-label="Status" className="px-4 py-3"><StatusBadge status={l.status} /></td>
                  <td data-label="Actions" className="px-4 py-3 text-right">
                    <div className="inline-flex gap-2">
                      {l.status === 'draft' && (
                        <button type="button" onClick={() => action(l.id, 'submit', 'Submitted for admin review!')} className="text-xs font-bold text-forest hover:underline">Submit</button>
                      )}
                      {l.status === 'active' && (
                        <button type="button" onClick={() => action(l.id, 'pause', 'Listing paused.')} className="inline-flex items-center gap-1 text-xs font-semibold text-muted hover:text-ink">
                          <Pause className="h-3.5 w-3.5" /> Pause
                        </button>
                      )}
                      {l.status === 'paused' && (
                        <button type="button" onClick={() => action(l.id, 'resume', 'Listing resumed!')} className="inline-flex items-center gap-1 text-xs font-semibold text-forest">
                          <Play className="h-3.5 w-3.5" /> Resume
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

export const SellerInventoryPage: React.FC = () => {
  const { data = [], isLoading } = useQuery({
    queryKey: ['seller-inventory'],
    queryFn: async () => (await api.get('/seller/inventory')).data.data,
  })
  if (isLoading) return <LoadingSkeleton rows={4} />
  return (
    <div className="fc-card overflow-hidden">
      <div tabIndex={0} role="region" aria-label="Seller inventory table" className="fc-table-wrapper">
        <table className="fc-responsive-table text-sm">
          <thead>
            <tr className="text-left text-xs uppercase tracking-wider text-muted">
              <th className="px-4 py-3 font-semibold">Listing</th>
              <th className="px-4 py-3 font-semibold">Available</th>
              <th className="px-4 py-3 font-semibold">Reserved</th>
              <th className="px-4 py-3 font-semibold">Sold</th>
              <th className="px-4 py-3 font-semibold">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {data.map((inv: { id: string; listing_title: string; breed: string; available_quantity: number; reserved_quantity: number; sold_quantity: number; status: string }) => (
              <tr key={inv.id}>
                <td data-label="Listing" className="px-4 py-3"><p className="font-bold text-ink">{inv.listing_title}</p><p className="text-xs text-muted">{inv.breed}</p></td>
                <td data-label="Available" className="px-4 py-3 font-bold text-forest">{inv.available_quantity}</td>
                <td data-label="Reserved" className="px-4 py-3 font-bold text-amber-700">{inv.reserved_quantity}</td>
                <td data-label="Sold" className="px-4 py-3 font-bold text-ink">{inv.sold_quantity}</td>
                <td data-label="Status" className="px-4 py-3"><StatusBadge status={inv.status} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export const SellerRequestsPage: React.FC = () => {
  const toast = useToast()
  const navigate = useNavigate()
  const [counterFor, setCounterFor] = useState<PurchaseRequest | null>(null)
  const [counterPrice, setCounterPrice] = useState('')
  const [counterMsg, setCounterMsg] = useState('')

  const { data, isLoading, refetch } = useQuery({
    queryKey: ['seller-requests'],
    queryFn: async () => (await api.get('/seller/purchase-requests')).data.data,
  })
  const items: PurchaseRequest[] = data || []

  const accept = async (id: string) => {
    try {
      const res = await api.post(`/seller/purchase-requests/${id}/accept`)
      toast.success('Request accepted! Order created and inventory reserved.')
      refetch()
      navigate(`/seller/orders/${res.data.data.order.id}`)
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  const reject = async (id: string) => {
    try {
      await api.post(`/seller/purchase-requests/${id}/reject`, { reason: 'Unable to fulfill at this price/date.' })
      toast.info('Request declined.')
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  const sendCounter = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!counterFor) return
    try {
      await api.post(`/seller/purchase-requests/${counterFor.id}/counter-offer`, {
        unit_price: Number(counterPrice),
        message: counterMsg,
      })
      toast.success('Counter-offer sent to buyer!')
      setCounterFor(null); setCounterPrice(''); setCounterMsg('')
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  if (isLoading) return <LoadingSkeleton rows={4} />
  if (!items.length) return <EmptyState title="No purchase requests yet" description="Incoming buyer offers and purchase requests will appear here." />

  return (
    <div className="space-y-4">
      {items.map((pr) => (
        <div key={pr.id} className="fc-card p-5 space-y-3">
          <div className="flex flex-wrap justify-between gap-3">
            <div>
              <h3 className="font-bold text-ink">{pr.listing_title}</h3>
              <p className="text-xs text-muted">Buyer: {pr.buyer_name} · Qty: {pr.quantity} · Offer: <strong className="text-forest">{formatINR(pr.requested_unit_price)}</strong> (Listed {formatINR(pr.original_listing_price)})</p>
              {pr.message && <p className="text-xs text-ink/80 mt-1 italic">“{pr.message}”</p>}
            </div>
            <StatusBadge status={pr.status} />
          </div>
          {pr.status === 'pending' && (
            <div className="flex flex-wrap gap-2 justify-end">
              <button type="button" onClick={() => accept(pr.id)} className="fc-btn-primary">Accept & Create Order</button>
              <button type="button" onClick={() => { setCounterFor(pr); setCounterPrice(pr.original_listing_price) }} className="fc-btn-secondary">Counter-Offer</button>
              <button type="button" onClick={() => reject(pr.id)} className="fc-btn-danger">Reject</button>
            </div>
          )}
          {pr.order_id && (
            <div className="flex justify-end"><Link to={`/seller/orders/${pr.order_id}`} className="text-xs font-bold text-forest hover:underline">Open Order →</Link></div>
          )}
        </div>
      ))}

      <ModalDialog open={Boolean(counterFor)} onClose={() => setCounterFor(null)} title="Send Counter-Offer">
        <form onSubmit={sendCounter} className="space-y-4">
          <p className="text-sm text-muted">Counter-offering on <strong>{counterFor?.listing_title}</strong>.</p>
          <div><label htmlFor="co-price" className="fc-label">Your Counter Unit Price (₹)</label><input id="co-price" type="number" min={1} required value={counterPrice} onChange={(e) => setCounterPrice(e.target.value)} className="fc-input" /></div>
          <CommissionPreviewCard price={counterPrice || 0} />
          <div><label htmlFor="co-msg" className="fc-label">Message</label><textarea id="co-msg" rows={2} value={counterMsg} onChange={(e) => setCounterMsg(e.target.value)} className="fc-input" /></div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setCounterFor(null)} className="fc-btn-secondary">Cancel</button>
            <button type="submit" className="fc-btn-primary">Send Counter-Offer</button>
          </div>
        </form>
      </ModalDialog>
    </div>
  )
}

export const SellerOrdersPage: React.FC = () => {
  const { data, isLoading } = useQuery({
    queryKey: ['seller-orders'],
    queryFn: async () => (await api.get('/seller/orders')).data.data,
  })
  const orders: Order[] = data || []
  if (isLoading) return <LoadingSkeleton rows={4} />
  if (!orders.length) return <EmptyState title="No orders yet" description="Orders appear once you accept a buyer's purchase request." />

  return (
    <div className="fc-card overflow-hidden">
      <div tabIndex={0} role="region" aria-label="Seller orders table" className="fc-table-wrapper">
        <table className="fc-responsive-table text-sm">
          <thead>
            <tr className="text-left text-xs uppercase tracking-wider text-muted">
              <th className="px-4 py-3 font-semibold">Order</th>
              <th className="px-4 py-3 font-semibold">Buyer</th>
              <th className="px-4 py-3 font-semibold">Sale Price</th>
              <th className="px-4 py-3 font-semibold">10% Fee</th>
              <th className="px-4 py-3 font-semibold">Your 90%</th>
              <th className="px-4 py-3 font-semibold">Status</th>
              <th className="px-4 py-3 font-semibold text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {orders.map((o) => (
              <tr key={o.id}>
                <td data-label="Order" className="px-4 py-3 font-mono text-xs font-bold">{o.order_number}</td>
                <td data-label="Buyer" className="px-4 py-3">{o.buyer_name}</td>
                <td data-label="Sale Price" className="px-4 py-3 font-semibold">{formatINR(o.eligible_amount)}</td>
                <td data-label="10% Fee" className="px-4 py-3 text-earth font-semibold">−{formatINR(o.commission_amount)}</td>
                <td data-label="Your 90%" className="px-4 py-3 font-bold text-forest">{formatINR(o.seller_allocation)}</td>
                <td data-label="Status" className="px-4 py-3"><StatusBadge status={o.status} /></td>
                <td data-label="Action" className="px-4 py-3 text-right">
                  <Link to={`/seller/orders/${o.id}`} className="text-xs font-bold text-forest hover:underline">Manage →</Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export const SellerEarningsPage: React.FC = () => {
  const { data, isLoading } = useQuery({
    queryKey: ['seller-earnings'],
    queryFn: async () => (await api.get('/seller/earnings')).data.data,
  })
  if (isLoading) return <LoadingSkeleton rows={5} />
  const s = data?.summary || {}
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Gross Sales" value={formatINR(s.gross_sales)} />
        <StatCard label="FarmConnect Fee (10%)" value={formatINR(s.platform_commission)} accent="earth" />
        <StatCard label="Net Seller Earnings" value={formatINR(s.net_earnings)} accent="green" />
        <StatCard label="Pending Settlement" value={formatINR(s.pending_settlement)} accent="amber" subtitle={`Settled: ${formatINR(s.settled_amount)}`} />
      </div>
      {data?.chart?.length > 0 && (
        <div className="fc-card p-6 space-y-4">
          <h2 className="font-bold text-ink">Monthly Sales vs Earnings</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.chart}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                <XAxis dataKey="month" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="gross_sales" name="Gross Sales (₹)" fill="#14532D" radius={[6, 6, 0, 0]} />
                <Bar dataKey="seller_earnings" name="Seller Share (₹)" fill="#16A34A" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </div>
  )
}

export const SellerSettlementsPage: React.FC = () => {
  const { data = [], isLoading } = useQuery<Settlement[]>({
    queryKey: ['seller-settlements'],
    queryFn: async () => (await api.get('/seller/settlements')).data.data,
  })
  if (isLoading) return <LoadingSkeleton rows={4} />
  if (!data.length) return <EmptyState title="No settlement records yet" description="Settlement allocations appear here after buyers complete verified payments." />
  return (
    <div className="fc-card overflow-hidden">
      <div tabIndex={0} role="region" aria-label="Seller settlements" className="fc-table-wrapper">
        <table className="fc-responsive-table text-sm">
          <thead>
            <tr className="text-left text-xs uppercase tracking-wider text-muted">
              <th className="px-4 py-3 font-semibold">Order</th>
              <th className="px-4 py-3 font-semibold">Ref</th>
              <th className="px-4 py-3 font-semibold">Gross 90%</th>
              <th className="px-4 py-3 font-semibold">Net Payable</th>
              <th className="px-4 py-3 font-semibold">Status</th>
              <th className="px-4 py-3 font-semibold">Settled At</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {data.map((st) => (
              <tr key={st.id}>
                <td data-label="Order" className="px-4 py-3 font-mono text-xs font-bold">{st.order_number}</td>
                <td data-label="Ref" className="px-4 py-3 font-mono text-xs text-muted">{st.provider_transfer_ref || 'Pending'}</td>
                <td data-label="Gross 90%" className="px-4 py-3">{formatINR(st.gross_seller_share)}</td>
                <td data-label="Net Payable" className="px-4 py-3 font-bold text-forest">{formatINR(st.net_payable)}</td>
                <td data-label="Status" className="px-4 py-3"><StatusBadge status={st.status} /></td>
                <td data-label="Settled At" className="px-4 py-3 text-xs text-muted">{formatDate(st.settled_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export const SellerAdsPage: React.FC = () => {
  const toast = useToast()
  const [open, setOpen] = useState(false)
  const [listingId, setListingId] = useState('')
  const [packageId, setPackageId] = useState('')

  const { data: ads = [], refetch } = useQuery<Advertisement[]>({
    queryKey: ['seller-ads'],
    queryFn: async () => (await api.get('/seller/advertisements')).data.data,
  })
  const { data: pkgs = [] } = useQuery<AdvertisementPackage[]>({
    queryKey: ['ad-packages'],
    queryFn: async () => (await api.get('/advertisement-packages')).data.data,
  })
  const { data: myListings = [] } = useQuery<Listing[]>({
    queryKey: ['seller-listings-active'],
    queryFn: async () => (await api.get('/seller/listings?status=active')).data.data,
  })

  const createAd = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await api.post('/seller/advertisements', { listing_id: listingId, package_id: packageId })
      toast.success('Advertisement request submitted for admin approval!')
      setOpen(false)
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap justify-between items-center gap-3">
        <p className="text-sm text-muted">Promote your active approved listings. Sample pricing only — no charge in development mode.</p>
        <button type="button" onClick={() => setOpen(true)} className="fc-btn-primary">
          <Megaphone className="h-4 w-4" /> Request Featured Ad
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {pkgs.map((p) => (
          <div key={p.id} className="fc-card p-5 space-y-2 border-t-4 border-harvest">
            <p className="text-xs font-bold uppercase text-earth">{p.duration_days} Day{p.duration_days > 1 ? 's' : ''}</p>
            <h3 className="font-bold text-ink">{p.name}</h3>
            <p className="text-2xl font-extrabold text-forest">{formatINR(p.price)}</p>
            <p className="text-xs text-muted">{p.description}</p>
            {p.is_sample_pricing && <span className="inline-block text-[10px] font-semibold bg-amber-50 text-amber-800 px-2 py-0.5 rounded-full">Sample Package</span>}
          </div>
        ))}
      </div>

      <div className="space-y-3">
        {ads.map((ad) => (
          <div key={ad.id} className="fc-card p-4 flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="font-bold text-ink">{ad.listing_title}</p>
              <p className="text-xs text-muted">{ad.package_name} · {formatDate(ad.starts_at)} – {formatDate(ad.ends_at)}</p>
              <p className="text-xs text-muted">Impressions: {ad.impressions_count} · Clicks: {ad.clicks_count}</p>
            </div>
            <StatusBadge status={ad.status} />
          </div>
        ))}
      </div>

      <ModalDialog open={open} onClose={() => setOpen(false)} title="Request Featured Advertisement">
        <form onSubmit={createAd} className="space-y-4">
          <div>
            <label htmlFor="ad-lst" className="fc-label">Active Listing</label>
            <select id="ad-lst" required value={listingId} onChange={(e) => setListingId(e.target.value)} className="fc-input">
              <option value="">Select listing...</option>
              {myListings.map((l) => <option key={l.id} value={l.id}>{l.title} ({formatINR(l.price)})</option>)}
            </select>
          </div>
          <div>
            <label htmlFor="ad-pkg" className="fc-label">Package</label>
            <select id="ad-pkg" required value={packageId} onChange={(e) => setPackageId(e.target.value)} className="fc-input">
              <option value="">Select package...</option>
              {pkgs.map((p) => <option key={p.id} value={p.id}>{p.name} — {formatINR(p.price)}</option>)}
            </select>
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setOpen(false)} className="fc-btn-secondary">Cancel</button>
            <button type="submit" className="fc-btn-primary">Submit Request</button>
          </div>
        </form>
      </ModalDialog>
    </div>
  )
}
