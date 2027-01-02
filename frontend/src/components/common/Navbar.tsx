import React, { useState } from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { Bell, ChevronDown, Globe, LogOut, Menu, RefreshCw, User, X, LayoutDashboard } from 'lucide-react'
import { Logo } from './Logo'
import { useAuth } from '../../context/AuthContext'
import { useI18n, Lang } from '../../context/I18nContext'
import { useToast } from '../../context/ToastContext'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../services/api'

export const Navbar: React.FC = () => {
  const { user, isAuthenticated, activeRole, logout, switchRole, hasRole } = useAuth()
  const { lang, setLang, t } = useI18n()
  const toast = useToast()
  const navigate = useNavigate()
  const [mobileOpen, setMobileOpen] = useState(false)
  const [profileOpen, setProfileOpen] = useState(false)

  const { data: notifRes } = useQuery({
    queryKey: ['nav-unread-notifications'],
    queryFn: async () => (await api.get('/notifications?unread_only=true&per_page=1')).data,
    enabled: isAuthenticated,
    refetchInterval: 30000,
  })
  const unreadCount = notifRes?.metadata?.unread_count || 0

  const dashboardHref =
    activeRole === 'admin' || activeRole === 'super_admin'
      ? '/admin'
      : activeRole === 'seller'
      ? '/seller'
      : '/buyer'

  const handleSwitchRole = async (target: string) => {
    try {
      const next = await switchRole(target)
      setProfileOpen(false)
      toast.success(`Switched to ${next.charAt(0).toUpperCase() + next.slice(1)} Dashboard`)
      navigate(`/${next}`)
    } catch {
      toast.error('Activate this role from your profile first.')
    }
  }

  const handleLogout = async () => {
    await logout()
    setProfileOpen(false)
    navigate('/')
    toast.info('You have been logged out.')
  }

  const navLinks = [
    { to: '/', label: t('nav.home') },
    { to: '/marketplace', label: t('nav.explore') },
    { to: '/birds', label: t('nav.birds') },
    { to: '/categories', label: t('nav.categories') },
    { to: '/how-it-works', label: t('nav.howItWorks') },
    { to: '/about', label: t('nav.about') },
    { to: '/contact', label: t('nav.contact') },
  ]

  return (
    <header className="sticky top-0 z-40 bg-white/95 backdrop-blur border-b border-gray-200/80">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16 gap-3">
          <Logo />

          <nav className="hidden lg:flex items-center gap-1" aria-label="Primary navigation">
            {navLinks.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                className={({ isActive }) =>
                  `px-3 py-2 rounded-lg text-sm font-medium transition ${
                    isActive
                      ? 'bg-agri-soft text-forest font-semibold'
                      : 'text-ink/80 hover:text-forest hover:bg-green-50'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="hidden md:flex items-center gap-2">
            {/* Language selector */}
            <label className="inline-flex items-center gap-1 text-xs font-medium text-muted bg-gray-50 border border-gray-200 rounded-lg px-2 py-1.5">
              <Globe className="h-3.5 w-3.5" aria-hidden="true" />
              <span className="sr-only">Language</span>
              <select
                value={lang}
                onChange={(e) => setLang(e.target.value as Lang)}
                className="bg-transparent text-xs font-semibold text-ink focus:outline-none cursor-pointer"
                aria-label="Select language"
              >
                <option value="en">EN</option>
                <option value="te">తెలుగు</option>
                <option value="hi">हिन्दी</option>
              </select>
            </label>

            {isAuthenticated && user ? (
              <>
                <Link
                  to={activeRole === 'seller' ? '/seller/notifications' : '/buyer/notifications'}
                  aria-label={`Notifications (${unreadCount} unread)`}
                  className="relative p-2 rounded-xl text-ink/80 hover:bg-green-50 hover:text-forest transition"
                >
                  <Bell className="h-5 w-5" />
                  {unreadCount > 0 && (
                    <span className="absolute top-1 right-1 h-4 min-w-[16px] px-1 rounded-full bg-red-600 text-white text-[10px] font-bold flex items-center justify-center">
                      {unreadCount > 9 ? '9+' : unreadCount}
                    </span>
                  )}
                </Link>

                <div className="relative">
                  <button
                    type="button"
                    onClick={() => setProfileOpen((v) => !v)}
                    aria-expanded={profileOpen}
                    className="inline-flex items-center gap-2 rounded-xl border border-gray-200 bg-white px-3 py-1.5 text-sm font-semibold text-ink hover:bg-gray-50 transition"
                  >
                    <span className="h-7 w-7 rounded-full bg-forest text-white flex items-center justify-center text-xs font-bold">
                      {user.full_name.charAt(0).toUpperCase()}
                    </span>
                    <span className="max-w-[120px] truncate">{user.full_name.split(' ')[0]}</span>
                    <ChevronDown className="h-4 w-4 text-muted" />
                  </button>

                  {profileOpen && (
                    <div
                      className="absolute right-0 mt-2 w-60 rounded-2xl bg-white shadow-soft border border-gray-200 py-2 z-50"
                      onMouseLeave={() => setProfileOpen(false)}
                    >
                      <div className="px-4 py-2 border-b border-gray-100">
                        <p className="text-sm font-bold text-ink truncate">{user.full_name}</p>
                        <p className="text-xs text-muted capitalize">Active: {activeRole?.replace('_', ' ')}</p>
                      </div>
                      <Link
                        to={dashboardHref}
                        onClick={() => setProfileOpen(false)}
                        className="flex items-center gap-2.5 px-4 py-2 text-sm text-ink hover:bg-green-50"
                      >
                        <LayoutDashboard className="h-4 w-4 text-forest" /> Dashboard
                      </Link>
                      <Link
                        to={
                          activeRole === 'admin' || activeRole === 'super_admin'
                            ? '/admin/profile'
                            : activeRole === 'seller'
                            ? '/seller/profile'
                            : '/buyer/profile'
                        }
                        onClick={() => setProfileOpen(false)}
                        className="flex items-center gap-2.5 px-4 py-2 text-sm text-ink hover:bg-green-50"
                      >
                        <User className="h-4 w-4 text-forest" /> Profile & Settings
                      </Link>
                      {hasRole('buyer') && activeRole !== 'buyer' && (
                        <button
                          type="button"
                          onClick={() => handleSwitchRole('buyer')}
                          className="w-full flex items-center gap-2.5 px-4 py-2 text-sm text-ink hover:bg-green-50"
                        >
                          <RefreshCw className="h-4 w-4 text-agri" /> Switch to Buyer
                        </button>
                      )}
                      {hasRole('seller') && activeRole !== 'seller' && (
                        <button
                          type="button"
                          onClick={() => handleSwitchRole('seller')}
                          className="w-full flex items-center gap-2.5 px-4 py-2 text-sm text-ink hover:bg-green-50"
                        >
                          <RefreshCw className="h-4 w-4 text-agri" /> Switch to Seller
                        </button>
                      )}
                      {(hasRole('admin') || hasRole('super_admin')) && activeRole !== 'admin' && (
                        <button
                          type="button"
                          onClick={() => handleSwitchRole('admin')}
                          className="w-full flex items-center gap-2.5 px-4 py-2 text-sm text-ink hover:bg-green-50"
                        >
                          <RefreshCw className="h-4 w-4 text-earth" /> Switch to Admin
                        </button>
                      )}
                      <div className="border-t border-gray-100 mt-1 pt-1">
                        <button
                          type="button"
                          onClick={handleLogout}
                          className="w-full flex items-center gap-2.5 px-4 py-2 text-sm text-red-700 hover:bg-red-50"
                        >
                          <LogOut className="h-4 w-4" /> {t('common.logout')}
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              </>
            ) : (
              <>
                <Link to="/login" className="px-3.5 py-2 rounded-xl text-sm font-semibold text-forest hover:bg-green-50 transition">
                  {t('nav.login')}
                </Link>
                <Link to="/register" className="fc-btn-secondary py-2 px-3.5">
                  {t('nav.register')}
                </Link>
                <Link to="/register?role=seller" className="fc-btn-primary py-2 px-4">
                  {t('nav.sellAnimal')}
                </Link>
              </>
            )}
          </div>

          <button
            type="button"
            onClick={() => setMobileOpen((v) => !v)}
            aria-label={mobileOpen ? 'Close menu' : 'Open menu'}
            aria-expanded={mobileOpen}
            className="lg:hidden p-2 rounded-xl text-ink hover:bg-gray-100"
          >
            {mobileOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
          </button>
        </div>
      </div>

      {/* Mobile drawer menu */}
      {mobileOpen && (
        <div className="lg:hidden border-t border-gray-200 bg-white px-4 py-4 space-y-2 shadow-soft">
          {navLinks.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `block px-3.5 py-2.5 rounded-xl text-sm font-medium ${
                  isActive ? 'bg-agri-soft text-forest font-semibold' : 'text-ink hover:bg-gray-50'
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
          <div className="pt-3 border-t border-gray-100 flex flex-col gap-2">
            {isAuthenticated ? (
              <>
                <Link to={dashboardHref} onClick={() => setMobileOpen(false)} className="fc-btn-primary w-full">
                  Open Dashboard
                </Link>
                <button type="button" onClick={handleLogout} className="fc-btn-secondary w-full">
                  Logout
                </button>
              </>
            ) : (
              <>
                <Link to="/login" onClick={() => setMobileOpen(false)} className="fc-btn-secondary w-full">
                  {t('nav.login')}
                </Link>
                <Link to="/register?role=seller" onClick={() => setMobileOpen(false)} className="fc-btn-primary w-full">
                  {t('nav.sellAnimal')}
                </Link>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  )
}
