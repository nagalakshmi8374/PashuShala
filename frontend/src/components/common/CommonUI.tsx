import React from 'react'
import { Link } from 'react-router-dom'
import { AlertCircle, Inbox, Star, ShieldCheck, Loader2 } from 'lucide-react'
import { formatINR, humanizeStatus } from '../../services/api'

const STATUS_STYLE: Record<string, string> = {
  active: 'bg-green-100 text-green-800 border-green-200',
  approved: 'bg-green-100 text-green-800 border-green-200',
  verified: 'bg-green-100 text-green-800 border-green-200',
  verified_mock: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  completed: 'bg-green-100 text-green-800 border-green-200',
  successful: 'bg-green-100 text-green-800 border-green-200',
  settled: 'bg-green-100 text-green-800 border-green-200',
  paid: 'bg-blue-100 text-blue-800 border-blue-200',
  fulfilled: 'bg-blue-100 text-blue-800 border-blue-200',
  processing: 'bg-blue-100 text-blue-800 border-blue-200',
  allocated: 'bg-blue-100 text-blue-800 border-blue-200',
  converted_to_order: 'bg-blue-100 text-blue-800 border-blue-200',
  pending: 'bg-amber-100 text-amber-800 border-amber-200',
  submitted: 'bg-amber-100 text-amber-800 border-amber-200',
  under_review: 'bg-amber-100 text-amber-800 border-amber-200',
  awaiting_payment: 'bg-amber-100 text-amber-800 border-amber-200',
  counter_offered: 'bg-amber-100 text-amber-800 border-amber-200',
  changes_requested: 'bg-amber-100 text-amber-800 border-amber-200',
  reserved: 'bg-amber-100 text-amber-800 border-amber-200',
  open: 'bg-amber-100 text-amber-800 border-amber-200',
  requested: 'bg-amber-100 text-amber-800 border-amber-200',
  refund_pending: 'bg-amber-100 text-amber-800 border-amber-200',
  rejected: 'bg-red-100 text-red-800 border-red-200',
  failed: 'bg-red-100 text-red-800 border-red-200',
  payment_failed: 'bg-red-100 text-red-800 border-red-200',
  cancelled: 'bg-red-100 text-red-800 border-red-200',
  suspended: 'bg-red-100 text-red-800 border-red-200',
  removed: 'bg-red-100 text-red-800 border-red-200',
  flagged: 'bg-red-100 text-red-800 border-red-200',
  disputed: 'bg-red-100 text-red-800 border-red-200',
  refunded: 'bg-purple-100 text-purple-800 border-purple-200',
  partially_refunded: 'bg-purple-100 text-purple-800 border-purple-200',
  draft: 'bg-gray-100 text-gray-700 border-gray-200',
  paused: 'bg-gray-100 text-gray-700 border-gray-200',
  expired: 'bg-gray-100 text-gray-700 border-gray-200',
  sold: 'bg-emerald-50 text-emerald-900 border-emerald-200',
  closed: 'bg-gray-100 text-gray-700 border-gray-200',
  resolved: 'bg-green-100 text-green-800 border-green-200',
  not_eligible: 'bg-gray-100 text-gray-600 border-gray-200',
}

