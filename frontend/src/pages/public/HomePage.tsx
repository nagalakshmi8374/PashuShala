import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import {
  ArrowRight,
  CheckCircle2,
  ChevronDown,
  MessageSquare,
  Search,
  ShieldCheck,
  Sparkles,
  Store,
  TrendingUp,
  Truck,
  BadgePercent,
  ClipboardList,
  MapPin,
} from 'lucide-react'
import { api, FALLBACK_ANIMAL_IMAGE } from '../../services/api'
import { Category, Listing, Review } from '../../types'
import { AnimalCard } from '../../components/marketplace/AnimalCard'
import { LoadingSkeleton, RatingStars } from '../../components/common/CommonUI'
import { useI18n } from '../../context/I18nContext'

const FAQ_ITEMS = [
  {
    q: 'How can I buy an animal on FarmConnect?',
    a: 'Browse verified listings, filter by breed or location, inspect seller-provided details, message the seller if needed, and submit a purchase request. Once accepted, complete checkout and arrange collection or delivery.',
  },
  {
    q: 'How can I become a seller?',
    a: 'Register with your mobile number or email, choose Seller (or both Buyer & Seller), complete your farm profile, and submit your first animal or bird listing for admin review.',
  },
  {
    q: 'Can I use the same account to buy and sell?',
    a: 'Yes! A single FarmConnect account can activate both Buyer and Seller roles with an instant role switcher inside your dashboard.',
  },
  {
    q: 'How does the 10% seller commission work?',
    a: 'FarmConnect charges a fixed 10% marketplace commission on eligible completed animal sales. For example, on a ₹50,000 sale, commission is ₹5,000 and the seller allocation is ₹45,000 before any applicable statutory deductions. Delivery fees are tracked separately.',
  },
  {
    q: 'How are payments handled?',
    a: 'In local development, FarmConnect uses a clearly labeled Mock Payment Provider to simulate Cashfree Easy Split / Razorpay Route style flows. Live production payments require approved marketplace gateway credentials and merchant onboarding.',
  },
  {
    q: 'Which animals and birds are permitted?',
    a: 'Only legally permitted domesticated farm animals, dairy cattle, buffaloes, goats, sheep, poultry, and permitted farm birds are allowed. Protected wildlife and prohibited species are strictly banned.',
  },
  {
    q: 'Can I cancel an order?',
    a: 'Yes. Unpaid orders can be cancelled with zero fee and inventory is released immediately. For eligible buyer-initiated cancellations after payment, a configurable ₹500 cancellation fee may apply after explicit confirmation. Seller-caused cancellations and failed payments never incur this fee.',
  },
  {
    q: 'How can I report a suspicious listing?',
    a: 'Click "Report Listing" on any listing page to flag animal welfare concerns, prohibited species, duplicate listings, or misleading information. Our admin moderation queue reviews every report.',
  },
]

