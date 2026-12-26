import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api, formatDate, getApiError } from '../../services/api'
import { Review } from '../../types'
import { useToast } from '../../context/ToastContext'
import { EmptyState, LoadingSkeleton, RatingStars, StatusBadge } from '../../components/common/CommonUI'

export const ReviewsPage: React.FC = () => {
  const toast = useToast()
  const [replyFor, setReplyFor] = useState<string | null>(null)
  const [replyText, setReplyText] = useState('')

  const { data, isLoading, refetch } = useQuery<{ written: Review[]; received: Review[] }>({
    queryKey: ['my-reviews'],
    queryFn: async () => (await api.get('/reviews/mine')).data.data,
  })

  const sendReply = async (reviewId: string) => {
    try {
      await api.post(`/reviews/${reviewId}/respond`, { body: replyText })
      toast.success('Response posted!')
      setReplyFor(null); setReplyText('')
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  if (isLoading) return <LoadingSkeleton rows={4} />
  const written = data?.written || []
  const received = data?.received || []

  if (!written.length && !received.length) {
    return <EmptyState title="No reviews yet" description="Reviews appear after completing eligible marketplace transactions." />
  }

  return (
    <div className="space-y-8">
      <section className="space-y-3">
        <h2 className="text-lg font-bold text-ink">Reviews Received ({received.length})</h2>
        {received.length === 0 ? (
          <p className="text-sm text-muted">No reviews received yet.</p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {received.map((r) => (
              <div key={r.id} className="fc-card p-5 space-y-2.5">
                <div className="flex items-center justify-between">
                  <RatingStars rating={r.rating} />
                  <StatusBadge status={r.status} />
                </div>
                <p className="text-sm text-ink">{r.comment}</p>
                <p className="text-xs text-muted">By {r.reviewer_name} · {r.order_number} · {formatDate(r.created_at)}</p>
                {r.responses?.map((resp) => (
                  <div key={resp.id} className="rounded-xl bg-green-50 p-3 text-xs text-forest">
                    <strong>Your reply:</strong> {resp.body}
                  </div>
                ))}
                {replyFor === r.id ? (
                  <div className="flex gap-2 pt-2">
                    <input value={replyText} onChange={(e) => setReplyText(e.target.value)} placeholder="Write a polite reply..." className="fc-input" />
                    <button type="button" onClick={() => sendReply(r.id)} className="fc-btn-primary shrink-0">Post</button>
                  </div>
                ) : (
                  <button type="button" onClick={() => setReplyFor(r.id)} className="text-xs font-semibold text-forest hover:underline">
                    Reply to review
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="space-y-3">
        <h2 className="text-lg font-bold text-ink">Reviews You Wrote ({written.length})</h2>
        {written.length === 0 ? (
          <p className="text-sm text-muted">You haven’t written any reviews yet.</p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {written.map((r) => (
              <div key={r.id} className="fc-card p-5 space-y-2">
                <div className="flex items-center justify-between">
                  <RatingStars rating={r.rating} />
                  <span className="text-xs text-muted">{formatDate(r.created_at)}</span>
                </div>
                <p className="text-sm text-ink">{r.comment}</p>
                <p className="text-xs text-muted">For {r.target_user_name} · {r.listing_title || r.order_number}</p>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