export const StatusBadge: React.FC<{ status?: string | null; className?: string }> = ({ status, className = '' }) => {
  const key = (status || '').toLowerCase()
  const style = STATUS_STYLE[key] || 'bg-gray-100 text-gray-700 border-gray-200'
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap ${style} ${className}`}>
      {humanizeStatus(status)}
    </span>
  )
}

export const VerifiedBadge: React.FC<{ verified?: boolean; label?: string }> = ({ verified, label = 'Verified Seller' }) => {
  if (!verified) return null
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-green-50 border border-green-200 px-2 py-0.5 text-[11px] font-semibold text-forest">
      <ShieldCheck className="h-3.5 w-3.5 text-agri" aria-hidden="true" />
      {label}
    </span>
  )
}

export const EmptyState: React.FC<{
  title: string
  description: string
  action?: React.ReactNode
  icon?: React.ReactNode
}> = ({ title, description, action, icon }) => (
  <div className="fc-card p-10 text-center flex flex-col items-center gap-3">
    <div className="h-12 w-12 rounded-2xl bg-agri-soft text-forest flex items-center justify-center">
      {icon || <Inbox className="h-6 w-6" aria-hidden="true" />}
    </div>
    <h3 className="text-base font-bold text-ink">{title}</h3>
    <p className="text-sm text-muted max-w-md">{description}</p>
    {action && <div className="mt-2">{action}</div>}
  </div>
)

export const ErrorState: React.FC<{ message?: string; onRetry?: () => void }> = ({
  message = 'Unable to load data right now.',
  onRetry,
}) => (
  <div className="rounded-2xl border border-red-200 bg-red-50 p-6 text-center flex flex-col items-center gap-2.5">
    <AlertCircle className="h-7 w-7 text-red-600" aria-hidden="true" />
    <p className="text-sm font-medium text-red-900">{message}</p>
    {onRetry && (
      <button type="button" onClick={onRetry} className="fc-btn-secondary mt-1">
        Retry
      </button>
    )}
  </div>
)

export const LoadingSkeleton: React.FC<{ rows?: number; cardGrid?: boolean }> = ({ rows = 4, cardGrid = false }) => {
  if (cardGrid) {
    return (
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
        {Array.from({ length: rows }).map((_, i) => (
          <div key={i} className="fc-card overflow-hidden animate-pulse">
            <div className="h-48 bg-gray-200" />
            <div className="p-4 space-y-2.5">
              <div className="h-4 w-3/4 bg-gray-200 rounded" />
              <div className="h-3 w-1/2 bg-gray-200 rounded" />
              <div className="h-6 w-1/3 bg-gray-200 rounded mt-2" />
            </div>
          </div>
        ))}
      </div>
    )
  }
  return (
    <div className="space-y-3 animate-pulse">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="h-14 rounded-xl bg-gray-200/80" />
      ))}
    </div>
  )
}

export const PageLoader: React.FC = () => (
  <div className="min-h-[50vh] flex items-center justify-center gap-2 text-forest font-semibold">
    <Loader2 className="h-5 w-5 animate-spin" aria-hidden="true" />
    <span>Loading FarmConnect...</span>
  </div>
)

export const StatCard: React.FC<{
  label: string
  value: string | number
  subtitle?: string
  icon?: React.ReactNode
  accent?: 'green' | 'amber' | 'blue' | 'earth'
  to?: string
}> = ({ label, value, subtitle, icon, accent = 'green', to }) => {
  const accentMap = {
    green: 'bg-green-50 text-forest',
    amber: 'bg-amber-50 text-amber-800',
    blue: 'bg-blue-50 text-blue-800',
    earth: 'bg-orange-50 text-earth',
  }
  const content = (
    <>
      <div className="min-w-0">
        <p className="text-xs font-semibold uppercase tracking-wide text-muted">{label}</p>
        <p className="mt-1.5 text-2xl font-extrabold text-ink tracking-tight truncate">{value}</p>
        {subtitle && <p className="mt-1 text-xs text-muted">{subtitle}</p>}
      </div>
      {icon && (
        <div className={`h-11 w-11 rounded-xl flex items-center justify-center shrink-0 ${accentMap[accent]}`}>
          {icon}
        </div>
      )}
    </>
  )
  if (to) {
    return (
      <Link
        to={to}
        className="fc-card p-5 flex items-start justify-between gap-3 hover:border-agri/50 hover:shadow-soft transition cursor-pointer focus-visible:outline-forest"
      >
        {content}
      </Link>
    )
  }
  return <div className="fc-card p-5 flex items-start justify-between gap-3">{content}</div>
}

export const CommissionPreviewCard: React.FC<{ price: number | string; deliveryFee?: number | string }> = ({
  price,
  deliveryFee = 0,
}) => {
  const p = Math.max(0, Number(price) || 0)
  const d = Math.max(0, Number(deliveryFee) || 0)
  return (
    <div className="rounded-xl border border-agri/30 bg-green-50/70 p-4 text-sm space-y-2">
      <div className="flex justify-between">
        <span className="text-muted">Animal Selling Price</span>
        <span className="font-semibold text-ink">{formatINR(p)}</span>
      </div>
      <div className="flex justify-between border-t border-green-200 pt-2">
        <span className="font-bold text-forest">Seller Payout</span>
        <span className="font-extrabold text-forest">{formatINR(p)}</span>
      </div>
      {d > 0 && (
        <div className="flex justify-between text-xs text-muted pt-1 border-t border-dashed border-green-200">
          <span>Separate Delivery Fee</span>
          <span>+ {formatINR(d)}</span>
        </div>
      )}
    </div>
  )
}

export const RatingStars: React.FC<{ rating: number; size?: 'sm' | 'md' }> = ({ rating, size = 'sm' }) => {
  const cls = size === 'sm' ? 'h-3.5 w-3.5' : 'h-5 w-5'
  return (
    <span className="inline-flex items-center gap-0.5" aria-label={`${rating} out of 5 stars`}>
      {[1, 2, 3, 4, 5].map((n) => (
        <Star
          key={n}
          className={`${cls} ${n <= Math.round(rating) ? 'fill-harvest text-harvest' : 'text-gray-300'}`}
          aria-hidden="true"
        />
      ))}
    </span>
  )
}

export const DevModeBanner: React.FC<{ text?: string }> = ({
  text = 'DEVELOPMENT / TEST PAYMENT MODE — Payments & OTP use local mock providers. Real Cashfree Easy Split / Razorpay Route credentials are required before production launch.',
}) => (
  <div className="bg-amber-50 border-b border-amber-200 px-4 py-1.5 text-center text-xs font-medium text-amber-900">
    {text}
  </div>
)
