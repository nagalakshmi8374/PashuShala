import React from 'react'
import { Link } from 'react-router-dom'
import { Logo } from './Logo'
import { Globe, Mail, MapPin, Phone } from 'lucide-react'
import { useI18n, Lang } from '../../context/I18nContext'

export const Footer: React.FC = () => {
  const { lang, setLang } = useI18n()

  return (
    <footer className="bg-forest text-green-50 mt-auto">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-10">
          <div className="space-y-4">
            <Logo dark />
            <p className="text-sm text-green-100/80 leading-relaxed">
              Connecting Farmers. Empowering Rural Trade. A transparent Indian multi-vendor marketplace for permitted dairy animals, livestock, poultry and birds.
            </p>
            <div className="text-xs text-green-200/80 space-y-1.5">
              <p className="flex items-center gap-2"><MapPin className="h-3.5 w-3.5" /> Andhra Pradesh & Telangana, India</p>
              <p className="flex items-center gap-2"><Mail className="h-3.5 w-3.5" /> support@farmconnect.in</p>
              <p className="flex items-center gap-2"><Phone className="h-3.5 w-3.5" /> +91-40-2345-6789 (placeholder)</p>
            </div>
          </div>

          <div>
            <h3 className="text-sm font-bold uppercase tracking-wider text-harvest mb-4">Marketplace</h3>
            <ul className="space-y-2.5 text-sm text-green-100/85">
              <li><Link to="/marketplace" className="hover:text-white transition">Explore Animals</Link></li>
              <li><Link to="/animals" className="hover:text-white transition">Dairy & Livestock</Link></li>
              <li><Link to="/birds" className="hover:text-white transition">Poultry & Birds</Link></li>
              <li><Link to="/categories" className="hover:text-white transition">All Categories</Link></li>
              <li><Link to="/how-it-works" className="hover:text-white transition">How It Works</Link></li>
              <li><Link to="/faq" className="hover:text-white transition">FAQ</Link></li>
            </ul>
          </div>

          <div>
            <h3 className="text-sm font-bold uppercase tracking-wider text-harvest mb-4">Accounts</h3>
            <ul className="space-y-2.5 text-sm text-green-100/85">
              <li><Link to="/register?role=buyer" className="hover:text-white transition">Register as Buyer</Link></li>
              <li><Link to="/register?role=seller" className="hover:text-white transition">Start Selling</Link></li>
              <li><Link to="/login" className="hover:text-white transition">Member Login</Link></li>
              <li><Link to="/about" className="hover:text-white transition">About FarmConnect</Link></li>
              <li><Link to="/contact" className="hover:text-white transition">Contact Support</Link></li>
            </ul>
          </div>

          <div>
            <h3 className="text-sm font-bold uppercase tracking-wider text-harvest mb-4">Policies & Welfare</h3>
            <ul className="space-y-2.5 text-sm text-green-100/85">
              <li><Link to="/animal-welfare" className="hover:text-white transition">Animal Welfare Policy</Link></li>
              <li><Link to="/terms" className="hover:text-white transition">Terms & Conditions</Link></li>
              <li><Link to="/privacy" className="hover:text-white transition">Privacy Policy</Link></li>
              <li><Link to="/refund-policy" className="hover:text-white transition">Refund Policy</Link></li>
              <li><Link to="/cancellation-policy" className="hover:text-white transition">Cancellation Policy</Link></li>
            </ul>
          </div>
        </div>

        <div className="mt-10 pt-6 border-t border-green-800/80 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-green-200/80">
          <p>© {new Date().getFullYear()} FarmConnect. All rights reserved. Fixed 10% platform commission on eligible sales.</p>
          <div className="flex items-center gap-2">
            <Globe className="h-4 w-4" aria-hidden="true" />
            <label htmlFor="footer-lang" className="sr-only">Language</label>
            <select
              id="footer-lang"
              value={lang}
              onChange={(e) => setLang(e.target.value as Lang)}
              className="rounded-lg bg-forest-dark border border-green-700 px-2.5 py-1 text-white text-xs"
            >
              <option value="en">English</option>
              <option value="te">తెలుగు (Telugu)</option>
              <option value="hi">हिन्दी (Hindi)</option>
            </select>
          </div>
        </div>
      </div>
    </footer>
  )
}
