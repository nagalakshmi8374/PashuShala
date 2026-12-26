import React from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api, FALLBACK_ANIMAL_IMAGE } from '../../services/api'
import { Category } from '../../types'
import { LoadingSkeleton } from '../../components/common/CommonUI'

export const CategoriesPage: React.FC = () => {
  const { data: categories = [], isLoading } = useQuery<Category[]>({
    queryKey: ['public-categories'],
    queryFn: async () => (await api.get('/categories')).data.data,
  })

  const grouped = categories.reduce<Record<string, Category[]>>((acc, c) => {
    const g = c.group_name || 'Other'
    if (!acc[g]) acc[g] = []
    acc[g].push(c)
    return acc
  }, {})

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-10">
      <div>
        <h1 className="text-3xl font-extrabold text-ink">Animal & Bird Categories</h1>
        <p className="text-sm text-muted mt-1">
          All categories are admin-managed and limited to legally permitted domesticated farm species.
        </p>
      </div>

      {isLoading ? (
        <LoadingSkeleton rows={6} cardGrid />
      ) : (
        Object.entries(grouped).map(([group, cats]) => (
          <section key={group} className="space-y-4">
            <h2 className="text-xl font-bold text-forest border-b border-gray-200 pb-2">{group}</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
              {cats.map((c) => (
                <Link key={c.id} to={`/categories/${c.slug}`} className="fc-card overflow-hidden group hover:shadow-soft transition">
                  <div className="aspect-[4/3] bg-gray-100 overflow-hidden">
                    <img
                      src={c.image_url || FALLBACK_ANIMAL_IMAGE}
                      alt={c.name}
                      onError={(e) => { (e.currentTarget as HTMLImageElement).src = FALLBACK_ANIMAL_IMAGE }}
                      className="w-full h-full object-cover group-hover:scale-105 transition duration-300"
                    />
                  </div>
                  <div className="p-4">
                    <h3 className="text-base font-bold text-ink group-hover:text-forest">{c.name}</h3>
                    {c.description && <p className="text-xs text-muted mt-1 line-clamp-2">{c.description}</p>}
                    <p className="text-xs font-semibold text-agri-medium mt-2">
                      {c.active_listing_count ?? 0} available
                    </p>
                  </div>
                </Link>
              ))}
            </div>
          </section>
        ))
      )}
    </div>
  )
}
