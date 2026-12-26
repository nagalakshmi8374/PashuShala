import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Plus } from 'lucide-react'
import { api, formatDateTime, getApiError } from '../../services/api'
import { Complaint } from '../../types'
import { useToast } from '../../context/ToastContext'
import { EmptyState, LoadingSkeleton, StatusBadge } from '../../components/common/CommonUI'
import { ModalDialog } from '../../components/common/ModalDialog'

export const ComplaintsPage: React.FC = () => {
  const toast = useToast()
  const [open, setOpen] = useState(false)
  const [category, setCategory] = useState('incorrect_listing')
  const [subject, setSubject] = useState('')
  const [description, setDescription] = useState('')
  const [busy, setBusy] = useState(false)

  const { data: items = [], isLoading, refetch } = useQuery<Complaint[]>({
    queryKey: ['my-complaints'],
    queryFn: async () => (await api.get('/complaints')).data.data,
  })

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setBusy(true)
    try {
      await api.post('/complaints', { category, subject, description })
      toast.success('Complaint ticket registered.')
      setOpen(false); setSubject(''); setDescription('')
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    } finally {
      setBusy(false)
    }
  }

  if (isLoading) return <LoadingSkeleton rows={4} />

  return (
    <div className="space-y-5">
      <div className="flex justify-between items-center">
        <p className="text-sm text-muted">Track disputes, listing issues, payment questions, or animal welfare concerns.</p>
        <button type="button" onClick={() => setOpen(true)} className="fc-btn-primary">
          <Plus className="h-4 w-4" /> Raise Complaint
        </button>
      </div>

      {!items.length ? (
        <EmptyState title="No complaints filed" description="Need help with an order, seller, or listing? Raise a support complaint anytime." />
      ) : (
        <div className="space-y-3">
          {items.map((c) => (
            <div key={c.id} className="fc-card p-5 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="text-xs font-mono font-bold text-muted">{c.ticket_number}</span>
                  <h3 className="text-base font-bold text-ink">{c.subject}</h3>
                </div>
                <div className="flex gap-2">
                  <StatusBadge status={c.priority} />
                  <StatusBadge status={c.status} />
                </div>
              </div>
              <p className="text-sm text-muted">{c.description}</p>
              {c.admin_response && (
                <div className="rounded-xl bg-green-50 border border-green-200 p-3 text-xs text-forest">
                  <strong>Admin Response:</strong> {c.admin_response}
                </div>
              )}
              <p className="text-[11px] text-muted">{formatDateTime(c.created_at)}</p>
            </div>
          ))}
        </div>
      )}

      <ModalDialog open={open} onClose={() => setOpen(false)} title="Submit a Complaint">
        <form onSubmit={submit} className="space-y-4">
          <div>
            <label htmlFor="cmp-cat" className="fc-label">Category</label>
            <select id="cmp-cat" value={category} onChange={(e) => setCategory(e.target.value)} className="fc-input">
              <option value="incorrect_listing">Incorrect listing information</option>
              <option value="seller_behavior">Seller behavior</option>
              <option value="payment">Payment issue</option>
              <option value="delivery">Delivery / collection</option>
              <option value="cancellation">Cancellation / refund</option>
              <option value="animal_welfare">Animal welfare concern</option>
              <option value="fraud">Fraud suspicion</option>
              <option value="other">Other</option>
            </select>
          </div>
          <div><label htmlFor="cmp-sub" className="fc-label">Subject</label><input id="cmp-sub" required value={subject} onChange={(e) => setSubject(e.target.value)} className="fc-input" /></div>
          <div><label htmlFor="cmp-desc" className="fc-label">Description</label><textarea id="cmp-desc" required minLength={10} rows={4} value={description} onChange={(e) => setDescription(e.target.value)} className="fc-input" /></div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setOpen(false)} className="fc-btn-secondary">Cancel</button>
            <button type="submit" disabled={busy} className="fc-btn-primary">Submit Ticket</button>
          </div>
        </form>
      </ModalDialog>
    </div>
  )
}
