import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, getApiError } from '../../services/api'
import { useToast } from '../../context/ToastContext'
import { ShieldCheck, CheckCircle2, Mail, MapPin, Phone } from 'lucide-react'

export const HowItWorksPage: React.FC = () => (
  <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-12">
    <div className="text-center max-w-2xl mx-auto">
      <h1 className="text-3xl sm:text-4xl font-extrabold text-ink">How FarmConnect Works</h1>
      <p className="text-muted mt-2">Clear, transparent buying and selling designed for Indian farmers and rural trade.</p>
    </div>

    <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
      <div className="fc-card p-7 space-y-4">
        <h2 className="text-xl font-bold text-forest">For Buyers & Consumers</h2>
        <ol className="space-y-3 text-sm text-ink/90 list-decimal list-inside">
          <li>Search animals & birds by breed, category, age, and district.</li>
          <li>Review seller-provided details and verification status.</li>
          <li>Chat directly with the seller to ask questions or plan a farm visit.</li>
          <li>Submit a purchase request (with optional price negotiation).</li>
          <li>Once accepted, pay through secure verified checkout.</li>
          <li>Inspect on collection or delivery, confirm receipt, and leave a review.</li>
        </ol>
        <Link to="/marketplace" className="fc-btn-primary">Explore Marketplace</Link>
      </div>

      <div className="fc-card p-7 space-y-4">
        <h2 className="text-xl font-bold text-forest">For Farmers & Sellers</h2>
        <ol className="space-y-3 text-sm text-ink/90 list-decimal list-inside">
          <li>Register and complete your farm profile & optional verification.</li>
          <li>Add animal or bird listings with photos, health disclosures, and price.</li>
          <li>Preview the exact 10% commission and 90% seller share before submitting.</li>
          <li>Admin reviews and approves listings before publishing publicly.</li>
          <li>Accept, decline, or counter-offer incoming buyer requests.</li>
          <li>Confirm handover and track settlements in your Seller Dashboard.</li>
        </ol>
        <Link to="/register?role=seller" className="fc-btn-agri">Start Selling</Link>
      </div>
    </div>
  </div>
)

export const AboutPage: React.FC = () => (
  <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-6">
    <h1 className="text-3xl font-extrabold text-ink">About FarmConnect</h1>
    <div className="fc-card p-8 space-y-4 text-sm text-ink/90 leading-relaxed">
      <p>
        <strong>FarmConnect</strong> (“Connecting Farmers. Empowering Rural Trade.”) is a modern multi-vendor digital marketplace built initially for <strong>Andhra Pradesh and Telangana</strong>, with architecture ready to expand across India.
      </p>
      <p>
        Our mission is to replace opaque middlemen with direct, transparent connections between dairy farmers, livestock breeders, poultry growers, and buyers—supported by admin listing moderation, transaction-safe inventory locking, organized negotiation records, and exact 10% commission accounting.
      </p>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-3">
        {[
          'Fixed 10% commission on eligible sales',
          'Standard 90% seller allocation',
          'Dual-role Buyer + Seller accounts',
          'Zero prohibited wildlife trade allowed',
        ].map((item) => (
          <div key={item} className="flex items-center gap-2 rounded-xl bg-green-50 p-3 text-forest font-semibold">
            <CheckCircle2 className="h-4 w-4 text-agri" /> {item}
          </div>
        ))}
      </div>
    </div>
  </div>
)

export const ContactPage: React.FC = () => {
  const toast = useToast()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [mobile, setMobile] = useState('')
  const [subject, setSubject] = useState('')
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    try {
      await api.post('/contact', { name, email, mobile, subject, message })
      toast.success('Message sent! Our team will respond shortly.')
      setName(''); setEmail(''); setMobile(''); setSubject(''); setMessage('')
    } catch (err) {
      toast.error(getApiError(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-12 grid grid-cols-1 md:grid-cols-12 gap-8">
      <div className="md:col-span-5 space-y-4">
        <h1 className="text-3xl font-extrabold text-ink">Contact Support</h1>
        <p className="text-sm text-muted">Questions about buying, selling, verification, or reporting an issue? Reach out to FarmConnect.</p>
        <div className="fc-card p-5 space-y-3 text-sm">
          <p className="flex items-center gap-2"><MapPin className="h-4 w-4 text-forest" /> Hyderabad, Telangana & Guntur, Andhra Pradesh</p>
          <p className="flex items-center gap-2"><Mail className="h-4 w-4 text-forest" /> support@farmconnect.in</p>
          <p className="flex items-center gap-2"><Phone className="h-4 w-4 text-forest" /> +91-40-2345-6789 (placeholder)</p>
        </div>
      </div>
      <form onSubmit={handleSubmit} className="md:col-span-7 fc-card p-6 space-y-4">
        <div>
          <label htmlFor="c-name" className="fc-label">Full Name *</label>
          <input id="c-name" required value={name} onChange={(e) => setName(e.target.value)} className="fc-input" />
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label htmlFor="c-email" className="fc-label">Email</label>
            <input id="c-email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} className="fc-input" />
          </div>
          <div>
            <label htmlFor="c-mobile" className="fc-label">Mobile Number</label>
            <input id="c-mobile" type="tel" value={mobile} onChange={(e) => setMobile(e.target.value)} placeholder="10-digit number" className="fc-input" />
          </div>
        </div>
        <div>
          <label htmlFor="c-sub" className="fc-label">Subject *</label>
          <input id="c-sub" required value={subject} onChange={(e) => setSubject(e.target.value)} className="fc-input" />
        </div>
        <div>
          <label htmlFor="c-msg" className="fc-label">Message *</label>
          <textarea id="c-msg" required rows={4} value={message} onChange={(e) => setMessage(e.target.value)} className="fc-input" />
        </div>
        <button type="submit" disabled={loading} className="fc-btn-primary w-full">
          {loading ? 'Sending...' : 'Send Message'}
        </button>
      </form>
    </div>
  )
}

export const PolicyPage: React.FC<{ title: string; sections: Array<{ heading: string; body: string }> }> = ({
  title,
  sections,
}) => (
  <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-6">
    <div className="flex items-center gap-3">
      <ShieldCheck className="h-8 w-8 text-forest" />
      <h1 className="text-3xl font-extrabold text-ink">{title}</h1>
    </div>
    <div className="rounded-xl bg-amber-50 border border-amber-200 px-4 py-3 text-xs text-amber-900">
      Template compliance notice: Review with qualified Indian legal, tax, and animal-welfare counsel prior to commercial launch.
    </div>
    <div className="fc-card p-8 space-y-6">
      {sections.map((s) => (
        <section key={s.heading} className="space-y-2">
          <h2 className="text-lg font-bold text-forest">{s.heading}</h2>
          <p className="text-sm text-ink/85 leading-relaxed">{s.body}</p>
        </section>
      ))}
    </div>
  </div>
)

export const FaqPage: React.FC = () => (
  <PolicyPage
    title="Frequently Asked Questions"
    sections={[
      { heading: 'Commission & Seller Share', body: 'FarmConnect charges a fixed 10% commission on eligible completed animal sales. Sellers receive a standard 90% allocation before any statutory deductions. Delivery fees are separate.' },
      { heading: 'Dual-Role Accounts', body: 'One user account can activate both Buyer and Seller roles without registering twice. Admins manage privileged controls separately.' },
      { heading: 'Payments & Mock Mode', body: 'Local development runs with mock OTP and mock payment providers. Real marketplace payments (Cashfree Easy Split or Razorpay Route) require formal provider approval and valid production credentials.' },
    ]}
  />
)
