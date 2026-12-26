import React, { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api, getApiError } from '../../services/api'
import { useAuth } from '../../context/AuthContext'
import { useToast } from '../../context/ToastContext'
import { Logo } from '../../components/common/Logo'

export const RegisterPage: React.FC = () => {
  const [params] = useSearchParams()
  const { setSession } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()

  const [fullName, setFullName] = useState('')
  const [mobile, setMobile] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState(params.get('role') || 'buyer')
  const [farmName, setFarmName] = useState('')
  const [state, setState] = useState('Telangana')
  const [district, setDistrict] = useState('')
  const [city, setCity] = useState('')
  const [terms, setTerms] = useState(false)
  const [privacy, setPrivacy] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const res = await api.post('/auth/register', {
        full_name: fullName,
        mobile,
        email: email || undefined,
        password: password || undefined,
        role,
        farm_name: farmName || undefined,
        state,
        district,
        city,
        terms_accepted: terms,
        privacy_accepted: privacy,
      })
      const { token, user, active_role, dev_otp } = res.data.data
      setSession(token, user, active_role)
      toast.success(
        dev_otp
          ? `Account created! (Dev mock OTP: ${dev_otp})`
          : 'Account created! Welcome to FarmConnect.'
      )
      navigate(active_role === 'seller' ? '/seller' : '/buyer')
    } catch (err) {
      setError(getApiError(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-[82vh] flex items-center justify-center px-4 py-10">
      <div className="w-full max-w-lg space-y-5">
        <div className="text-center space-y-2">
          <div className="flex justify-center"><Logo /></div>
          <h1 className="text-2xl font-extrabold text-ink pt-2">Create Your FarmConnect Account</h1>
          <p className="text-sm text-muted">One account lets you buy, sell, or do both seamlessly.</p>
        </div>

        <form onSubmit={handleSubmit} className="fc-card p-6 sm:p-8 space-y-4">
          {error && (
            <div role="alert" className="rounded-xl bg-red-50 border border-red-200 px-3.5 py-2.5 text-xs font-medium text-red-800">
              {error}
            </div>
          )}

          <fieldset className="space-y-2">
            <legend className="fc-label">I want to use FarmConnect as *</legend>
            <div className="grid grid-cols-3 gap-2">
              {[
                { val: 'buyer', label: 'Buyer' },
                { val: 'seller', label: 'Seller / Farmer' },
                { val: 'both', label: 'Both Roles' },
              ].map((opt) => (
                <label
                  key={opt.val}
                  className={`cursor-pointer rounded-xl border p-2.5 text-center text-xs sm:text-sm font-semibold transition ${
                    role === opt.val
                      ? 'border-forest bg-agri-soft text-forest'
                      : 'border-gray-200 hover:bg-gray-50 text-ink'
                  }`}
                >
                  <input
                    type="radio"
                    name="role"
                    value={opt.val}
                    checked={role === opt.val}
                    onChange={() => setRole(opt.val)}
                    className="sr-only"
                  />
                  {opt.label}
                </label>
              ))}
            </div>
          </fieldset>

          <div>
            <label htmlFor="reg-name" className="fc-label">Full Name *</label>
            <input id="reg-name" autoComplete="name" required value={fullName} onChange={(e) => setFullName(e.target.value)} className="fc-input" />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label htmlFor="reg-mobile" className="fc-label">Mobile Number *</label>
              <input id="reg-mobile" type="tel" inputMode="numeric" autoComplete="tel" required placeholder="10-digit Indian number" value={mobile} onChange={(e) => setMobile(e.target.value)} className="fc-input" />
            </div>
            <div>
              <label htmlFor="reg-email" className="fc-label">Email (optional)</label>
              <input id="reg-email" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} className="fc-input" />
            </div>
          </div>

          <div>
            <label htmlFor="reg-pw" className="fc-label">Password (min 8 chars, optional for OTP-only)</label>
            <input id="reg-pw" type="password" autoComplete="new-password" minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} className="fc-input" />
          </div>

          {(role === 'seller' || role === 'both') && (
            <div>
              <label htmlFor="reg-farm" className="fc-label">Farm / Business Name</label>
              <input id="reg-farm" value={farmName} onChange={(e) => setFarmName(e.target.value)} placeholder="e.g. Sri Lakshmi Dairy Farm" className="fc-input" />
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label htmlFor="reg-state" className="fc-label">State</label>
              <select id="reg-state" value={state} onChange={(e) => setState(e.target.value)} className="fc-input">
                <option>Telangana</option>
                <option>Andhra Pradesh</option>
                <option>Karnataka</option>
                <option>Tamil Nadu</option>
                <option>Maharashtra</option>
                <option>Gujarat</option>
                <option>Punjab</option>
                <option>Rajasthan</option>
              </select>
            </div>
            <div>
              <label htmlFor="reg-dist" className="fc-label">District</label>
              <input id="reg-dist" value={district} onChange={(e) => setDistrict(e.target.value)} placeholder="e.g. Guntur" className="fc-input" />
            </div>
            <div>
              <label htmlFor="reg-city" className="fc-label">City / Village</label>
              <input id="reg-city" value={city} onChange={(e) => setCity(e.target.value)} placeholder="e.g. Tenali" className="fc-input" />
            </div>
          </div>

          <div className="space-y-2 pt-2">
            <label className="flex items-start gap-2.5 text-xs text-ink cursor-pointer">
              <input type="checkbox" required checked={terms} onChange={(e) => setTerms(e.target.checked)} className="mt-0.5 h-4 w-4 accent-forest" />
              <span>I accept the <Link to="/terms" className="font-semibold text-forest underline">Terms & Conditions</Link> and understand the 10% platform commission on eligible sales.</span>
            </label>
            <label className="flex items-start gap-2.5 text-xs text-ink cursor-pointer">
              <input type="checkbox" required checked={privacy} onChange={(e) => setPrivacy(e.target.checked)} className="mt-0.5 h-4 w-4 accent-forest" />
              <span>I accept the <Link to="/privacy" className="font-semibold text-forest underline">Privacy Policy</Link> and <Link to="/animal-welfare" className="font-semibold text-forest underline">Animal Welfare Policy</Link>.</span>
            </label>
          </div>

          <button type="submit" disabled={loading} className="fc-btn-primary w-full py-3">
            {loading ? 'Creating Account...' : 'Create Account'}
          </button>
        </form>

        <p className="text-center text-sm text-muted">
          Already registered? <Link to="/login" className="font-bold text-forest hover:underline">Sign In</Link>
        </p>
      </div>
    </div>
  )
}
