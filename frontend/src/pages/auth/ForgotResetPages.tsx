import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, getApiError } from '../../services/api'
import { useToast } from '../../context/ToastContext'

export const ForgotPasswordPage: React.FC = () => {
  const toast = useToast()
  const [email, setEmail] = useState('')
  const [devToken, setDevToken] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    try {
      const res = await api.post('/auth/forgot-password', { email })
      setDevToken(res.data.data?.dev_reset_token || null)
      toast.success('Reset instructions prepared.')
    } catch (err) {
      toast.error(getApiError(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-[70vh] flex items-center justify-center px-4 py-12">
      <form onSubmit={handleSubmit} className="fc-card p-7 max-w-md w-full space-y-4">
        <h1 className="text-xl font-extrabold text-ink">Forgot Password</h1>
        <p className="text-sm text-muted">Enter your registered email to receive password reset instructions.</p>
        <div>
          <label htmlFor="fp-email" className="fc-label">Email Address</label>
          <input id="fp-email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="fc-input" />
        </div>
        {devToken && (
          <div className="rounded-xl bg-amber-50 border border-amber-200 p-3 text-xs text-amber-900 break-all">
            <strong>DEV MOCK TOKEN:</strong> {devToken}
            <Link to={`/reset-password?token=${encodeURIComponent(devToken)}`} className="block font-bold underline mt-1">
              Proceed to Reset Password →
            </Link>
          </div>
        )}
        <button type="submit" disabled={loading} className="fc-btn-primary w-full">
          {loading ? 'Sending...' : 'Send Reset Token'}
        </button>
        <Link to="/login" className="block text-center text-xs font-semibold text-forest hover:underline">Back to Login</Link>
      </form>
    </div>
  )
}

export const ResetPasswordPage: React.FC = () => {
  const toast = useToast()
  const navigate = useNavigate()
  const params = new URLSearchParams(window.location.search)
  const [token, setToken] = useState(params.get('token') || '')
  const [newPassword, setNewPassword] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    try {
      await api.post('/auth/reset-password', { token, new_password: newPassword })
      toast.success('Password reset! Please sign in.')
      navigate('/login')
    } catch (err) {
      toast.error(getApiError(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-[70vh] flex items-center justify-center px-4 py-12">
      <form onSubmit={handleSubmit} className="fc-card p-7 max-w-md w-full space-y-4">
        <h1 className="text-xl font-extrabold text-ink">Reset Password</h1>
        <div>
          <label htmlFor="rp-tok" className="fc-label">Reset Token</label>
          <input id="rp-tok" required value={token} onChange={(e) => setToken(e.target.value)} className="fc-input" />
        </div>
        <div>
          <label htmlFor="rp-pw" className="fc-label">New Password (min 8 characters)</label>
          <input id="rp-pw" type="password" minLength={8} required value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className="fc-input" />
        </div>
        <button type="submit" disabled={loading} className="fc-btn-primary w-full">
          {loading ? 'Updating...' : 'Update Password'}
        </button>
      </form>
    </div>
  )
}
