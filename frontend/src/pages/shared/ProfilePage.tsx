import React, { useState, useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { ShieldCheck, CreditCard } from 'lucide-react'
import { api, getApiError } from '../../services/api'
import { useAuth } from '../../context/AuthContext'
import { useToast } from '../../context/ToastContext'
import { StatusBadge, VerifiedBadge, LoadingSkeleton } from '../../components/common/CommonUI'

export const ProfilePage: React.FC<{ role: 'buyer' | 'seller' | 'admin' }> = ({ role }) => {
  const { refreshUser } = useAuth()
  const toast = useToast()

  const { data, isLoading, refetch } = useQuery({
    queryKey: ['my-profile'],
    queryFn: async () => (await api.get('/profile')).data.data,
  })

  const [form, setForm] = useState({
    full_name: '',
    email: '',
    state: '',
    district: '',
    city: '',
    postal_code: '',
    bio: '',
    farm_name: '',
    farm_description: '',
    years_of_experience: '',
    business_type: 'dairy_farm',
    operating_hours: '',
  })

  const [docNum, setDocNum] = useState('')
  const [bankHolder, setBankHolder] = useState('')
  const [bankName, setBankName] = useState('')
  const [accNum, setAccNum] = useState('')
  const [ifsc, setIfsc] = useState('')
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    if (data?.user) {
      const u = data.user
      const p = u.profile || {}
      setForm({
        full_name: u.full_name || '',
        email: u.email || '',
        state: p.state || '',
        district: p.district || '',
        city: p.city || '',
        postal_code: p.postal_code || '',
        bio: p.bio || '',
        farm_name: p.farm_name || '',
        farm_description: p.farm_description || '',
        years_of_experience: p.years_of_experience?.toString() || '',
        business_type: p.business_type || 'dairy_farm',
        operating_hours: p.operating_hours || '',
      })
      setBankHolder(u.full_name || '')
    }
  }, [data])

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    try {
      await api.patch('/profile', form)
      await refreshUser()
      await refetch()
      toast.success('Profile updated successfully!')
    } catch (err) {
      toast.error(getApiError(err))
    } finally {
      setSaving(false)
    }
  }

  const submitVerification = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    try {
      await api.post('/profile/seller-verification', {
        document_type: 'aadhaar_masked',
        document_number: docNum,
        farm_address_summary: `${form.city}, ${form.district}, ${form.state}`,
      })
      toast.success('Verification submitted for admin review.')
      setDocNum('')
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    } finally {
      setSaving(false)
    }
  }

  const submitPaymentOnboarding = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    try {
      await api.post('/profile/payment-onboarding', {
        account_holder_name: bankHolder,
        bank_name: bankName,
        account_number: accNum,
        ifsc_code: ifsc,
      })
      toast.success('Mock payment account onboarding saved!')
      refetch()
    } catch (err) {
      toast.error(getApiError(err))
    } finally {
      setSaving(false)
    }
  }

  if (isLoading) return <LoadingSkeleton rows={6} />

  const user = data?.user
  const prof = user?.profile

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="fc-card p-6 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <span className="h-14 w-14 rounded-2xl bg-forest text-white flex items-center justify-center text-xl font-extrabold">
            {user?.full_name?.charAt(0)?.toUpperCase()}
          </span>
          <div>
            <h2 className="text-xl font-extrabold text-ink">{user?.full_name}</h2>
            <p className="text-xs text-muted">{user?.mobile} · {user?.email || 'No email added'}</p>
            <div className="flex flex-wrap gap-1.5 mt-1.5">
              {user?.roles?.map((r: string) => <StatusBadge key={r} status={r} />)}
              <VerifiedBadge verified={prof?.is_verified_seller} />
            </div>
          </div>
        </div>
      </div>

      <form onSubmit={saveProfile} className="fc-card p-6 space-y-4">
        <h3 className="text-lg font-bold text-ink">{role === 'seller' ? 'Farm & Personal Profile' : 'Personal Profile'}</h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div><label htmlFor="pf-name" className="fc-label">Full Name</label><input id="pf-name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="fc-input" /></div>
          <div><label htmlFor="pf-email" className="fc-label">Email</label><input id="pf-email" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="fc-input" /></div>
          <div><label htmlFor="pf-state" className="fc-label">State</label><input id="pf-state" value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value })} className="fc-input" /></div>
          <div><label htmlFor="pf-dist" className="fc-label">District</label><input id="pf-dist" value={form.district} onChange={(e) => setForm({ ...form, district: e.target.value })} className="fc-input" /></div>
          <div><label htmlFor="pf-city" className="fc-label">City / Village</label><input id="pf-city" value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} className="fc-input" /></div>
          <div><label htmlFor="pf-pin" className="fc-label">Postal Code</label><input id="pf-pin" value={form.postal_code} onChange={(e) => setForm({ ...form, postal_code: e.target.value })} className="fc-input" /></div>
        </div>

        {role === 'seller' && (
          <div className="pt-4 border-t border-gray-100 space-y-4">
            <h4 className="font-bold text-forest">Farm / Business Details</h4>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div><label htmlFor="pf-farm" className="fc-label">Farm Name</label><input id="pf-farm" value={form.farm_name} onChange={(e) => setForm({ ...form, farm_name: e.target.value })} className="fc-input" /></div>
              <div>
                <label htmlFor="pf-btype" className="fc-label">Business Type</label>
                <select id="pf-btype" value={form.business_type} onChange={(e) => setForm({ ...form, business_type: e.target.value })} className="fc-input">
                  <option value="dairy_farm">Dairy Farm</option>
                  <option value="individual_farmer">Individual Farmer</option>
                  <option value="poultry_farm">Poultry Farm</option>
                  <option value="breeder">Breeder</option>
                  <option value="trader">Agricultural Trader</option>
                </select>
              </div>
              <div><label htmlFor="pf-exp" className="fc-label">Years of Experience</label><input id="pf-exp" type="number" min="0" value={form.years_of_experience} onChange={(e) => setForm({ ...form, years_of_experience: e.target.value })} className="fc-input" /></div>
              <div><label htmlFor="pf-hrs" className="fc-label">Operating / Visiting Hours</label><input id="pf-hrs" value={form.operating_hours} onChange={(e) => setForm({ ...form, operating_hours: e.target.value })} placeholder="e.g. 6 AM - 6 PM" className="fc-input" /></div>
            </div>
            <div><label htmlFor="pf-fdesc" className="fc-label">Farm Description</label><textarea id="pf-fdesc" rows={3} value={form.farm_description} onChange={(e) => setForm({ ...form, farm_description: e.target.value })} className="fc-input" /></div>
          </div>
        )}

        <div className="flex justify-end">
          <button type="submit" disabled={saving} className="fc-btn-primary">{saving ? 'Saving...' : 'Save Profile'}</button>
        </div>
      </form>

      {role === 'seller' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <form onSubmit={submitVerification} className="fc-card p-6 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="font-bold text-ink flex items-center gap-2"><ShieldCheck className="h-5 w-5 text-agri" /> Seller Verification</h3>
              <StatusBadge status={prof?.seller_verification_status} />
            </div>
            <p className="text-xs text-muted">Note: Seller identity verification is NOT veterinary certification of animals.</p>
            <div>
              <label htmlFor="ver-num" className="fc-label">Masked ID Reference (demo: last 4 digits)</label>
              <input id="ver-num" required value={docNum} onChange={(e) => setDocNum(e.target.value)} placeholder="XXXX-1234" className="fc-input" />
            </div>
            <button type="submit" disabled={saving} className="fc-btn-secondary w-full">Submit Verification Request</button>
          </form>

          <form onSubmit={submitPaymentOnboarding} className="fc-card p-6 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="font-bold text-ink flex items-center gap-2"><CreditCard className="h-5 w-5 text-forest" /> Settlement Account</h3>
              <StatusBadge status={prof?.payment_onboarding_status} />
            </div>
            <p className="text-xs text-muted">Development mock onboarding. Real payouts require Cashfree Easy Split / Razorpay Route KYC.</p>
            <input placeholder="Account Holder Name" value={bankHolder} onChange={(e) => setBankHolder(e.target.value)} className="fc-input" required />
            <input placeholder="Bank Name" value={bankName} onChange={(e) => setBankName(e.target.value)} className="fc-input" required />
            <div className="grid grid-cols-2 gap-2">
              <input placeholder="Account No." value={accNum} onChange={(e) => setAccNum(e.target.value)} className="fc-input" required />
              <input placeholder="IFSC Code" value={ifsc} onChange={(e) => setIfsc(e.target.value)} className="fc-input" required />
            </div>
            <button type="submit" disabled={saving} className="fc-btn-secondary w-full">Save Mock Onboarding</button>
          </form>
        </div>
      )}
    </div>
  )
}