export const HomePage: React.FC = () => {
  const { t } = useI18n()
  const navigate = useNavigate()
  const [searchQ, setSearchQ] = useState('')
  const [searchCat, setSearchCat] = useState('')
  const [searchLoc, setSearchLoc] = useState('')
  const [openFaq, setOpenFaq] = useState<number | null>(0)

  const { data: categories = [], isLoading: catLoading } = useQuery<Category[]>({
    queryKey: ['public-categories'],
    queryFn: async () => (await api.get('/categories')).data.data,
  })

  const {
    data: featured = [],
    isLoading: featLoading,
    refetch: refetchFeatured,
  } = useQuery<Listing[]>({
    queryKey: ['public-featured'],
    queryFn: async () => (await api.get('/listings/featured')).data.data,
  })

  const { data: testimonials = [] } = useQuery<Review[]>({
    queryKey: ['public-testimonials'],
    queryFn: async () => (await api.get('/testimonials')).data.data,
  })

  const { data: stats } = useQuery({
    queryKey: ['public-stats'],
    queryFn: async () => (await api.get('/stats/public')).data.data,
  })

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault()
    const params = new URLSearchParams()
    if (searchQ.trim()) params.set('q', searchQ.trim())
    if (searchCat) params.set('category', searchCat)
    if (searchLoc.trim()) params.set('location', searchLoc.trim())
    navigate(`/marketplace?${params.toString()}`)
  }

  return (
    <div className="space-y-20 pb-20">
      {/* 1. HERO SECTION */}
      <section className="relative min-h-[560px] flex items-center overflow-hidden bg-forest-dark">
        <img
          src="/images/hero-farm.jpg"
          alt="Indian dairy cows grazing on a sunlit green pasture"
          className="absolute inset-0 w-full h-full object-cover object-center"
        />
        <div
          className="absolute inset-0 bg-gradient-to-r from-[#0c2f1a]/92 via-[#14532D]/78 to-[#14532D]/35"
          aria-hidden="true"
        />

        <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 lg:py-24 w-full">
          <div className="max-w-2xl space-y-6">
            <span className="inline-flex items-center gap-2 rounded-full bg-harvest/20 border border-harvest/40 text-harvest px-3.5 py-1 text-xs font-bold tracking-wide uppercase">
              <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
              {t('hero.tagline')}
            </span>

            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold text-white leading-[1.08] tracking-tight">
              {t('hero.title')}
            </h1>

            <p className="text-base sm:text-lg text-green-50/90 leading-relaxed max-w-xl">
              {t('hero.subtitle')}
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              <Link to="/marketplace" className="fc-btn-agri px-6 py-3 text-base shadow-lg">
                {t('hero.exploreBtn')} <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
              <Link
                to="/register?role=seller"
                className="inline-flex items-center justify-center gap-2 rounded-xl bg-white/15 backdrop-blur border border-white/30 px-6 py-3 text-base font-semibold text-white hover:bg-white hover:text-forest transition min-h-[44px]"
              >
                <Store className="h-4 w-4" aria-hidden="true" />
                {t('hero.sellBtn')}
              </Link>
            </div>
          </div>

          {/* Real Backend Search Bar */}
          <search>
            <form
              onSubmit={handleSearch}
              className="mt-10 bg-white rounded-2xl p-3 shadow-soft border border-white/40 grid grid-cols-1 md:grid-cols-12 gap-2.5 max-w-5xl"
            >
              <div className="md:col-span-5 relative flex items-center">
                <Search className="h-4 w-4 text-muted absolute left-3.5 pointer-events-none" aria-hidden="true" />
                <label htmlFor="hero-search-q" className="sr-only">Search animal or breed</label>
                <input
                  id="hero-search-q"
                  type="search"
                  value={searchQ}
                  onChange={(e) => setSearchQ(e.target.value)}
                  placeholder={t('hero.searchPlaceholder')}
                  className="w-full rounded-xl border border-gray-200 pl-10 pr-3 py-3 text-sm text-ink focus:border-agri focus:ring-2 focus:ring-agri/20 focus:outline-none"
                />
              </div>

              <div className="md:col-span-3">
                <label htmlFor="hero-search-cat" className="sr-only">Category</label>
                <select
                  id="hero-search-cat"
                  value={searchCat}
                  onChange={(e) => setSearchCat(e.target.value)}
                  className="w-full rounded-xl border border-gray-200 px-3 py-3 text-sm text-ink bg-white focus:border-agri focus:outline-none"
                >
                  <option value="">All Categories</option>
                  {categories.map((c) => (
                    <option key={c.id} value={c.slug}>{c.name}</option>
                  ))}
                </select>
              </div>

              <div className="md:col-span-2 relative flex items-center">
                <MapPin className="h-4 w-4 text-muted absolute left-3 pointer-events-none" aria-hidden="true" />
                <label htmlFor="hero-search-loc" className="sr-only">Location</label>
                <input
                  id="hero-search-loc"
                  type="text"
                  value={searchLoc}
                  onChange={(e) => setSearchLoc(e.target.value)}
                  placeholder="District / State"
                  className="w-full rounded-xl border border-gray-200 pl-9 pr-3 py-3 text-sm text-ink focus:border-agri focus:outline-none"
                />
              </div>

              <button type="submit" className="md:col-span-2 fc-btn-primary py-3 w-full">
                Search
              </button>
            </form>
          </search>

          {/* Trust Indicators (zero fabricated statistics) */}
          <div className="mt-8 grid grid-cols-2 lg:grid-cols-4 gap-3 max-w-5xl text-green-50 text-xs sm:text-sm">
            {[
              { icon: ShieldCheck, label: 'Verified seller profiles' },
              { icon: BadgePercent, label: 'Transparent 10% commission' },
              { icon: ClipboardList, label: 'Organized order tracking' },
              { icon: MessageSquare, label: 'Direct buyer-seller chat' },
            ].map((item) => (
              <div key={item.label} className="flex items-center gap-2 bg-black/25 backdrop-blur-sm rounded-xl px-3 py-2.5 border border-white/15">
                <item.icon className="h-4 w-4 text-harvest shrink-0" aria-hidden="true" />
                <span className="font-medium">{item.label}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 2. CATEGORIES SECTION */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-8">
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-agri-medium">Browse by Category</p>
            <h2 className="text-2xl sm:text-3xl font-extrabold text-ink mt-1">
              Permitted Farm Animals & Birds
            </h2>
          </div>
          <Link to="/categories" className="text-sm font-semibold text-forest hover:underline inline-flex items-center gap-1">
            View all categories <ArrowRight className="h-4 w-4" />
          </Link>
        </div>

        {catLoading ? (
          <LoadingSkeleton rows={4} cardGrid />
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
            {categories.slice(0, 10).map((cat) => (
              <Link
                key={cat.id}
                to={`/categories/${cat.slug}`}
                className="fc-card overflow-hidden group hover:shadow-soft transition flex flex-col"
              >
                <div className="aspect-[4/3] bg-gray-100 overflow-hidden">
                  <img
                    src={cat.image_url || FALLBACK_ANIMAL_IMAGE}
                    alt={cat.name}
                    loading="lazy"
                    onError={(e) => { (e.currentTarget as HTMLImageElement).src = FALLBACK_ANIMAL_IMAGE }}
                    className="w-full h-full object-cover group-hover:scale-105 transition duration-300"
                  />
                </div>
                <div className="p-3.5">
                  <p className="text-[11px] text-muted font-medium">{cat.group_name}</p>
                  <h3 className="text-sm font-bold text-ink group-hover:text-forest transition">{cat.name}</h3>
                  <p className="text-[11px] text-agri-medium font-semibold mt-0.5">
                    {cat.active_listing_count ?? 0} active listing{(cat.active_listing_count ?? 0) === 1 ? '' : 's'}
                  </p>
                </div>
              </Link>
            ))}
          </div>
        )}
      </section>

      {/* 3. FEATURED ANIMALS & ACTIVE ADS */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-8">
          <div>
            <p className="text-xs font-bold uppercase tracking-wider text-earth">Marketplace Highlights</p>
            <h2 className="text-2xl sm:text-3xl font-extrabold text-ink mt-1">
              Featured Animals & Promoted Listings
            </h2>
            <p className="text-sm text-muted mt-1">
              Active backend listings{stats ? ` · ${stats.active_listings} live listing${stats.active_listings === 1 ? '' : 's'} in database` : ''}
            </p>
          </div>
          <Link to="/marketplace" className="fc-btn-secondary">
            Explore Marketplace <ArrowRight className="h-4 w-4" />
          </Link>
        </div>

        {featLoading ? (
          <LoadingSkeleton rows={4} cardGrid />
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {featured.map((listing) => (
              <AnimalCard
                key={listing.id}
                listing={listing}
                onWishlistChange={() => refetchFeatured()}
              />
            ))}
          </div>
        )}
      </section>

      {/* 4. HOW IT WORKS */}
      <section className="bg-cream border-y border-amber-100 py-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-12">
            <p className="text-xs font-bold uppercase tracking-wider text-agri-medium">Simple & Transparent</p>
            <h2 className="text-2xl sm:text-3xl font-extrabold text-ink mt-1">How FarmConnect Works</h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {[
              { step: '01', title: 'Discover Animals', desc: 'Search dairy cows, buffaloes, goats, sheep, poultry & birds by breed, age, and district.', icon: Search },
              { step: '02', title: 'Connect with Sellers', desc: 'Message farmers directly inside FarmConnect to ask about feeding, farm visits, and availability.', icon: MessageSquare },
              { step: '03', title: 'Request & Confirm', desc: 'Submit a purchase request or negotiate a fair price. Accepted requests lock inventory safely.', icon: ClipboardList },
              { step: '04', title: 'Collection or Delivery', desc: 'Complete verified payment, inspect on collection or delivery, and share your review.', icon: Truck },
            ].map((s) => (
              <div key={s.step} className="bg-white rounded-2xl border border-amber-200/70 p-6 shadow-sm space-y-3">
                <div className="flex items-center justify-between">
                  <span className="h-11 w-11 rounded-xl bg-agri-soft text-forest flex items-center justify-center">
                    <s.icon className="h-5 w-5" aria-hidden="true" />
                  </span>
                  <span className="text-2xl font-extrabold text-harvest/80">{s.step}</span>
                </div>
                <h3 className="text-base font-bold text-ink">{s.title}</h3>
                <p className="text-sm text-muted leading-relaxed">{s.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 5. WHY CHOOSE FARMCONNECT & SELLER CTA */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid grid-cols-1 lg:grid-cols-12 gap-8 items-stretch">
        <div className="lg:col-span-6 fc-card p-8 space-y-5">
          <p className="text-xs font-bold uppercase tracking-wider text-agri-medium">Why FarmConnect</p>
          <h2 className="text-2xl sm:text-3xl font-extrabold text-ink">
            Built for Rural Trust & Clear Accounting
          </h2>
          <ul className="space-y-3 text-sm text-ink/90">
            {[
              'Direct farmer-to-buyer connections across Andhra Pradesh, Telangana & India',
              'Transparent pricing: fixed 10% commission, 90% seller share calculated accurately',
              'Admin moderation queue before every listing goes live publicly',
              'Transaction-safe inventory reservations prevent duplicate sales',
              'Organized purchase requests, negotiation history, and order timelines',
              'Dedicated complaint & animal-welfare reporting workflows',
            ].map((point) => (
              <li key={point} className="flex items-start gap-2.5">
                <CheckCircle2 className="h-5 w-5 text-agri shrink-0 mt-0.5" aria-hidden="true" />
                <span>{point}</span>
              </li>
            ))}
          </ul>
          <p className="text-xs text-muted pt-2 border-t border-gray-100">
            Note: Animal health disclosures are seller-provided unless independently verified. FarmConnect encourages in-person inspection before finalizing collection.
          </p>
        </div>

        <div className="lg:col-span-6 rounded-2xl bg-forest text-white p-8 sm:p-10 flex flex-col justify-between gap-6 relative overflow-hidden">
          <div className="relative z-10 space-y-4">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-harvest/20 text-harvest px-3 py-1 text-xs font-bold">
              <TrendingUp className="h-3.5 w-3.5" /> For Farmers & Breeders
            </span>
            <h2 className="text-3xl sm:text-4xl font-extrabold leading-tight">
              Turn Your Farm into a Digital Marketplace.
            </h2>
            <p className="text-green-100/90 text-sm sm:text-base leading-relaxed">
              List cows, buffaloes, goats, sheep, poultry or permitted farm birds in minutes. Manage inventory, respond to offers, track earnings, and promote featured listings.
            </p>
            <div className="rounded-xl bg-white/10 border border-white/20 p-4 text-sm grid grid-cols-3 gap-3 text-center">
              <div>
                <p className="text-xl font-extrabold text-harvest">₹50,000</p>
                <p className="text-[11px] text-green-100">Sample Sale</p>
              </div>
              <div>
                <p className="text-xl font-extrabold text-white">₹5,000</p>
                <p className="text-[11px] text-green-100">10% Commission</p>
              </div>
              <div>
                <p className="text-xl font-extrabold text-agri-soft">₹45,000</p>
                <p className="text-[11px] text-green-100">Seller Share</p>
              </div>
            </div>
          </div>

          <div className="relative z-10 flex flex-wrap gap-3">
            <Link to="/register?role=seller" className="inline-flex items-center gap-2 rounded-xl bg-harvest text-ink font-bold px-6 py-3 hover:brightness-95 transition">
              Start Selling <ArrowRight className="h-4 w-4" />
            </Link>
            <Link to="/how-it-works" className="inline-flex items-center gap-2 rounded-xl border border-white/30 text-white font-semibold px-5 py-3 hover:bg-white/10 transition">
              Learn More
            </Link>
          </div>
        </div>
      </section>

      {/* 6. TESTIMONIALS (real approved backend reviews) */}
      {testimonials.length > 0 && (
        <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="mb-8">
            <p className="text-xs font-bold uppercase tracking-wider text-agri-medium">Community Feedback</p>
            <h2 className="text-2xl sm:text-3xl font-extrabold text-ink mt-1">Approved Transaction Reviews</h2>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {testimonials.map((rev) => (
              <div key={rev.id} className="fc-card p-6 flex flex-col gap-3">
                <div className="flex items-center justify-between">
                  <RatingStars rating={rev.rating} />
                  {rev.is_demo_data && (
                    <span className="text-[10px] font-semibold uppercase tracking-wide bg-amber-50 text-amber-800 border border-amber-200 px-2 py-0.5 rounded-full">
                      Sample Demo
                    </span>
                  )}
                </div>
                <p className="text-sm text-ink leading-relaxed">“{rev.comment}”</p>
                <div className="mt-auto pt-3 border-t border-gray-100 text-xs text-muted">
                  <span className="font-bold text-ink">{rev.reviewer_name}</span>
                  {rev.listing_title && <span> · {rev.listing_title}</span>}
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* 7. FAQ ACCORDION */}
      <section className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center mb-10">
          <p className="text-xs font-bold uppercase tracking-wider text-agri-medium">Got Questions?</p>
          <h2 className="text-2xl sm:text-3xl font-extrabold text-ink mt-1">Frequently Asked Questions</h2>
        </div>
        <div className="space-y-3">
          {FAQ_ITEMS.map((item, idx) => (
            <div key={item.q} className="fc-card overflow-hidden">
              <button
                type="button"
                onClick={() => setOpenFaq(openFaq === idx ? null : idx)}
                aria-expanded={openFaq === idx}
                className="w-full px-5 py-4 text-left flex items-center justify-between gap-4 font-semibold text-ink hover:bg-green-50/50 transition"
              >
                <span>{item.q}</span>
                <ChevronDown
                  className={`h-5 w-5 text-forest shrink-0 transition ${openFaq === idx ? 'rotate-180' : ''}`}
                  aria-hidden="true"
                />
              </button>
              {openFaq === idx && (
                <div className="px-5 pb-4 text-sm text-muted leading-relaxed border-t border-gray-100 pt-3">
                  {item.a}
                </div>
              )}
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}
