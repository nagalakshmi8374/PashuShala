import React, { useState } from 'react'
import { Link, useNavigate, useLocation } from 'react-router-dom'
import { KeyRound, Smartphone, Mail, Eye, EyeOff, Info } from 'lucide-react'
import { api, getApiError } from '../../services/api'
import { useAuth } from '../../context/AuthContext'
import { useToast } from '../../context/ToastContext'
import { Logo } from '../../components/common/Logo'

export const LoginPage: React.FC = () => {
  const { setSession } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()
  const location = useLocation()
  const [mode, setMode] = useState<'password' | 'otp' | 'email'>('password')

  // Password login
  const [identifier, setIdentifier] = useState('')
  const [password, setPassword] = useState('')
  const [showPw, setShowPw] = useState(false)

  // OTP login (single accessible input per Modern Web Guidance)
  const [mobile, setMobile] = useState('')
  const [otpSent, setOtpSent] = useState(false)
  const [otp, setOtp] = useState('')
  const [testMobileOtp, setTestMobileOtp] = useState<string | null>(null)

  // Email verification login
  const [email, setEmail] = useState('')
  const [emailOtpSent, setEmailOtpSent] = useState(false)
  const [emailOtp, setEmailOtp] = useState('')
  const [testEmailOtp, setTestEmailOtp] = useState<string | null>(null)

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const redirectForRole = (role: string) => {
    const from = (location.state as { from?: string } | null)?.from
    if (from) return from
    if (role === 'admin' || role === 'super_admin') return '/admin'
    if (role === 'seller') return '/seller'
    return '/buyer'
  }

  const handlePasswordLogin = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const res = await api.post('/auth/login', { identifier, password })
      const { token, user, active_role } = res.data.data
      setSession(token, user, active_role)
      toast.success(`Welcome back, ${user.full_name}!`)
      navigate(redirectForRole(active_role))
    } catch (err) {
      setError(getApiError(err))
    } finally {
      setLoading(false)
    }
  }

  const handleRequestOtp = async () => {
    setError('')
    setLoading(true)
    try {
      const res = await api.post('/auth/request-otp', { mobile, purpose: 'login' })
      const devOtp = res.data.data?.dev_otp || null
      setOtpSent(true)
      setOtp('')
      setTestMobileOtp(devOtp)
      toast.success(devOtp ? 'Test OTP generated.' : 'OTP sent to your registered mobile number.')
    } catch (err) {
      setError(getApiError(err))
    } finally {
      setLoading(false)
    }
  }

  const handleVerifyOtp = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const res = await api.post('/auth/verify-otp', { mobile, otp })
      const { token, user, active_role } = res.data.data
      setSession(token, user, active_role)
      toast.success('Mobile OTP verified!')
      navigate(redirectForRole(active_role))
    } catch (err) {
      setError(getApiError(err))
    } finally {
      setLoading(false)
    }
  }

  const handleRequestEmailOtp = async () => {
    setError('')
    setLoading(true)
    try {
      const res = await api.post('/auth/request-email-otp', { email })
      const devOtp = res.data.data?.dev_otp || null
      setEmailOtpSent(true)
      setEmailOtp('')
      setTestEmailOtp(devOtp)
      toast.success(devOtp ? 'Test verification code generated.' : 'Verification code sent to your registered email address.')
    } catch (err) {
      setError(getApiError(err))
    } finally {
      setLoading(false)
    }
  }

  const handleVerifyEmailOtp = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const res = await api.post('/auth/verify-email-otp', { email, otp: emailOtp })
      const { token, user, active_role } = res.data.data
      setSession(token, user, active_role)
      toast.success('Email verified successfully!')
      navigate(redirectForRole(active_role))
    } catch (err) {
      setError(getApiError(err))
    } finally {
      setLoading(false)
    }
  }

  const quickFill = (email: string) => {
    setMode('password')
    setIdentifier(email)
    setPassword('FarmConnect@2026')
    setError('')
  }

  return (
    <div className="min-h-[82vh] flex items-center justify-center px-4 py-12">
      <div className="w-full max-w-md space-y-6">
        <div className="text-center space-y-2">
          <div className="flex justify-center"><Logo /></div>
          <h1 className="text-2xl font-extrabold text-ink pt-2">Sign in to FarmConnect</h1>
          <p className="text-sm text-muted">Access your buyer, seller, or admin dashboard.</p>
        </div>

        <div className="fc-card p-6 sm:p-7 space-y-5">
          {/* Method Tabs */}
          <div className="grid grid-cols-3 rounded-xl bg-gray-100 p-1 gap-1" role="tablist">
            <button
              type="button"
              role="tab"
              aria-selected={mode === 'password'}
              onClick={() => { setMode('password'); setError('') }}
              className={`rounded-lg py-2 text-xs sm:text-sm font-semibold inline-flex items-center justify-center gap-1.5 transition ${
                mode === 'password' ? 'bg-white text-forest shadow-sm' : 'text-muted hover:text-ink'
              }`}
            >
              <KeyRound className="h-4 w-4 shrink-0" /> Password
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={mode === 'otp'}
              onClick={() => { setMode('otp'); setError('') }}
              className={`rounded-lg py-2 text-xs sm:text-sm font-semibold inline-flex items-center justify-center gap-1.5 transition ${
                mode === 'otp' ? 'bg-white text-forest shadow-sm' : 'text-muted hover:text-ink'
              }`}
            >
              <Smartphone className="h-4 w-4 shrink-0" /> OTP
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={mode === 'email'}
              onClick={() => { setMode('email'); setError('') }}
              className={`rounded-lg py-2 text-xs sm:text-sm font-semibold inline-flex items-center justify-center gap-1.5 transition ${
                mode === 'email' ? 'bg-white text-forest shadow-sm' : 'text-muted hover:text-ink'
              }`}
            >
              <Mail className="h-4 w-4 shrink-0" /> Email
            </button>
          </div>

          {error && (
            <div role="alert" className="rounded-xl bg-red-50 border border-red-200 px-3.5 py-2.5 text-xs font-medium text-red-800">
              {error}
            </div>
          )}

          {mode === 'password' ? (
            <form onSubmit={handlePasswordLogin} className="space-y-4">
              <div>
                <label htmlFor="login-id" className="fc-label">Email or 10-digit Mobile</label>
                <input
                  id="login-id"
                  name="identifier"
                  type="text"
                  autoComplete="username"
                  autoCapitalize="none"
                  spellCheck={false}
                  required
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  placeholder="buyer@farmconnect.demo or 9876543210"
                  className="fc-input"
                />
              </div>

              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <label htmlFor="login-pw" className="text-sm font-semibold text-ink">Password</label>
                  <Link to="/forgot-password" className="text-xs font-semibold text-forest hover:underline">
                    Forgot password?
                  </Link>
                </div>
                <div className="relative">
                  <input
                    id="login-pw"
                    name="password"
                    type={showPw ? 'text' : 'password'}
                    autoComplete="current-password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="fc-input pr-11"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPw((v) => !v)}
                    aria-pressed={showPw}
                    aria-label={showPw ? 'Hide password' : 'Show password'}
                    className="absolute right-2.5 top-2.5 p-1 text-muted hover:text-ink"
                  >
                    {showPw ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              <button type="submit" disabled={loading} className="fc-btn-primary w-full py-3">
                {loading ? 'Signing in...' : 'Sign In'}
              </button>
            </form>
          ) : mode === 'otp' ? (
            <form onSubmit={handleVerifyOtp} className="space-y-4">
              <div>
                <label htmlFor="otp-mobile" className="fc-label">Registered Mobile Number</label>
                <div className="flex gap-2">
                  <input
                    id="otp-mobile"
                    type="tel"
                    inputMode="numeric"
                    autoComplete="tel"
                    required
                    value={mobile}
                    onChange={(e) => {
                      setMobile(e.target.value)
                      if (otpSent) {
                        setOtpSent(false)
                        setOtp('')
                        setTestMobileOtp(null)
                      }
                    }}
                    placeholder="9876543210"
                    className="fc-input"
                  />
                  <button type="button" onClick={handleRequestOtp} disabled={loading || mobile.length < 10} className="fc-btn-secondary shrink-0">
                    {otpSent ? 'Resend' : 'Send OTP'}
                  </button>
                </div>
              </div>

              {testMobileOtp && (
                <div className="rounded-xl bg-amber-50 border border-amber-200 p-3 text-xs text-amber-900">
                  <strong>TEST SMS OTP:</strong> Your testing code is <code className="font-mono font-bold text-sm">{testMobileOtp}</code>
                </div>
              )}

              {otpSent && (
                <div>
                  <label htmlFor="otp-code" className="fc-label">6-Digit OTP</label>
                  <input
                    id="otp-code"
                    type="text"
                    inputMode="numeric"
                    autoComplete="one-time-code"
                    maxLength={6}
                    pattern="\d{6}"
                    required
                    value={otp}
                    onChange={(e) => setOtp(e.target.value.replace(/\D/g, ''))}
                    placeholder="Enter 6-digit code"
                    className="fc-input tracking-widest font-mono text-center text-lg"
                  />
                </div>
              )}

              {otpSent && (
                <button type="submit" disabled={loading || otp.length !== 6} className="fc-btn-primary w-full py-3">
                  {loading ? 'Verifying...' : 'Verify & Sign In'}
                </button>
              )}
            </form>
          ) : (
            <form onSubmit={handleVerifyEmailOtp} className="space-y-4">
              <div>
                <label htmlFor="otp-email" className="fc-label">Registered Email Address</label>
                <div className="flex gap-2">
                  <input
                    id="otp-email"
                    type="email"
                    autoComplete="email"
                    autoCapitalize="none"
                    spellCheck={false}
                    required
                    value={email}
                    onChange={(e) => {
                      setEmail(e.target.value)
                      if (emailOtpSent) {
                        setEmailOtpSent(false)
                        setEmailOtp('')
                        setTestEmailOtp(null)
                      }
                    }}
                    placeholder="you@example.com"
                    className="fc-input"
                  />
                  <button
                    type="button"
                    onClick={handleRequestEmailOtp}
                    disabled={loading || !email.includes('@')}
                    className="fc-btn-secondary shrink-0"
                  >
                    {emailOtpSent ? 'Resend' : 'Send Code'}
                  </button>
                </div>
              </div>

              {testEmailOtp && (
                <div className="rounded-xl bg-amber-50 border border-amber-200 p-3 text-xs text-amber-900">
                  <strong>TEST EMAIL CODE:</strong> Your testing code is <code className="font-mono font-bold text-sm">{testEmailOtp}</code>
                </div>
              )}

              {emailOtpSent && (
                <div>
                  <label htmlFor="email-otp-code" className="fc-label">6-Digit Verification Code</label>
                  <input
                    id="email-otp-code"
                    type="text"
                    inputMode="numeric"
                    autoComplete="one-time-code"
                    maxLength={6}
                    pattern="\d{6}"
                    required
                    value={emailOtp}
                    onChange={(e) => setEmailOtp(e.target.value.replace(/\D/g, ''))}
                    placeholder="Enter 6-digit code from email"
                    className="fc-input tracking-widest font-mono text-center text-lg"
                  />
                </div>
              )}

              {emailOtpSent && (
                <button type="submit" disabled={loading || emailOtp.length !== 6} className="fc-btn-primary w-full py-3">
                  {loading ? 'Verifying...' : 'Verify & Sign In'}
                </button>
              )}
            </form>
          )}

          {/* Development Quick-fill helper */}
          <div className="pt-4 border-t border-gray-100 space-y-2">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-muted flex items-center gap-1">
              <Info className="h-3.5 w-3.5 text-amber-600" /> Development Demo Accounts
            </p>
            <div className="grid grid-cols-2 gap-2">
              <button type="button" onClick={() => quickFill('buyer@farmconnect.demo')} className="text-xs rounded-lg border border-gray-200 py-1.5 px-2 hover:bg-green-50 font-medium text-ink">
                Buyer Demo
              </button>
              <button type="button" onClick={() => quickFill('seller@farmconnect.demo')} className="text-xs rounded-lg border border-gray-200 py-1.5 px-2 hover:bg-green-50 font-medium text-ink">
                Seller Demo
              </button>
              <button type="button" onClick={() => quickFill('dual@farmconnect.demo')} className="text-xs rounded-lg border border-gray-200 py-1.5 px-2 hover:bg-green-50 font-medium text-ink">
                Dual-Role Demo
              </button>
              <button type="button" onClick={() => quickFill('admin@farmconnect.demo')} className="text-xs rounded-lg border border-amber-200 bg-amber-50/70 py-1.5 px-2 hover:bg-amber-100 font-semibold text-amber-900">
                Admin Demo
              </button>
            </div>
          </div>
        </div>

        <p className="text-center text-sm text-muted">
          New to FarmConnect?{' '}
          <Link to="/register" className="font-bold text-forest hover:underline">Create an account</Link>
        </p>
      </div>
    </div>
  )
}
