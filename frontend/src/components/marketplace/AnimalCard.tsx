import React from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Heart, MapPin, Megaphone, ShieldCheck, ArrowRight } from 'lucide-react'
import { Listing } from '../../types'
import { FALLBACK_ANIMAL_IMAGE, formatINR, api } from '../../services/api'
import { useAuth } from '../../context/AuthContext'
import { useToast } from '../../context/ToastContext'
import { StatusBadge } from '../common/CommonUI'

interface AnimalCardProps {
  listing: Listing
  onWishlistChange?: () => void
}

export const AnimalCard: React.FC<AnimalCardProps> = ({ listing, onWishlistChange }) => {
  const { isAuthenticated } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()

  const handleWishlist = async (e: React.MouseEvent) => {
    e.preventDefault()
    e.stopPropagation()
    if (!isAuthenticated) {
      toast.info('Please log in to save animals to your wishlist.')
      navigate('/login')
      return
    }
    try {
      if (listing.is_wishlisted) {
        await api.delete(`/wishlist/${listing.id}`)
        toast.info('Removed from wishlist.')
      } else {
        await api.post('/wishlist', { listing_id: listing.id })
        toast.success('Saved to your wishlist!')
      }
      onWishlistChange?.()
    } catch {
      toast.error('Could not update wishlist.')
    }
  }

  const handleCardClick = () => {
    if (listing.active_ad_id) {
      api.post(`/advertisements/${listing.active_ad_id}/event`, { event_type: 'click' }).catch(() => {})
    }
  }

  return (
    <article className="fc-card overflow-hidden flex flex-col group transition hover:shadow-soft hover:-translate-y-0.5">
      <div className="relative aspect-[4/3] bg-gray-100 overflow-hidden">
        <Link to={`/listing/${listing.id}`} onClick={handleCardClick} className="block w-full h-full">
          <img
            src={listing.cover_image || FALLBACK_ANIMAL_IMAGE}
            alt={listing.title}
            loading="lazy"
            onError={(e) => {
              (e.currentTarget as HTMLImageElement).src = FALLBACK_ANIMAL_IMAGE
            }}
            className="w-full h-full object-cover transition duration-300 group-hover:scale-105"
          />
        </Link>

        <div className="absolute top-2.5 left-2.5 flex flex-wrap gap-1.5">
          {listing.is_featured && (
            <span className="inline-flex items-center gap-1 rounded-full bg-harvest text-ink px-2.5 py-0.5 text-[11px] font-bold shadow-sm">
              <Megaphone className="h-3 w-3" aria-hidden="true" /> Featured
            </span>
          )}
          {listing.is_demo_data && (
            <span className="rounded-full bg-ink/75 text-white px-2 py-0.5 text-[10px] font-semibold backdrop-blur-sm">
              Demo
            </span>
          )}
        </div>

        <button
          type="button"
          onClick={handleWishlist}
          aria-label={listing.is_wishlisted ? 'Remove from wishlist' : 'Save to wishlist'}
          className={`absolute top-2.5 right-2.5 h-9 w-9 rounded-full flex items-center justify-center shadow-sm transition ${
            listing.is_wishlisted
              ? 'bg-red-600 text-white'
              : 'bg-white/90 text-ink hover:bg-white hover:text-red-600'
          }`}
        >
          <Heart className={`h-4 w-4 ${listing.is_wishlisted ? 'fill-current' : ''}`} />
        </button>
      </div>

      <div className="p-4 flex flex-col flex-1 gap-2">
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            <p className="text-[11px] font-semibold uppercase tracking-wide text-agri-medium">
              {listing.category_name || 'Livestock'} · {listing.breed}
            </p>
            <Link to={`/listing/${listing.id}`} onClick={handleCardClick}>
              <h3 className="text-base font-bold text-ink line-clamp-1 hover:text-forest transition">
                {listing.title}
              </h3>
            </Link>
          </div>
          {listing.status !== 'active' && <StatusBadge status={listing.status} />}
        </div>

        <div className="flex items-center justify-between text-xs text-muted">
          <span className="inline-flex items-center gap-1 truncate">
            <MapPin className="h-3.5 w-3.5 text-earth shrink-0" aria-hidden="true" />
            {listing.city}, {listing.district}
          </span>
          {listing.age_label && <span className="shrink-0 font-medium">{listing.age_label}</span>}
        </div>

        {listing.seller && (
          <div className="flex items-center gap-1.5 text-xs text-muted">
            <span className="truncate">{listing.seller.farm_name || listing.seller.full_name}</span>
            {listing.seller.is_verified_seller && (
              <ShieldCheck className="h-3.5 w-3.5 text-agri shrink-0" aria-label="Verified seller" />
            )}
          </div>
        )}

        <div className="mt-auto pt-3 border-t border-gray-100 flex items-center justify-between gap-2">
          <div>
            <p className="text-lg font-extrabold text-forest leading-none">
              {formatINR(listing.price)}
            </p>
            <p className="text-[11px] text-muted mt-0.5">
              per {listing.unit_type} {listing.allow_multi_quantity && listing.available_quantity > 1 ? `· ${listing.available_quantity} left` : ''}
            </p>
          </div>
          <Link
            to={`/listing/${listing.id}`}
            onClick={handleCardClick}
            className="inline-flex items-center gap-1 rounded-xl bg-agri-soft text-forest hover:bg-forest hover:text-white px-3 py-2 text-xs font-bold transition"
          >
            View <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
        </div>
      </div>
    </article>
  )
}
