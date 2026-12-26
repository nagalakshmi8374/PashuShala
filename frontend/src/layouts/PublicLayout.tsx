import React from 'react'
import { Navbar } from '../components/common/Navbar'
import { Footer } from '../components/common/Footer'
import { DevModeBanner } from '../components/common/CommonUI'

export const PublicLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <div className="min-h-screen flex flex-col bg-canvas">
    <DevModeBanner />
    <Navbar />
    <main className="flex-1">{children}</main>
    <Footer />
  </div>
)
