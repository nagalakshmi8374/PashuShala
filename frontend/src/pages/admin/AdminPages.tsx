import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  Users,
  Package,
  ShoppingBag,
  BadgePercent,
  Wallet,
  AlertTriangle,
  Download,
  RefreshCw,
  CheckCircle2,
  XCircle,
  Megaphone,
  ShieldAlert,
} from 'lucide-react'
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  PieChart,
  Pie,
  Cell,
} from 'recharts'
import { api, formatDate, formatDateTime, formatINR, getApiError } from '../../services/api'
import {
  Advertisement,
  Category,
  Commission,
  Complaint,
  Listing,
  Order,
  Payment,
  Refund,
  Review,
  Settlement,
  User,
} from '../../types'
import { useToast } from '../../context/ToastContext'
import {
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  StatCard,
  StatusBadge,
} from '../../components/common/CommonUI'

const PIE_COLORS = ['#14532D', '#16A34A', '#F4B942', '#8B5E3C', '#2563EB', '#64748B', '#059669', '#D97706']

export const AdminOverviewPage: React.FC = () => {
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['admin-dashboard'],
    queryFn: async () => (await api.get('/admin/dashboard')).data.data,
  })
  if (isLoading) return <LoadingSkeleton rows={6} />
  if (isError || !data) return <ErrorState onRetry={() => refetch()} />
  const m = data.metrics

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="Total Users" value={m.total_users} subtitle={`${m.total_buyers} buyers · ${m.total_sellers} sellers · ${m.dual_role_users} dual`} icon={<Users className="h-5 w-5" />} />
        <StatCard label="Active Listings" value={m.active_listings} subtitle={`${m.pending_listing_approvals} pending approval`} accent="amber" icon={<Package className="h-5 w-5" />} />
        <StatCard label="Total Orders" value={m.total_orders} subtitle={`${m.completed_orders} completed · ${m.payment_success_rate}% pay ok`} accent="blue" icon={<ShoppingBag className="h-5 w-5" />} />
        <StatCard label="Gross Commission (10%)" value={formatINR(m.gross_commission)} subtitle={`GTV: ${formatINR(m.gross_transaction_value)}`} accent="green" icon={<BadgePercent className="h-5 w-5" />} />
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <StatCard label="Seller Payable (90%)" value={formatINR(m.seller_payable)} accent="green" icon={<Wallet className="h-5 w-5" />} />
        <StatCard label="Pending Settlements" value={formatINR(m.pending_settlements)} accent="amber" />
        <StatCard label="Pending Verifications" value={m.pending_seller_verifications} accent="earth" />
        <StatCard label="Open Complaints / Fraud" value={`${m.open_complaints} / ${m.open_fraud_reports}`} accent="amber" icon={<AlertTriangle className="h-5 w-5" />} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 fc-card p-6 space-y-4">
          <h2 className="font-bold text-ink">Gross Transaction Value & Commission (INR)</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.charts.revenue_series}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                <XAxis dataKey="label" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="gtv" name="GTV (₹)" fill="#14532D" radius={[6, 6, 0, 0]} />
                <Bar dataKey="commission" name="Commission (₹)" fill="#F4B942" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-5 fc-card p-6 space-y-4">
          <h2 className="font-bold text-ink">Listings by Category</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={data.charts.category_distribution} dataKey="count" nameKey="name" cx="50%" cy="50%" outerRadius={85} label>
                  {data.charts.category_distribution.map((_: unknown, idx: number) => (
                    <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <Link to="/admin/listings/pending" className="fc-card p-4 hover:border-forest transition text-center">
          <p className="text-xl font-extrabold text-amber-700">{m.pending_listing_approvals}</p>
          <p className="text-xs font-semibold text-muted mt-0.5">Review Pending Listings →</p>
        </Link>
        <Link to="/admin/verifications" className="fc-card p-4 hover:border-forest transition text-center">
          <p className="text-xl font-extrabold text-forest">{m.pending_seller_verifications}</p>
          <p className="text-xs font-semibold text-muted mt-0.5">Verify Sellers →</p>
        </Link>
        <Link to="/admin/advertisements" className="fc-card p-4 hover:border-forest transition text-center">
          <p className="text-xl font-extrabold text-earth">{m.pending_advertisements}</p>
          <p className="text-xs font-semibold text-muted mt-0.5">Approve Ads →</p>
        </Link>
        <Link to="/admin/refunds" className="fc-card p-4 hover:border-forest transition text-center">
          <p className="text-xl font-extrabold text-ink">{formatINR(m.refunds_total)}</p>
          <p className="text-xs font-semibold text-muted mt-0.5">Manage Refunds →</p>
        </Link>
      </div>
    </div>
  )
}

export const AdminUsersPage: React.FC<{ roleFilter?: string }> = ({ roleFilter = 'all' }) => {
  const toast = useToast()
  const { data: users = [], isLoading, refetch } = useQuery<User[]>({
    queryKey: ['admin-users', roleFilter],
    queryFn: async () => (await api.get(`/admin/users?role=${roleFilter}`)).data.data,
  })

  const toggleStatus = async (u: User) => {
    const next = u.status === 'active' ? 'suspended' : 'active'
    if (!window.confirm(`${next === 'suspended' ? 'Suspend' : 'Restore'} ${u.full_name}?`)) return
    try {
      await api.patch(`/admin/users/${u.id}/status`, { status: next, reason: `Admin action: ${next}` })
      toast.success(`User marked ${next}.`)
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  if (isLoading) return <LoadingSkeleton rows={5} />
  return (
    <div className="fc-card overflow-hidden">
      <div tabIndex={0} role="region" aria-label="Users table" className="fc-table-wrapper">
        <table className="fc-responsive-table text-sm">
          <thead>
            <tr className="text-left text-xs uppercase tracking-wider text-muted">
              <th className="px-4 py-3 font-semibold">User</th>
              <th className="px-4 py-3 font-semibold">Mobile / Email</th>
              <th className="px-4 py-3 font-semibold">Roles</th>
              <th className="px-4 py-3 font-semibold">Status</th>
              <th className="px-4 py-3 font-semibold text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {users.map((u) => (
              <tr key={u.id}>
                <td data-label="User" className="px-4 py-3 font-bold text-ink">{u.full_name}</td>
                <td data-label="Contact" className="px-4 py-3 text-xs text-muted">{u.mobile}<br />{u.email || '—'}</td>
                <td data-label="Roles" className="px-4 py-3"><div className="flex flex-wrap gap-1">{u.roles.map((r) => <StatusBadge key={r} status={r} />)}</div></td>
                <td data-label="Status" className="px-4 py-3"><StatusBadge status={u.status} /></td>
                <td data-label="Action" className="px-4 py-3 text-right">
                  {!u.roles.includes('super_admin') && (
                    <button type="button" onClick={() => toggleStatus(u)} className={`text-xs font-bold ${u.status === 'active' ? 'text-red-700' : 'text-forest'} hover:underline`}>
                      {u.status === 'active' ? 'Suspend' : 'Restore'}
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export const AdminVerificationsPage: React.FC = () => {
  const toast = useToast()
  const { data = [], isLoading, refetch } = useQuery({
    queryKey: ['admin-verifications'],
    queryFn: async () => (await api.get('/admin/sellers/pending')).data.data,
  })
  const decide = async (id: string, action: 'approve' | 'reject') => {
    try {
      await api.post(`/admin/sellers/${id}/${action}`, { reason: `Admin ${action}d seller verification.` })
      toast.success(`Seller verification ${action}d.`)
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    }
  }
  if (isLoading) return <LoadingSkeleton rows={3} />
  if (!data.length) return <EmptyState title="No verification records" description="Seller verification requests will appear here." />

  return (
    <div className="space-y-3">
      {data.map((v: { id: string; user_name: string; farm_name: string; document_type: string; document_number_masked: string; farm_address_summary: string; status: string }) => (
        <div key={v.id} className="fc-card p-5 flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="font-bold text-ink">{v.user_name} {v.farm_name ? `· ${v.farm_name}` : ''}</p>
            <p className="text-xs text-muted">{v.document_type}: {v.document_number_masked} · {v.farm_address_summary}</p>
          </div>
          <div className="flex items-center gap-2">
            <StatusBadge status={v.status} />
            {v.status === 'pending' && (
              <>
                <button type="button" onClick={() => decide(v.id, 'approve')} className="fc-btn-primary py-1.5 px-3 text-xs min-h-[34px]">Approve</button>
                <button type="button" onClick={() => decide(v.id, 'reject')} className="fc-btn-danger py-1.5 px-3 text-xs min-h-[34px]">Reject</button>
              </>
            )}
          </div>
        </div>
      ))}
    </div>
  )
}

export const AdminCategoriesPage: React.FC = () => {
  const toast = useToast()
  const [name, setName] = useState('')
  const [group, setGroup] = useState('Livestock')
  const [multi, setMulti] = useState(false)

  const { data: cats = [], isLoading, refetch } = useQuery<Category[]>({
    queryKey: ['admin-categories'],
    queryFn: async () => (await api.get('/admin/categories')).data.data,
  })

  const create = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await api.post('/admin/categories', { name, group_name: group, allow_multi_quantity: multi })
      toast.success('Category created!')
      setName('')
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  const toggle = async (c: Category) => {
    try {
      await api.patch(`/admin/categories/${c.id}`, { is_enabled: !c.is_enabled })
      toast.success(`Category ${c.is_enabled ? 'disabled' : 'enabled'}.`)
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  if (isLoading) return <LoadingSkeleton rows={4} />
  return (
    <div className="space-y-6">
      <form onSubmit={create} className="fc-card p-5 flex flex-wrap gap-3 items-end">
        <div className="flex-1 min-w-[180px]"><label className="fc-label">New Category Name</label><input required value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Dairy Calves" className="fc-input" /></div>
        <div className="w-48"><label className="fc-label">Group</label><select value={group} onChange={(e) => setGroup(e.target.value)} className="fc-input"><option>Dairy Animals</option><option>Livestock</option><option>Poultry</option><option>Birds</option><option>Other Farm Animals</option></select></div>
        <label className="inline-flex items-center gap-2 text-xs font-medium pb-3"><input type="checkbox" checked={multi} onChange={(e) => setMulti(e.target.checked)} className="accent-forest" /> Multi-quantity</label>
        <button type="submit" className="fc-btn-primary">Add Category</button>
      </form>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {cats.map((c) => (
          <div key={c.id} className="fc-card p-4 flex items-center justify-between gap-3">
            <div>
              <p className="font-bold text-ink">{c.name}</p>
              <p className="text-xs text-muted">{c.group_name} · /{c.slug}</p>
            </div>
            <button type="button" onClick={() => toggle(c)} className={`text-xs font-bold px-3 py-1.5 rounded-lg border ${c.is_enabled ? 'bg-green-50 text-forest border-green-200' : 'bg-gray-100 text-muted border-gray-300'}`}>
              {c.is_enabled ? 'Enabled' : 'Disabled'}
            </button>
          </div>
        ))}
      </div>
    </div>
  )
}

export const AdminListingsPage: React.FC<{ pendingOnly?: boolean }> = ({ pendingOnly = false }) => {
  const toast = useToast()
  const endpoint = pendingOnly ? '/admin/listings/pending' : '/admin/listings'
  const { data, isLoading, refetch } = useQuery({
    queryKey: ['admin-listings', pendingOnly],
    queryFn: async () => (await api.get(endpoint)).data.data,
  })
  const items: Listing[] = data || []

  const moderate = async (id: string, action: 'approve' | 'reject' | 'request-changes' | 'suspend') => {
    const reason = action === 'approve' ? 'Approved by admin moderation.' : window.prompt(`Enter reason for ${action}:`, 'Please update details.') || 'Moderated by admin'
    try {
      await api.post(`/admin/listings/${id}/${action}`, { reason })
      toast.success(`Listing ${action}d!`)
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  if (isLoading) return <LoadingSkeleton rows={4} />
  if (!items.length) return <EmptyState title={pendingOnly ? 'No pending listings!' : 'No listings found'} description="All submitted listings have been reviewed." />

  return (
    <div className="space-y-4">
      {items.map((l) => (
        <div key={l.id} className="fc-card p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-center gap-4 min-w-0">
            <img src={l.cover_image} alt="" className="h-20 w-24 rounded-xl object-cover shrink-0 bg-gray-100" />
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <p className="font-bold text-ink truncate">{l.title}</p>
                <StatusBadge status={l.status} />
              </div>
              <p className="text-xs text-muted">{l.category_name} · {l.breed} · {formatINR(l.price)} · {l.location_label}</p>
              <p className="text-xs text-muted">Seller: {l.seller?.farm_name || l.seller?.full_name}</p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2 shrink-0">
            {['submitted', 'under_review', 'changes_requested', 'rejected'].includes(l.status) && (
              <button type="button" onClick={() => moderate(l.id, 'approve')} className="fc-btn-primary py-1.5 px-3 text-xs min-h-[34px]">
                <CheckCircle2 className="h-3.5 w-3.5" /> Approve
              </button>
            )}
            {['submitted', 'under_review'].includes(l.status) && (
              <>
                <button type="button" onClick={() => moderate(l.id, 'request-changes')} className="fc-btn-secondary py-1.5 px-3 text-xs min-h-[34px]">Request Changes</button>
                <button type="button" onClick={() => moderate(l.id, 'reject')} className="fc-btn-danger py-1.5 px-3 text-xs min-h-[34px]">
                  <XCircle className="h-3.5 w-3.5" /> Reject
                </button>
              </>
            )}
            {l.status === 'active' && (
              <button type="button" onClick={() => moderate(l.id, 'suspend')} className="fc-btn-danger py-1.5 px-3 text-xs min-h-[34px]">Suspend</button>
            )}
          </div>
        </div>
      ))}
    </div>
  )
}

export const AdminOrdersPage: React.FC = () => {
  const { data, isLoading } = useQuery({
    queryKey: ['admin-orders'],
    queryFn: async () => (await api.get('/admin/orders')).data.data,
  })
  const orders: Order[] = data || []
  if (isLoading) return <LoadingSkeleton rows={5} />
  return (
    <div className="fc-card overflow-hidden">
      <div tabIndex={0} role="region" aria-label="Admin orders table" className="fc-table-wrapper">
        <table className="fc-responsive-table text-sm">
          <thead>
            <tr className="text-left text-xs uppercase tracking-wider text-muted">
              <th className="px-4 py-3 font-semibold">Order</th>
              <th className="px-4 py-3 font-semibold">Buyer / Seller</th>
              <th className="px-4 py-3 font-semibold">Sale Price</th>
              <th className="px-4 py-3 font-semibold">10% Comm.</th>
              <th className="px-4 py-3 font-semibold">Seller 90%</th>
              <th className="px-4 py-3 font-semibold">Status</th>
              <th className="px-4 py-3 font-semibold text-right">View</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {orders.map((o) => (
              <tr key={o.id}>
                <td data-label="Order" className="px-4 py-3 font-mono text-xs font-bold">{o.order_number}</td>
                <td data-label="Parties" className="px-4 py-3 text-xs"><strong>{o.buyer_name}</strong><br /><span className="text-muted">→ {o.seller_name}</span></td>
                <td data-label="Sale Price" className="px-4 py-3 font-semibold">{formatINR(o.eligible_amount)}</td>
                <td data-label="10% Comm." className="px-4 py-3 font-bold text-earth">{formatINR(o.commission_amount)}</td>
                <td data-label="Seller 90%" className="px-4 py-3 font-bold text-forest">{formatINR(o.seller_allocation)}</td>
                <td data-label="Status" className="px-4 py-3"><StatusBadge status={o.status} /></td>
                <td data-label="View" className="px-4 py-3 text-right"><Link to={`/admin/orders/${o.id}`} className="text-xs font-bold text-forest hover:underline">Open →</Link></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export const AdminPaymentsPage: React.FC = () => {
  const toast = useToast()
  const { data: payments = [], isLoading, refetch } = useQuery<Payment[]>({
    queryKey: ['admin-payments'],
    queryFn: async () => (await api.get('/admin/payments')).data.data,
  })
  const reconcile = async () => {
    try {
      const res = await api.post('/admin/payments/reconcile')
      toast.success(`Reconciled: ${res.data.data.matched} matched, ${res.data.data.flagged} flagged.`)
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    }
  }
  if (isLoading) return <LoadingSkeleton rows={4} />
  return (
    <div className="space-y-4">
      <div className="flex justify-end">
        <button type="button" onClick={reconcile} className="fc-btn-secondary">
          <RefreshCw className="h-4 w-4" /> Run Reconciliation Check
        </button>
      </div>
      <div className="fc-card overflow-hidden">
        <div tabIndex={0} role="region" aria-label="Payments table" className="fc-table-wrapper">
          <table className="fc-responsive-table text-sm">
            <thead>
              <tr className="text-left text-xs uppercase tracking-wider text-muted">
                <th className="px-4 py-3 font-semibold">Order</th>
                <th className="px-4 py-3 font-semibold">Provider Ref</th>
                <th className="px-4 py-3 font-semibold">Amount</th>
                <th className="px-4 py-3 font-semibold">Status</th>
                <th className="px-4 py-3 font-semibold">Recon</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {payments.map((p) => (
                <tr key={p.id}>
                  <td data-label="Order" className="px-4 py-3 font-mono text-xs font-bold">{p.order_number}</td>
                  <td data-label="Ref" className="px-4 py-3 font-mono text-xs text-muted">{p.provider_payment_id || p.provider_order_id}</td>
                  <td data-label="Amount" className="px-4 py-3 font-bold text-forest">{formatINR(p.amount)}</td>
                  <td data-label="Status" className="px-4 py-3"><StatusBadge status={p.status} /></td>
                  <td data-label="Recon" className="px-4 py-3"><StatusBadge status={p.reconciliation_status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

export const AdminCommissionsPage: React.FC = () => {
  const { data, isLoading } = useQuery({
    queryKey: ['admin-commissions'],
    queryFn: async () => (await api.get('/admin/commissions')).data.data,
  })
  if (isLoading) return <LoadingSkeleton rows={4} />
  const s = data?.summary || {}
  const recs: Commission[] = data?.records || []
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="GTV (Eligible Sales)" value={formatINR(s.gross_transaction_value)} />
        <StatCard label="Gross Commission (10%)" value={formatINR(s.gross_commission)} accent="green" />
        <StatCard label="Refunded Commission" value={formatINR(s.refunded_commission)} accent="amber" />
        <StatCard label="Net Commission Revenue" value={formatINR(s.net_commission)} accent="blue" />
      </div>
      <div className="fc-card overflow-hidden">
        <div tabIndex={0} role="region" aria-label="Commissions table" className="fc-table-wrapper">
          <table className="fc-responsive-table text-sm">
            <thead>
              <tr className="text-left text-xs uppercase tracking-wider text-muted">
                <th className="px-4 py-3 font-semibold">Order</th>
                <th className="px-4 py-3 font-semibold">Category</th>
                <th className="px-4 py-3 font-semibold">Sale Amount</th>
                <th className="px-4 py-3 font-semibold">10% Comm.</th>
                <th className="px-4 py-3 font-semibold">Seller 90%</th>
                <th className="px-4 py-3 font-semibold">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {recs.map((c) => (
                <tr key={c.id}>
                  <td data-label="Order" className="px-4 py-3 font-mono text-xs font-bold">{c.order_number}</td>
                  <td data-label="Category" className="px-4 py-3 text-xs">{c.category_name || '—'}</td>
                  <td data-label="Sale" className="px-4 py-3">{formatINR(c.eligible_sale_amount)}</td>
                  <td data-label="Comm." className="px-4 py-3 font-bold text-earth">{formatINR(c.net_commission)}</td>
                  <td data-label="Seller" className="px-4 py-3 font-bold text-forest">{formatINR(c.seller_allocation)}</td>
                  <td data-label="Status" className="px-4 py-3"><StatusBadge status={c.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

export const AdminSettlementsPage: React.FC = () => {
  const toast = useToast()
  const { data: items = [], isLoading, refetch } = useQuery<Settlement[]>({
    queryKey: ['admin-settlements'],
    queryFn: async () => (await api.get('/admin/settlements')).data.data,
  })
  const markSettled = async (id: string) => {
    try {
      await api.patch(`/admin/settlements/${id}`, { status: 'settled', notes: 'Settled via admin payout review (mock)' })
      toast.success('Settlement marked settled.')
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    }
  }
  if (isLoading) return <LoadingSkeleton rows={4} />
  return (
    <div className="fc-card overflow-hidden">
      <div tabIndex={0} role="region" aria-label="Settlements table" className="fc-table-wrapper">
        <table className="fc-responsive-table text-sm">
          <thead>
            <tr className="text-left text-xs uppercase tracking-wider text-muted">
              <th className="px-4 py-3 font-semibold">Order</th>
              <th className="px-4 py-3 font-semibold">Seller</th>
              <th className="px-4 py-3 font-semibold">Net Payable</th>
              <th className="px-4 py-3 font-semibold">Status</th>
              <th className="px-4 py-3 font-semibold text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {items.map((st) => (
              <tr key={st.id}>
                <td data-label="Order" className="px-4 py-3 font-mono text-xs font-bold">{st.order_number}</td>
                <td data-label="Seller" className="px-4 py-3">{st.seller_name}</td>
                <td data-label="Payable" className="px-4 py-3 font-bold text-forest">{formatINR(st.net_payable)}</td>
                <td data-label="Status" className="px-4 py-3"><StatusBadge status={st.status} /></td>
                <td data-label="Action" className="px-4 py-3 text-right">
                  {['pending', 'allocated', 'processing'].includes(st.status) && (
                    <button type="button" onClick={() => markSettled(st.id)} className="text-xs font-bold text-forest hover:underline">Mark Settled</button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export const AdminRefundsPage: React.FC = () => {
  const toast = useToast()
  const { data: items = [], isLoading, refetch } = useQuery<Refund[]>({
    queryKey: ['admin-refunds'],
    queryFn: async () => (await api.get('/admin/refunds')).data.data,
  })
  const act = async (id: string, action: 'approve' | 'reject') => {
    try {
      await api.post(`/admin/refunds/${id}/${action}`, { admin_note: `Admin ${action}d refund request.` })
      toast.success(`Refund ${action}d!`)
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    }
  }
  if (isLoading) return <LoadingSkeleton rows={3} />
  if (!items.length) return <EmptyState title="No refund requests" description="Buyer and seller refund requests appear here." />
  return (
    <div className="space-y-3">
      {items.map((r) => (
        <div key={r.id} className="fc-card p-5 flex flex-wrap justify-between items-center gap-4">
          <div>
            <p className="font-bold text-ink">{r.order_number} · {formatINR(r.amount)} ({r.refund_type})</p>
            <p className="text-xs text-muted">{r.reason} · Comm. reversal: {formatINR(r.commission_reversal)}</p>
          </div>
          <div className="flex items-center gap-2">
            <StatusBadge status={r.status} />
            {['requested', 'under_review'].includes(r.status) && (
              <>
                <button type="button" onClick={() => act(r.id, 'approve')} className="fc-btn-primary py-1.5 px-3 text-xs min-h-[34px]">Approve</button>
                <button type="button" onClick={() => act(r.id, 'reject')} className="fc-btn-danger py-1.5 px-3 text-xs min-h-[34px]">Reject</button>
              </>
            )}
          </div>
        </div>
      ))}
    </div>
  )
}

export const AdminAdsPage: React.FC = () => {
  const toast = useToast()
  const { data, isLoading, refetch } = useQuery({
    queryKey: ['admin-ads'],
    queryFn: async () => (await api.get('/admin/advertisements')).data.data,
  })
  const act = async (id: string, ep: string) => {
    try {
      await api.post(`/admin/advertisements/${id}/${ep}`)
      toast.success('Advertisement updated.')
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    }
  }
  const runExpiry = async () => {
    const res = await api.post('/admin/advertisements/expire-check')
    toast.info(res.data.message)
    refetch()
  }
  if (isLoading) return <LoadingSkeleton rows={3} />
  const ads: Advertisement[] = data?.advertisements || []
  return (
    <div className="space-y-4">
      <div className="flex justify-end">
        <button type="button" onClick={runExpiry} className="fc-btn-secondary">
          <Megaphone className="h-4 w-4" /> Run Auto-Expiry Check
        </button>
      </div>
      {ads.map((ad) => (
        <div key={ad.id} className="fc-card p-5 flex flex-wrap justify-between items-center gap-4">
          <div>
            <p className="font-bold text-ink">{ad.listing_title}</p>
            <p className="text-xs text-muted">{ad.seller_name} · {ad.package_name} · {formatDate(ad.starts_at)} – {formatDate(ad.ends_at)} · {ad.impressions_count} impr. / {ad.clicks_count} clicks</p>
          </div>
          <div className="flex items-center gap-2">
            <StatusBadge status={ad.status} />
            {ad.status === 'pending' && (
              <>
                <button type="button" onClick={() => act(ad.id, 'approve')} className="fc-btn-primary py-1.5 px-3 text-xs min-h-[34px]">Approve</button>
                <button type="button" onClick={() => act(ad.id, 'reject')} className="fc-btn-danger py-1.5 px-3 text-xs min-h-[34px]">Reject</button>
              </>
            )}
            {['active', 'paused'].includes(ad.status) && (
              <button type="button" onClick={() => act(ad.id, 'pause')} className="fc-btn-secondary py-1.5 px-3 text-xs min-h-[34px]">{ad.status === 'active' ? 'Pause' : 'Resume'}</button>
            )}
          </div>
        </div>
      ))}
    </div>
  )
}

export const AdminReviewsPage: React.FC = () => {
  const toast = useToast()
  const { data: items = [], refetch } = useQuery<Review[]>({
    queryKey: ['admin-reviews'],
    queryFn: async () => (await api.get('/admin/reviews')).data.data,
  })
  const mod = async (id: string, status: 'approved' | 'hidden') => {
    await api.patch(`/admin/reviews/${id}`, { status })
    toast.success(`Review ${status}.`)
    refetch()
  }
  return (
    <div className="space-y-3">
      {items.map((r) => (
        <div key={r.id} className="fc-card p-5 flex flex-wrap justify-between items-start gap-4">
          <div className="max-w-xl">
            <p className="text-sm font-bold text-ink">{r.rating}★ — {r.reviewer_name} → {r.target_user_name}</p>
            <p className="text-sm text-muted mt-1">{r.comment}</p>
          </div>
          <div className="flex items-center gap-2">
            <StatusBadge status={r.status} />
            <button type="button" onClick={() => mod(r.id, r.status === 'hidden' ? 'approved' : 'hidden')} className="fc-btn-secondary py-1.5 px-3 text-xs min-h-[34px]">
              {r.status === 'hidden' ? 'Restore' : 'Hide'}
            </button>
          </div>
        </div>
      ))}
    </div>
  )
}

export const AdminComplaintsPage: React.FC = () => {
  const toast = useToast()
  const { data: items = [], refetch } = useQuery<Complaint[]>({
    queryKey: ['admin-complaints'],
    queryFn: async () => (await api.get('/admin/complaints')).data.data,
  })
  const resolve = async (id: string) => {
    const resp = window.prompt('Admin response to user:', 'Reviewed and addressed by FarmConnect support.')
    if (!resp) return
    await api.patch(`/admin/complaints/${id}`, { status: 'resolved', admin_response: resp })
    toast.success('Complaint resolved.')
    refetch()
  }
  return (
    <div className="space-y-3">
      {items.map((c) => (
        <div key={c.id} className="fc-card p-5 space-y-2">
          <div className="flex flex-wrap justify-between gap-2">
            <div><span className="font-mono text-xs text-muted">{c.ticket_number}</span><p className="font-bold text-ink">{c.subject}</p></div>
            <div className="flex gap-2"><StatusBadge status={c.priority} /><StatusBadge status={c.status} /></div>
          </div>
          <p className="text-sm text-muted">{c.description}</p>
          {c.status !== 'resolved' && c.status !== 'closed' && (
            <div className="flex justify-end"><button type="button" onClick={() => resolve(c.id)} className="fc-btn-primary py-1.5 px-3 text-xs min-h-[34px]">Respond & Resolve</button></div>
          )}
        </div>
      ))}
    </div>
  )
}

export const AdminFraudReportsPage: React.FC = () => {
  const toast = useToast()
  const { data, refetch } = useQuery({
    queryKey: ['admin-fraud'],
    queryFn: async () => (await api.get('/admin/fraud-reports')).data.data,
  })
  const reps = data?.fraud_reports || []
  const suspendListing = async (listingId: string) => {
    await api.post(`/admin/listings/${listingId}/suspend`, { reason: 'Suspended from fraud/welfare report.' })
    toast.success('Listing suspended and hidden publicly.')
    refetch()
  }
  if (!reps.length) return <EmptyState title="No fraud reports" description="Flagged listings and welfare concerns appear here." icon={<ShieldAlert className="h-6 w-6" />} />
  return (
    <div className="space-y-3">
      {reps.map((r: { id: string; target_type: string; target_id: string; category: string; description: string; status: string }) => (
        <div key={r.id} className="fc-card p-5 flex flex-wrap justify-between gap-3 items-center">
          <div>
            <p className="font-bold text-ink capitalize">{r.category.replace('_', ' ')} ({r.target_type})</p>
            <p className="text-xs text-muted">{r.description}</p>
          </div>
          <div className="flex items-center gap-2">
            <StatusBadge status={r.status} />
            {r.target_type === 'listing' && (
              <button type="button" onClick={() => suspendListing(r.target_id)} className="fc-btn-danger py-1.5 px-3 text-xs min-h-[34px]">Suspend Listing</button>
            )}
          </div>
        </div>
      ))}
    </div>
  )
}

export const AdminAnnouncementsPage: React.FC = () => {
  const toast = useToast()
  const [title, setTitle] = useState('')
  const [message, setMessage] = useState('')
  const [target, setTarget] = useState('all')
  const { data: list = [], refetch } = useQuery({
    queryKey: ['admin-announcements'],
    queryFn: async () => (await api.get('/admin/announcements')).data.data,
  })
  const send = async (e: React.FormEvent) => {
    e.preventDefault()
    const res = await api.post('/admin/announcements', { title, message, target_role: target })
    toast.success(res.data.message)
    setTitle(''); setMessage('')
    refetch()
  }
  return (
    <div className="space-y-6">
      <form onSubmit={send} className="fc-card p-6 space-y-4">
        <h2 className="font-bold text-ink">Send Platform Announcement</h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div className="sm:col-span-2"><label className="fc-label">Title</label><input required value={title} onChange={(e) => setTitle(e.target.value)} className="fc-input" /></div>
          <div><label className="fc-label">Audience</label><select value={target} onChange={(e) => setTarget(e.target.value)} className="fc-input"><option value="all">All Users</option><option value="buyer">Buyers</option><option value="seller">Sellers</option></select></div>
        </div>
        <div><label className="fc-label">Message</label><textarea required rows={3} value={message} onChange={(e) => setMessage(e.target.value)} className="fc-input" /></div>
        <button type="submit" className="fc-btn-primary">Send Announcement</button>
      </form>
      <div className="space-y-2.5">
        {list.map((a: { id: string; title: string; message: string; target_role: string; sent_count: number; created_at: string }) => (
          <div key={a.id} className="fc-card p-4">
            <p className="font-bold text-ink">{a.title}</p>
            <p className="text-xs text-muted mt-0.5">{a.message}</p>
            <p className="text-[11px] text-muted mt-1">Sent to {a.sent_count} ({a.target_role}) · {formatDateTime(a.created_at)}</p>
          </div>
        ))}
      </div>
    </div>
  )
}

export const AdminReportsPage: React.FC = () => {
  const reports = [
    { type: 'orders', label: 'Orders & Commission Report (CSV)' },
    { type: 'commissions', label: 'Commission Ledger (CSV)' },
    { type: 'settlements', label: 'Seller Settlements (CSV)' },
    { type: 'listings', label: 'Listings Catalog (CSV)' },
    { type: 'users', label: 'Users & Roles (CSV)' },
    { type: 'complaints', label: 'Complaints Log (CSV)' },
  ]
  const download = async (type: string) => {
    const res = await api.get(`/admin/reports?type=${type}`, { responseType: 'blob' })
    const url = window.URL.createObjectURL(new Blob([res.data]))
    const a = document.createElement('a')
    a.href = url
    a.download = `farmconnect_${type}.csv`
    a.click()
    window.URL.revokeObjectURL(url)
  }
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
      {reports.map((r) => (
        <div key={r.type} className="fc-card p-5 flex flex-col justify-between gap-4">
          <p className="font-bold text-ink">{r.label}</p>
          <button type="button" onClick={() => download(r.type)} className="fc-btn-secondary w-full">
            <Download className="h-4 w-4" /> Download CSV
          </button>
        </div>
      ))}
    </div>
  )
}

export const AdminSettingsPage: React.FC = () => {
  const toast = useToast()
  const { data: settings = [], refetch } = useQuery<Array<{ key: string; value: string; description: string }>>({
    queryKey: ['admin-settings'],
    queryFn: async () => (await api.get('/admin/settings')).data.data,
  })
  const [edits, setEdits] = useState<Record<string, string>>({})

  const save = async () => {
    await api.patch('/admin/settings', { settings: edits })
    toast.success('Platform settings saved and audit-logged.')
    setEdits({})
    refetch()
  }

  return (
    <div className="fc-card p-6 space-y-5 max-w-3xl">
      <div className="rounded-xl bg-amber-50 border border-amber-200 p-3 text-xs text-amber-900">
        API secrets and payment gateway keys are stored strictly in environment variables — never in ordinary database settings.
      </div>
      <div className="space-y-4">
        {settings.map((s) => (
          <div key={s.key} className="grid grid-cols-1 sm:grid-cols-2 gap-2 items-center border-b border-gray-100 pb-3">
            <div>
              <p className="font-mono text-xs font-bold text-ink">{s.key}</p>
              <p className="text-[11px] text-muted">{s.description}</p>
            </div>
            <input
              value={edits[s.key] ?? s.value}
              onChange={(e) => setEdits((p) => ({ ...p, [s.key]: e.target.value }))}
              className="fc-input"
            />
          </div>
        ))}
      </div>
      <button type="button" onClick={save} disabled={!Object.keys(edits).length} className="fc-btn-primary">
        Save Changes
      </button>
    </div>
  )
}

export const AdminAuditLogsPage: React.FC = () => {
  const { data: logs = [], isLoading } = useQuery({
    queryKey: ['admin-audit-logs'],
    queryFn: async () => (await api.get('/admin/audit-logs')).data.data,
  })
  if (isLoading) return <LoadingSkeleton rows={5} />
  return (
    <div className="fc-card overflow-hidden">
      <div tabIndex={0} role="region" aria-label="Audit logs" className="fc-table-wrapper">
        <table className="fc-responsive-table text-sm">
          <thead>
            <tr className="text-left text-xs uppercase tracking-wider text-muted">
              <th className="px-4 py-3 font-semibold">Timestamp</th>
              <th className="px-4 py-3 font-semibold">Actor</th>
              <th className="px-4 py-3 font-semibold">Action</th>
              <th className="px-4 py-3 font-semibold">Resource</th>
              <th className="px-4 py-3 font-semibold">Reason</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {logs.map((a: { id: string; created_at: string; actor_name: string; action: string; resource_type: string; resource_id: string; reason: string }) => (
              <tr key={a.id}>
                <td data-label="Time" className="px-4 py-3 text-xs text-muted whitespace-nowrap">{formatDateTime(a.created_at)}</td>
                <td data-label="Actor" className="px-4 py-3 font-semibold text-xs">{a.actor_name}</td>
                <td data-label="Action" className="px-4 py-3 font-mono text-xs font-bold text-forest">{a.action}</td>
                <td data-label="Resource" className="px-4 py-3 text-xs text-muted">{a.resource_type}</td>
                <td data-label="Reason" className="px-4 py-3 text-xs text-muted max-w-xs truncate">{a.reason || '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
