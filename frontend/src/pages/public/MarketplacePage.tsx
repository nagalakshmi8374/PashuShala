import React, { useState, useEffect } from 'react'
import { useParams, useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { Filter, Search, X } from 'lucide-react'
import { api } from '../../services/api'
import { Category, Listing } from '../../types'
import { AnimalCard } from '../../components/marketplace/AnimalCard'
import { EmptyState, ErrorState, LoadingSkeleton } from '../../components/common/CommonUI'

interface MarketplacePageProps {
  defaultGroup?: string
  heading?: string
  subtitle?: string
}

export const MarketplacePage: React.FC<MarketplacePageProps> = ({
  defaultGroup,
  heading = 'Explore Farm Animals & Birds',
  subtitle = 'Discover permitted livestock, dairy animals, poultry and birds directly from farmers.',
}) => {
  const { slug } = useParams<{ slug?: string }>()
  const [searchParams, setSearchParams] = useSearchParams()

  const [q, setQ] = useState(searchParams.get('q') || '')
  const [category, setCategory] = useState(slug || searchParams.get('category') || '')
  const [group, setGroup] = useState(defaultGroup || searchParams.get('group') || '')
  const [location, setLocation] = useState(searchParams.get('location') || '')
  const [minPrice, setMinPrice] = useState(searchParams.get('min_price') || '')
  const [maxPrice, setMaxPrice] = useState(searchParams.get('max_price') || '')
  const [gender, setGender] = useState(searchParams.get('gender') || '')
  const [verifiedOnly, setVerifiedOnly] = useState(searchParams.get('verified_only') === 'true')
  const [sort, setSort] = useState(searchParams.get('sort') || 'newest')
  const [page, setPage] = useState(1)
  const [filtersOpen, setFiltersOpen] = useState(false)

  useEffect(() => {
    if (slug) setCategory(slug)
    else if (defaultGroup) setGroup(defaultGroup)
  }, [slug, defaultGroup])

  const { data: categories = [] } = useQuery<Category[]>({
    queryKey: ['public-categories'],
    queryFn: async () => (await api.get('/categories')).data.data,
  })

  const queryObj: Record<string, string> = {
    page: String(page),
    per_page: '12',
    sort,
  }
  if (q.trim()) queryObj.q = q.trim()
  if (category) queryObj.category = category
  if (group) queryObj.group = group
  if (location.trim()) queryObj.location = location.trim()
  if (minPrice) queryObj.min_price = minPrice
  if (maxPrice) queryObj.max_price = maxPrice
  if (gender) queryObj.gender = gender
  if (verifiedOnly) queryObj.verified_only = 'true'

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['marketplace-listings', queryObj],
    queryFn: async () => (await api.get('/listings', { params: queryObj })).data,
  })

  const listings: Listing[] = data?.data || []
  const meta = data?.metadata

  const clearFilters = () => {
    setQ('')
    setCategory(slug || '')
    setGroup(defaultGroup || '')
    setLocation('')
    setMinPrice('')
    setMaxPrice('')
    setGender('')
    setVerifiedOnly(false)
    setSort('newest')
    setPage(1)
    setSearchParams({})
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-6">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold text-ink">{slug ? `Category: ${slug.replace(/-/g, ' ')}` : heading}</h1>
          <p className="text-sm text-muted mt-1">{subtitle}</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setFiltersOpen((v) => !v)}
            className="fc-btn-secondary lg:hidden"
          >
            <Filter className="h-4 w-4" /> Filters
          </button>
          <label className="sr-only" htmlFor="sort-select">Sort listings</label>
          <select
            id="sort-select"
            value={sort}
            onChange={(e) => { setSort(e.target.value); setPage(1) }}
            className="fc-input w-auto min-w-[170px]"
          >
            <option value="newest">Sort: Newest</option>
            <option value="price_asc">Price: Low to High</option>
            <option value="price_desc">Price: High to Low</option>
            <option value="relevance">Most Viewed</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Filters Panel */}
        <aside className={`lg:col-span-3 fc-card p-5 space-y-4 ${filtersOpen ? 'block' : 'hidden lg:block'}`}>
          <div className="flex items-center justify-between border-b border-gray-100 pb-3">
            <h2 className="text-sm font-bold text-ink flex items-center gap-2">
              <Filter className="h-4 w-4 text-forest" /> Search Filters
            </h2>
            <button type="button" onClick={clearFilters} className="text-xs font-semibold text-agri-medium hover:underline flex items-center gap-1">
              <X className="h-3.5 w-3.5" /> Clear
            </button>
          </div>

          <div>
            <label htmlFor="f-q" className="fc-label">Keyword / Breed</label>
            <div className="relative">
              <Search className="h-4 w-4 text-muted absolute left-3 top-3.5" aria-hidden="true" />
              <input
                id="f-q"
                type="search"
                value={q}
                onChange={(e) => { setQ(e.target.value); setPage(1) }}
                placeholder="Gir, Murrah, Goat..."
                className="fc-input pl-9"
              />
            </div>
          </div>

          <div>
            <label htmlFor="f-cat" className="fc-label">Category</label>
            <select
              id="f-cat"
              value={category}
              onChange={(e) => { setCategory(e.target.value); setPage(1) }}
              className="fc-input"
            >
              <option value="">All categories</option>
              {categories.map((c) => (
                <option key={c.id} value={c.slug}>{c.name}</option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="f-loc" className="fc-label">State / District / Town</label>
            <input
              id="f-loc"
              type="text"
              value={location}
              onChange={(e) => { setLocation(e.target.value); setPage(1) }}
              placeholder="e.g. Guntur, Telangana"
              className="fc-input"
            />
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label htmlFor="f-min" className="fc-label">Min ₹</label>
              <input
                id="f-min"
                type="number"
                min="0"
                value={minPrice}
                onChange={(e) => { setMinPrice(e.target.value); setPage(1) }}
                placeholder="0"
                className="fc-input"
              />
            </div>
            <div>
              <label htmlFor="f-max" className="fc-label">Max ₹</label>
              <input
                id="f-max"
                type="number"
                min="0"
                value={maxPrice}
                onChange={(e) => { setMaxPrice(e.target.value); setPage(1) }}
                placeholder="100000"
                className="fc-input"
              />
            </div>
          </div>

          <div>
            <label htmlFor="f-gender" className="fc-label">Gender</label>
            <select
              id="f-gender"
              value={gender}
              onChange={(e) => { setGender(e.target.value); setPage(1) }}
              className="fc-input"
            >
              <option value="">Any</option>
              <option value="female">Female</option>
              <option value="male">Male</option>
              <option value="mixed">Mixed (Flock)</option>
            </select>
          </div>

          <label className="flex items-center gap-2.5 text-sm font-medium text-ink cursor-pointer pt-1">
            <input
              type="checkbox"
              checked={verifiedOnly}
              onChange={(e) => { setVerifiedOnly(e.target.checked); setPage(1) }}
              className="h-4 w-4 rounded accent-forest"
            />
            Verified sellers only
          </label>
        </aside>

        {/* Results */}
        <div className="lg:col-span-9 space-y-5">
          {meta && (
            <p className="text-xs font-medium text-muted">
              Showing {listings.length} of {meta.total} listing{meta.total === 1 ? '' : 's'}
            </p>
          )}

          {isLoading ? (
            <LoadingSkeleton rows={6} cardGrid />
          ) : isError ? (
            <ErrorState onRetry={() => refetch()} />
          ) : listings.length === 0 ? (
            <EmptyState
              title="No matching listings found"
              description="Try widening your price range, clearing the breed filter, or exploring another category."
              action={<button type="button" onClick={clearFilters} className="fc-btn-primary">Reset Filters</button>}
            />
          ) : (
            <>
              <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-5">
                {listings.map((l) => (
                  <AnimalCard key={l.id} listing={l} onWishlistChange={() => refetch()} />
                ))}
              </div>

              {meta && (meta.total_pages ?? 1) > 1 && (
                <div className="flex items-center justify-center gap-3 pt-4">
                  <button
                    type="button"
                    disabled={!meta.has_prev}
                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                    className="fc-btn-secondary"
                  >
                    Previous
                  </button>
                  <span className="text-sm font-semibold text-ink">
                    Page {meta.page} of {meta.total_pages}
                  </span>
                  <button
                    type="button"
                    disabled={!meta.has_next}
                    onClick={() => setPage((p) => p + 1)}
                    className="fc-btn-secondary"
                  >
                    Next
                  </button>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  )
}
