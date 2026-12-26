import React from 'react'
import { Link } from 'react-router-dom'
import { AlertTriangle, Lock, Wrench } from 'lucide-react'

export const UnauthorizedPage: React.FC = () => (
  <div className="min-h-[65vh] flex items-center justify-center px-4">
    <div className="fc-card p-10 max-w-md text-center space-y-4">
      <div className="h-14 w-14 rounded-2xl bg-red-50 text-red-700 flex items-center justify-center mx-auto">
        <Lock className="h-7 w-7" />
      </div>
      <h1 className="text-2xl font-extrabold text-ink">Access Restricted</h1>
      <p className="text-sm text-muted">You do not have permission to view this area. Switch roles or sign in with an authorized account.</p>
      <div className="flex justify-center gap-3 pt-2">
        <Link to="/" className="fc-btn-secondary">Go Home</Link>
        <Link to="/login" className="fc-btn-primary">Sign In</Link>
      </div>
    </div>
  </div>
)

export const NotFoundPage: React.FC = () => (
  <div className="min-h-[65vh] flex items-center justify-center px-4">
    <div className="fc-card p-10 max-w-md text-center space-y-4">
      <div className="h-14 w-14 rounded-2xl bg-amber-50 text-amber-700 flex items-center justify-center mx-auto">
        <AlertTriangle className="h-7 w-7" />
      </div>
      <h1 className="text-3xl font-extrabold text-ink">404</h1>
      <p className="text-sm text-muted">The page you are looking for does not exist or has moved.</p>
      <div className="flex justify-center gap-3 pt-2">
        <Link to="/" className="fc-btn-primary">Back to Home</Link>
        <Link to="/marketplace" className="fc-btn-secondary">Explore Animals</Link>
      </div>
    </div>
  </div>
)

export const MaintenancePage: React.FC = () => (
  <div className="min-h-[65vh] flex items-center justify-center px-4">
    <div className="fc-card p-10 max-w-md text-center space-y-4">
      <div className="h-14 w-14 rounded-2xl bg-green-50 text-forest flex items-center justify-center mx-auto">
        <Wrench className="h-7 w-7" />
      </div>
      <h1 className="text-2xl font-extrabold text-ink">Scheduled Maintenance</h1>
      <p className="text-sm text-muted">FarmConnect is undergoing brief improvements. Please check back shortly.</p>
    </div>
  </div>
)
