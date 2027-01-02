import React, { useState } from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import {
  Bell,
  ChevronRight,
  LogOut,
  Menu,
  RefreshCw,
  X,
  Home,
} from 'lucide-react'
import { Logo } from '../components/common/Logo'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { useQuery } from '@tanstack/react-query'
import { api } from '../services/api'

export interface SidebarItem {
  label: string
  to: string
  icon: React.ReactNode
  end?: boolean
  badge?: number
}

interface DashboardLayoutProps {
  role: 'buyer' | 'seller' | 'admin'
  title: string
  items: SidebarItem[]
  children: React.ReactNode
}

export const DashboardLayout: React.FC<DashboardLayoutProps> = ({ role, title, items, children }) => {
  const { user, logout, switchRole, hasRole } = useAuth()
  const isDualRole = hasRole('buyer') && hasRole('seller')
  const toast = useToast()
  const navigate = useNavigate()
  const [sidebarOpen, setSidebarOpen] = useState(false)

  const { data: notifRes } = useQuery({
    queryKey: ['dash-unread-notifs'],
    queryFn: async () => (await api.get('/notifications?unread_only=true&per_page=1')).data,
    refetchInterval: 25000,
  })
  const unread = notifRes?.metadata?.unread_count || 0

  const handleRoleAction = async (target: 'buyer' | 'seller') => {
    try {
      await switchRole(target)
      toast.success(`Switched to ${target.charAt(0).toUpperCase() + target.slice(1)} Dashboard`)
      navigate(`/${target}`)
    } catch {
      toast.error(`Unable to switch to ${target} dashboard.`)
    }
  }

  const handleLogout = async () => {
    await logout()
    navigate('/')
  }

  const roleBadgeStyle =
    role === 'admin'
      ? 'bg-harvest/20 text-harvest border-harvest/30'
      : role === 'seller'
      ? 'bg-green-400/20 text-green-100 border-green-300/30'
      : 'bg-white/15 text-white border-white/25'

  const SidebarContent = (
    <div className="flex flex-col h-full bg-forest text-green-50">
      <div className="px-5 py-5 border-b border-green-800/80 flex items-center justify-between">
        <Logo dark />
        <button
          type="button"
          onClick={() => setSidebarOpen(false)}
          className="lg:hidden p-1.5 rounded-lg text-green-100 hover:bg-green-800"
          aria-label="Close navigation"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="px-5 py-3 border-b border-green-800/60">
        <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wider ${roleBadgeStyle}`}>
          {role} Dashboard
        </span>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1" aria-label={`${role} sidebar navigation`}>
        {items.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) =>
              `flex items-center justify-between gap-2.5 px-3.5 py-2.5 rounded-xl text-sm font-medium transition ${
                isActive
                  ? 'bg-white text-forest font-bold shadow-sm'
                  : 'text-green-100/90 hover:bg-green-800/70 hover:text-white'
              }`
            }
          >
            <span className="flex items-center gap-3 min-w-0">
              <span className="shrink-0">{item.icon}</span>
              <span className="truncate">{item.label}</span>
            </span>
            {item.badge !== undefined && item.badge > 0 && (
              <span className="rounded-full bg-harvest text-ink text-[10px] font-bold px-2 py-0.5">
                {item.badge}
              </span>
            )}
          </NavLink>
        ))}
      </nav>

      <div className="p-3 border-t border-green-800/80 space-y-1.5">
        {role !== 'admin' && isDualRole && (
          <button
            type="button"
            onClick={() => handleRoleAction(role === 'buyer' ? 'seller' : 'buyer')}
            className="w-full flex items-center gap-2.5 px-3.5 py-2.5 rounded-xl text-sm font-semibold bg-green-800/80 text-white hover:bg-green-700 transition"
          >
            <RefreshCw className="h-4 w-4 text-harvest" />
            {role === 'buyer' ? 'Switch to Seller' : 'Switch to Buyer'}
          </button>
        )}
        <Link
          to="/"
          className="flex items-center gap-2.5 px-3.5 py-2 rounded-xl text-sm text-green-100/90 hover:bg-green-800/60"
        >
          <Home className="h-4 w-4" /> Public Marketplace
        </Link>
        <button
          type="button"
          onClick={handleLogout}
          className="w-full flex items-center gap-2.5 px-3.5 py-2 rounded-xl text-sm text-red-200 hover:bg-red-900/40"
        >
          <LogOut className="h-4 w-4" /> Logout
        </button>
      </div>
    </div>
  )

  return (
    <div className="min-h-screen bg-canvas flex">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 sticky top-0 h-screen">{SidebarContent}</aside>

      {/* Mobile Sidebar Overlay */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="w-72 max-w-[85vw] h-full shadow-xl">{SidebarContent}</div>
          <button
            type="button"
            aria-label="Close sidebar overlay"
            className="flex-1 bg-black/45"
            onClick={() => setSidebarOpen(false)}
          />
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="sticky top-0 z-30 h-16 bg-white/95 backdrop-blur border-b border-gray-200/80 px-4 sm:px-6 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation menu"
              className="lg:hidden p-2 rounded-xl text-ink hover:bg-gray-100"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="min-w-0">
              <div className="hidden sm:flex items-center gap-1 text-[11px] font-medium text-muted">
                <span>FarmConnect</span>
                <ChevronRight className="h-3 w-3" />
                <span className="capitalize">{role}</span>
              </div>
              <h1 className="text-base sm:text-lg font-extrabold text-ink truncate">{title}</h1>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            {role !== 'admin' && (
              <Link
                to={`/${role}/notifications`}
                aria-label={`Notifications (${unread} unread)`}
                className="relative p-2 rounded-xl text-ink hover:bg-green-50"
              >
                <Bell className="h-5 w-5" />
                {unread > 0 && (
                  <span className="absolute top-1 right-1 h-4 min-w-[16px] px-1 rounded-full bg-red-600 text-white text-[10px] font-bold flex items-center justify-center">
                    {unread}
                  </span>
                )}
              </Link>
            )}
            <Link
              to={`/${role}/profile`}
              title="Open profile"
              aria-label={`Open profile for ${user?.full_name || 'user'}`}
              className="flex items-center gap-2 ml-1 pl-3 pr-2 py-1.5 rounded-xl border-l border-gray-200 hover:bg-green-50 transition cursor-pointer focus-visible:outline-forest"
            >
              <span className="h-8 w-8 rounded-full bg-forest text-white flex items-center justify-center text-xs font-bold shrink-0">
                {user?.full_name?.charAt(0)?.toUpperCase() || 'U'}
              </span>
              <div className="hidden sm:block leading-tight">
                <p className="text-xs font-bold text-ink max-w-[140px] truncate">{user?.full_name}</p>
                <p className="text-[10px] text-muted capitalize">{role}</p>
              </div>
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1440px] w-full mx-auto">{children}</main>
      </div>
    </div>
  )
}
