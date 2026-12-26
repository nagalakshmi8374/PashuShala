import React from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { Bell, CheckCheck } from 'lucide-react'
import { api, formatDateTime, getApiError } from '../../services/api'
import { AppNotification } from '../../types'
import { useToast } from '../../context/ToastContext'
import { EmptyState, LoadingSkeleton } from '../../components/common/CommonUI'

export const NotificationsPage: React.FC = () => {
  const toast = useToast()
  const { data, isLoading, refetch } = useQuery({
    queryKey: ['notifications-list'],
    queryFn: async () => (await api.get('/notifications')).data,
  })

  const items: AppNotification[] = data?.data || []

  const markRead = async (id: string) => {
    try {
      await api.patch(`/notifications/${id}/read`)
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  const markAll = async () => {
    try {
      await api.post('/notifications/read-all')
      toast.success('All notifications marked as read.')
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  if (isLoading) return <LoadingSkeleton rows={5} />

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <p className="text-sm text-muted">{data?.metadata?.unread_count || 0} unread notification(s)</p>
        {items.length > 0 && (
          <button type="button" onClick={markAll} className="fc-btn-secondary">
            <CheckCheck className="h-4 w-4" /> Mark All Read
          </button>
        )}
      </div>

      {!items.length ? (
        <EmptyState title="No notifications yet" description="Updates about your listings, requests, orders, and settlements will appear here." icon={<Bell className="h-6 w-6" />} />
      ) : (
        <div className="space-y-2.5">
          {items.map((n) => (
            <div
              key={n.id}
              className={`fc-card p-4 flex items-start justify-between gap-4 transition ${
                !n.is_read ? 'border-l-4 border-agri bg-green-50/40' : ''
              }`}
            >
              <div className="space-y-1 min-w-0">
                <p className="text-sm font-bold text-ink">{n.title}</p>
                <p className="text-sm text-muted">{n.message}</p>
                <div className="flex items-center gap-3 text-[11px] text-muted">
                  <span>{formatDateTime(n.created_at)}</span>
                  {n.link && <Link to={n.link} className="font-semibold text-forest hover:underline">View →</Link>}
                </div>
              </div>
              {!n.is_read && (
                <button type="button" onClick={() => markRead(n.id)} className="text-xs font-semibold text-forest hover:underline shrink-0">
                  Mark read
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
