import React, { useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { Send, Flag, MessageSquare, ShieldAlert } from 'lucide-react'
import { api, formatDateTime, getApiError } from '../../services/api'
import { Conversation, Message } from '../../types'
import { useAuth } from '../../context/AuthContext'
import { useToast } from '../../context/ToastContext'
import { EmptyState, LoadingSkeleton } from '../../components/common/CommonUI'

export const MessagesPage: React.FC<{ role: 'buyer' | 'seller' }> = ({ role }) => {
  const { id } = useParams<{ id?: string }>()
  const { user } = useAuth()
  const toast = useToast()
  const [body, setBody] = useState('')
  const [sending, setSending] = useState(false)

  const { data: convs = [], isLoading: convsLoading, refetch: refetchConvs } = useQuery<Conversation[]>({
    queryKey: ['conversations'],
    queryFn: async () => (await api.get('/conversations')).data.data,
    refetchInterval: 10000,
  })

  const activeId = id || convs[0]?.id

  const { data: thread, refetch: refetchThread } = useQuery<{ conversation: Conversation; messages: Message[] }>({
    queryKey: ['conversation-messages', activeId],
    queryFn: async () => (await api.get(`/conversations/${activeId}/messages`)).data.data,
    enabled: Boolean(activeId),
    refetchInterval: 8000,
  })

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!activeId || !body.trim()) return
    setSending(true)
    try {
      await api.post(`/conversations/${activeId}/messages`, { body: body.trim() })
      setBody('')
      refetchThread()
      refetchConvs()
    } catch (err) {
      toast.error(getApiError(err))
    } finally {
      setSending(false)
    }
  }

  const reportMsg = async (msgId: string) => {
    try {
      await api.post(`/messages/${msgId}/report`, { reason: 'Reported inappropriate message' })
      toast.success('Message reported for moderation.')
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  const toggleBlock = async () => {
    if (!activeId) return
    try {
      await api.post(`/conversations/${activeId}/block`)
      toast.info('Conversation block status updated.')
      refetchThread()
      refetchConvs()
    } catch (err) {
      toast.error(getApiError(err))
    }
  }

  if (convsLoading) return <LoadingSkeleton rows={4} />
  if (!convs.length) {
    return (
      <EmptyState
        title="No conversations yet"
        description="Contact a seller from any animal listing page to start chatting safely inside FarmConnect."
        icon={<MessageSquare className="h-6 w-6" />}
        action={role === 'buyer' ? <Link to="/marketplace" className="fc-btn-primary">Explore Animals</Link> : undefined}
      />
    )
  }

  return (
    <div className="fc-card overflow-hidden grid grid-cols-1 md:grid-cols-12 min-h-[540px]">
      {/* List */}
      <div className="md:col-span-4 border-r border-gray-200 overflow-y-auto max-h-[600px]">
        <div className="p-4 border-b border-gray-100 font-bold text-ink text-sm">Conversations ({convs.length})</div>
        <div className="divide-y divide-gray-100">
          {convs.map((c) => {
            const other = c.participants[0]
            const isSelected = c.id === activeId
            return (
              <Link
                key={c.id}
                to={`/${role}/messages/${c.id}`}
                className={`block p-4 transition ${isSelected ? 'bg-agri-soft/60 border-l-4 border-forest' : 'hover:bg-gray-50'}`}
              >
                <div className="flex items-center justify-between gap-2">
                  <p className="text-sm font-bold text-ink truncate">{other?.farm_name || other?.full_name || 'User'}</p>
                  {c.unread_count > 0 && (
                    <span className="rounded-full bg-forest text-white text-[10px] font-bold px-2 py-0.5">{c.unread_count}</span>
                  )}
                </div>
                {c.listing_title && <p className="text-[11px] font-semibold text-agri-medium truncate">{c.listing_title}</p>}
                {c.last_message && <p className="text-xs text-muted truncate mt-1">{c.last_message.body}</p>}
              </Link>
            )
          })}
        </div>
      </div>

      {/* Thread */}
      <div className="md:col-span-8 flex flex-col max-h-[600px]">
        {thread ? (
          <>
            <div className="p-4 border-b border-gray-100 flex items-center justify-between gap-3 bg-cream/60">
              <div>
                <p className="text-sm font-bold text-ink">
                  {thread.conversation.participants[0]?.farm_name || thread.conversation.participants[0]?.full_name}
                </p>
                {thread.conversation.listing_title && (
                  <Link to={`/listing/${thread.conversation.listing_id}`} className="text-xs text-forest hover:underline">
                    Listing: {thread.conversation.listing_title}
                  </Link>
                )}
              </div>
              <button type="button" onClick={toggleBlock} className="text-xs font-semibold text-muted hover:text-red-700 inline-flex items-center gap-1">
                <ShieldAlert className="h-3.5 w-3.5" /> {thread.conversation.is_blocked ? 'Unblock' : 'Block'}
              </button>
            </div>

            <div className="flex-1 overflow-y-auto p-4 space-y-3 bg-canvas">
              {thread.messages.map((m) => {
                const mine = m.sender_id === user?.id
                return (
                  <div key={m.id} className={`flex flex-col ${mine ? 'items-end' : 'items-start'}`}>
                    <div
                      className={`max-w-[78%] rounded-2xl px-4 py-2.5 text-sm shadow-sm ${
                        mine ? 'bg-forest text-white rounded-br-sm' : 'bg-white text-ink border border-gray-200 rounded-bl-sm'
                      }`}
                    >
                      <p className="whitespace-pre-wrap">{m.body}</p>
                    </div>
                    <div className="flex items-center gap-2 mt-1 text-[10px] text-muted px-1">
                      <span>{formatDateTime(m.created_at)}</span>
                      {!mine && (
                        <button type="button" onClick={() => reportMsg(m.id)} className="hover:text-red-600 inline-flex items-center gap-0.5">
                          <Flag className="h-2.5 w-2.5" /> Report
                        </button>
                      )}
                    </div>
                  </div>
                )
              })}
            </div>

            <form onSubmit={handleSend} className="p-3 border-t border-gray-200 bg-white flex gap-2">
              <label htmlFor="msg-input" className="sr-only">Write a message</label>
              <input
                id="msg-input"
                type="text"
                value={body}
                onChange={(e) => setBody(e.target.value)}
                onKeyDown={(e) => {
                  if (e.nativeEvent.isComposing) return
                }}
                placeholder="Type your message..."
                className="fc-input"
                disabled={thread.conversation.is_blocked}
              />
              <button type="submit" disabled={sending || !body.trim() || thread.conversation.is_blocked} className="fc-btn-primary shrink-0">
                <Send className="h-4 w-4" /> Send
              </button>
            </form>
          </>
        ) : (
          <div className="p-10 text-center text-sm text-muted">Select a conversation to view messages.</div>
        )}
      </div>
    </div>
  )
}
