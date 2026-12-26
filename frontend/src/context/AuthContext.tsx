import React, { createContext, useContext, useState, useEffect, useCallback } from 'react'
import { api } from '../services/api'
import { User } from '../types'

interface AuthCtx {
  user: User | null
  activeRole: string | null
  loading: boolean
  isAuthenticated: boolean
  setSession: (token: string, user: User, activeRole: string) => void
  refreshUser: () => Promise<void>
  logout: () => Promise<void>
  switchRole: (role: string) => Promise<string>
  activateRole: (role: string, farmName?: string) => Promise<string>
  hasRole: (role: string) => boolean
}

const AuthContext = createContext<AuthCtx>({
  user: null,
  activeRole: null,
  loading: true,
  isAuthenticated: false,
  setSession: () => {},
  refreshUser: async () => {},
  logout: async () => {},
  switchRole: async () => 'buyer',
  activateRole: async () => 'buyer',
  hasRole: () => false,
})

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null)
  const [activeRole, setActiveRole] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  const setSession = useCallback((token: string, u: User, role: string) => {
    localStorage.setItem('fc_token', token)
    setUser(u)
    setActiveRole(role)
  }, [])

  const clearSession = useCallback(() => {
    localStorage.removeItem('fc_token')
    setUser(null)
    setActiveRole(null)
  }, [])

  const refreshUser = useCallback(async () => {
    const token = localStorage.getItem('fc_token')
    if (!token) {
      setLoading(false)
      return
    }
    try {
      const res = await api.get('/auth/me')
      if (res.data?.success && res.data.data?.user) {
        setUser(res.data.data.user)
        setActiveRole(res.data.data.active_role)
      } else {
        clearSession()
      }
    } catch {
      clearSession()
    } finally {
      setLoading(false)
    }
  }, [clearSession])

  useEffect(() => {
    refreshUser()
  }, [refreshUser])

  const logout = useCallback(async () => {
    try {
      await api.post('/auth/logout')
    } catch {
      // Ignore network errors on logout
    }
    clearSession()
  }, [clearSession])

  const switchRole = useCallback(
    async (role: string) => {
      const res = await api.post('/auth/switch-role', { role })
      const d = res.data.data
      setSession(d.token, d.user, d.active_role)
      return d.active_role as string
    },
    [setSession]
  )

  const activateRole = useCallback(
    async (role: string, farmName?: string) => {
      const res = await api.post('/auth/activate-role', { role, farm_name: farmName })
      const d = res.data.data
      setSession(d.token, d.user, d.active_role)
      return d.active_role as string
    },
    [setSession]
  )

  const hasRole = useCallback(
    (role: string) => Boolean(user?.roles?.includes(role)),
    [user]
  )

  return (
    <AuthContext.Provider
      value={{
        user,
        activeRole,
        loading,
        isAuthenticated: Boolean(user),
        setSession,
        refreshUser,
        logout,
        switchRole,
        activateRole,
        hasRole,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)
