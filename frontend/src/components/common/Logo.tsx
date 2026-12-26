import React from 'react'
import { Link } from 'react-router-dom'
import { Sprout } from 'lucide-react'

export const Logo: React.FC<{ dark?: boolean; compact?: boolean }> = ({ dark = false, compact = false }) => (
  <Link to="/" className="inline-flex items-center gap-2.5 group focus-visible:outline-offset-4 rounded-lg">
    <span className={`inline-flex h-9 w-9 items-center justify-center rounded-xl ${dark ? 'bg-harvest text-forest-dark' : 'bg-forest text-white'} shadow-sm transition group-hover:scale-105`}>
      <Sprout className="h-5 w-5" aria-hidden="true" />
    </span>
    {!compact && (
      <span className="flex flex-col leading-tight">
        <span className={`text-lg font-extrabold tracking-tight ${dark ? 'text-white' : 'text-forest'}`}>
          Farm<span className={dark ? 'text-harvest' : 'text-agri'}>Connect</span>
        </span>
        <span className={`text-[10px] font-medium tracking-wide uppercase ${dark ? 'text-green-200/80' : 'text-muted'}`}>
          Rural Trade Marketplace
        </span>
      </span>
    )}
  </Link>
)
