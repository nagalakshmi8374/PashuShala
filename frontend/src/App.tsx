import React from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import {
  LayoutDashboard,
  Search,
  Heart,
  ShoppingCart,
  ClipboardList,
  ShoppingBag,
  CreditCard,
  MessageSquare,
  Bell,
  Star,
  AlertTriangle,
  User,
  HelpCircle,
  PlusCircle,
  Package,
  Boxes,
  Wallet,
  Megaphone,
  Users,
  ShieldCheck,
  FolderTree,
  CheckSquare,
  BadgePercent,
  RotateCcw,
  ShieldAlert,
  BarChart3,
  Download,
  Settings,
  ScrollText,
  Send,
} from 'lucide-react'
import { useAuth } from './context/AuthContext'
import { PageLoader } from './components/common/CommonUI'
import { PublicLayout } from './layouts/PublicLayout'
import { DashboardLayout, SidebarItem } from './layouts/DashboardLayout'

import { HomePage } from './pages/public/HomePage'
import { MarketplacePage } from './pages/public/MarketplacePage'
import { ListingDetailPage } from './pages/public/ListingDetailPage'
import { CategoriesPage } from './pages/public/CategoriesPage'
import { AboutPage, ContactPage, FaqPage, HowItWorksPage, PolicyPage } from './pages/public/InfoPages'
import { LoginPage } from './pages/auth/LoginPage'
import { RegisterPage } from './pages/auth/RegisterPage'
import { ForgotPasswordPage, ResetPasswordPage } from './pages/auth/ForgotResetPages'
import { MaintenancePage, NotFoundPage, UnauthorizedPage } from './pages/system/SystemPages'

import {
  BuyerCartPage,
  BuyerOrdersPage,
  BuyerOverviewPage,
  BuyerPaymentsPage,
  BuyerPurchaseRequestsPage,
  BuyerWishlistPage,
} from './pages/buyer/BuyerPages'
import {
  AddListingPage,
  SellerAdsPage,
  SellerEarningsPage,
  SellerInventoryPage,
  SellerListingsPage,
  SellerOrdersPage,
  SellerOverviewPage,
  SellerRequestsPage,
  SellerSettlementsPage,
} from './pages/seller/SellerPages'
import {
  AdminAdsPage,
  AdminAnnouncementsPage,
  AdminAuditLogsPage,
  AdminCategoriesPage,
  AdminCommissionsPage,
  AdminComplaintsPage,
  AdminFraudReportsPage,
  AdminListingsPage,
  AdminOrdersPage,
  AdminOverviewPage,
  AdminPaymentsPage,
  AdminRefundsPage,
  AdminReportsPage,
  AdminReviewsPage,
  AdminSettingsPage,
  AdminSettlementsPage,
  AdminUsersPage,
  AdminVerificationsPage,
} from './pages/admin/AdminPages'

import { OrderDetailPage } from './pages/shared/OrderDetailPage'
import { MessagesPage } from './pages/shared/MessagesPage'
import { NotificationsPage } from './pages/shared/NotificationsPage'
import { ProfilePage } from './pages/shared/ProfilePage'
import { ReviewsPage } from './pages/shared/ReviewsPage'
import { ComplaintsPage } from './pages/shared/ComplaintsPage'

const ProtectedRoute: React.FC<{ roles: string[]; children: React.ReactNode }> = ({ roles, children }) => {
  const { isAuthenticated, loading, user } = useAuth()
  if (loading) return <PageLoader />
  if (!isAuthenticated || !user) return <Navigate to="/login" replace />
  const allowed = roles.some((r) => user.roles.includes(r))
  if (!allowed) return <Navigate to="/unauthorized" replace />
  return <>{children}</>
}

const BUYER_NAV: SidebarItem[] = [
  { label: 'Overview', to: '/buyer', icon: <LayoutDashboard className="h-4 w-4" />, end: true },
  { label: 'Explore', to: '/buyer/explore', icon: <Search className="h-4 w-4" /> },
  { label: 'Wishlist', to: '/buyer/wishlist', icon: <Heart className="h-4 w-4" /> },
  { label: 'Cart', to: '/buyer/cart', icon: <ShoppingCart className="h-4 w-4" /> },
  { label: 'Purchase Requests', to: '/buyer/purchase-requests', icon: <ClipboardList className="h-4 w-4" /> },
  { label: 'My Orders', to: '/buyer/orders', icon: <ShoppingBag className="h-4 w-4" /> },
  { label: 'Payments', to: '/buyer/payments', icon: <CreditCard className="h-4 w-4" /> },
  { label: 'Messages', to: '/buyer/messages', icon: <MessageSquare className="h-4 w-4" /> },
  { label: 'Notifications', to: '/buyer/notifications', icon: <Bell className="h-4 w-4" /> },
  { label: 'Reviews', to: '/buyer/reviews', icon: <Star className="h-4 w-4" /> },
  { label: 'Complaints', to: '/buyer/complaints', icon: <AlertTriangle className="h-4 w-4" /> },
  { label: 'Profile', to: '/buyer/profile', icon: <User className="h-4 w-4" /> },
  { label: 'Support', to: '/buyer/support', icon: <HelpCircle className="h-4 w-4" /> },
]

const SELLER_NAV: SidebarItem[] = [
  { label: 'Overview', to: '/seller', icon: <LayoutDashboard className="h-4 w-4" />, end: true },
  { label: 'Add Listing', to: '/seller/listings/new', icon: <PlusCircle className="h-4 w-4" /> },
  { label: 'My Listings', to: '/seller/listings', icon: <Package className="h-4 w-4" />, end: true },
  { label: 'Inventory', to: '/seller/inventory', icon: <Boxes className="h-4 w-4" /> },
  { label: 'Purchase Requests', to: '/seller/purchase-requests', icon: <ClipboardList className="h-4 w-4" /> },
  { label: 'Orders', to: '/seller/orders', icon: <ShoppingBag className="h-4 w-4" /> },
  { label: 'Earnings', to: '/seller/earnings', icon: <Wallet className="h-4 w-4" /> },
  { label: 'Settlements', to: '/seller/settlements', icon: <CreditCard className="h-4 w-4" /> },
  { label: 'Advertisements', to: '/seller/advertisements', icon: <Megaphone className="h-4 w-4" /> },
  { label: 'Messages', to: '/seller/messages', icon: <MessageSquare className="h-4 w-4" /> },
  { label: 'Reviews', to: '/seller/reviews', icon: <Star className="h-4 w-4" /> },
  { label: 'Notifications', to: '/seller/notifications', icon: <Bell className="h-4 w-4" /> },
  { label: 'Farm Profile', to: '/seller/profile', icon: <User className="h-4 w-4" /> },
  { label: 'Support', to: '/seller/support', icon: <HelpCircle className="h-4 w-4" /> },
]

const ADMIN_NAV: SidebarItem[] = [
  { label: 'Overview', to: '/admin', icon: <LayoutDashboard className="h-4 w-4" />, end: true },
  { label: 'Users', to: '/admin/users', icon: <Users className="h-4 w-4" /> },
  { label: 'Buyers', to: '/admin/buyers', icon: <Users className="h-4 w-4" /> },
  { label: 'Sellers', to: '/admin/sellers', icon: <Users className="h-4 w-4" /> },
  { label: 'Verifications', to: '/admin/verifications', icon: <ShieldCheck className="h-4 w-4" /> },
  { label: 'Categories', to: '/admin/categories', icon: <FolderTree className="h-4 w-4" /> },
  { label: 'Listing Approvals', to: '/admin/listings/pending', icon: <CheckSquare className="h-4 w-4" /> },
  { label: 'All Listings', to: '/admin/listings', icon: <Package className="h-4 w-4" />, end: true },
  { label: 'Orders', to: '/admin/orders', icon: <ShoppingBag className="h-4 w-4" /> },
  { label: 'Payments', to: '/admin/payments', icon: <CreditCard className="h-4 w-4" /> },
  { label: 'Commissions (10%)', to: '/admin/commissions', icon: <BadgePercent className="h-4 w-4" /> },
  { label: 'Settlements', to: '/admin/settlements', icon: <Wallet className="h-4 w-4" /> },
  { label: 'Refunds', to: '/admin/refunds', icon: <RotateCcw className="h-4 w-4" /> },
  { label: 'Advertisements', to: '/admin/advertisements', icon: <Megaphone className="h-4 w-4" /> },
  { label: 'Reviews', to: '/admin/reviews', icon: <Star className="h-4 w-4" /> },
  { label: 'Complaints', to: '/admin/complaints', icon: <AlertTriangle className="h-4 w-4" /> },
  { label: 'Fraud Reports', to: '/admin/fraud-reports', icon: <ShieldAlert className="h-4 w-4" /> },
  { label: 'Announcements', to: '/admin/announcements', icon: <Send className="h-4 w-4" /> },
  { label: 'Analytics', to: '/admin/analytics', icon: <BarChart3 className="h-4 w-4" /> },
  { label: 'CSV Reports', to: '/admin/reports', icon: <Download className="h-4 w-4" /> },
  { label: 'Platform Settings', to: '/admin/settings', icon: <Settings className="h-4 w-4" /> },
  { label: 'Audit Logs', to: '/admin/audit-logs', icon: <ScrollText className="h-4 w-4" /> },
]

export default function App() {
  return (
    <Routes>
      {/* Public Website */}
      <Route path="/" element={<PublicLayout><HomePage /></PublicLayout>} />
      <Route path="/marketplace" element={<PublicLayout><MarketplacePage /></PublicLayout>} />
      <Route path="/search" element={<PublicLayout><MarketplacePage /></PublicLayout>} />
      <Route path="/animals" element={<PublicLayout><MarketplacePage defaultGroup="Dairy Animals" heading="Dairy & Farm Animals" /></PublicLayout>} />
      <Route path="/birds" element={<PublicLayout><MarketplacePage defaultGroup="Poultry" heading="Poultry & Permitted Birds" /></PublicLayout>} />
      <Route path="/categories" element={<PublicLayout><CategoriesPage /></PublicLayout>} />
      <Route path="/categories/:slug" element={<PublicLayout><MarketplacePage /></PublicLayout>} />
      <Route path="/listing/:id" element={<PublicLayout><ListingDetailPage /></PublicLayout>} />
      <Route path="/how-it-works" element={<PublicLayout><HowItWorksPage /></PublicLayout>} />
      <Route path="/about" element={<PublicLayout><AboutPage /></PublicLayout>} />
      <Route path="/contact" element={<PublicLayout><ContactPage /></PublicLayout>} />
      <Route path="/faq" element={<PublicLayout><FaqPage /></PublicLayout>} />
      <Route path="/terms" element={<PublicLayout><PolicyPage title="Terms & Conditions" sections={[{ heading: 'Marketplace Role', body: 'FarmConnect connects buyers and sellers of legally permitted farm animals, livestock, poultry, and birds.' }, { heading: 'Commission', body: 'Eligible completed animal sales incur a fixed 10% platform commission. Sellers receive 90% before applicable statutory deductions.' }]} /></PublicLayout>} />
      <Route path="/privacy" element={<PublicLayout><PolicyPage title="Privacy Policy" sections={[{ heading: 'Data Protection', body: 'Private contact numbers and exact farm collection addresses are shielded from public listings and shared only when authorized for confirmed transactions.' }]} /></PublicLayout>} />
      <Route path="/refund-policy" element={<PublicLayout><PolicyPage title="Refund Policy" sections={[{ heading: 'Eligibility', body: 'Refund requests are reviewed by administrators with settlement-aware commission reversal. Duplicate refunds are blocked by idempotency keys.' }]} /></PublicLayout>} />
      <Route path="/cancellation-policy" element={<PublicLayout><PolicyPage title="Cancellation Policy" sections={[{ heading: '₹500 Configurable Fee', body: 'Unpaid orders cancel at ₹0 fee. Failed payments and seller-caused cancellations never incur the fee. Eligible buyer-initiated cancellations after payment require explicit acceptance before confirmation.' }]} /></PublicLayout>} />
      <Route path="/animal-welfare" element={<PublicLayout><PolicyPage title="Animal Welfare & Prohibited Species Policy" sections={[{ heading: 'Permitted Species Only', body: 'Only legally permitted domesticated farm animals, livestock, poultry, and birds may be listed. Protected wildlife, animal fighting content, and fraudulent ownership claims are strictly prohibited.' }, { heading: 'Seller Responsibility', body: 'Sellers must disclose accurate information and comply with applicable Indian animal welfare and transport regulations.' }]} /></PublicLayout>} />

      {/* Authentication */}
      <Route path="/login" element={<PublicLayout><LoginPage /></PublicLayout>} />
      <Route path="/register" element={<PublicLayout><RegisterPage /></PublicLayout>} />
      <Route path="/verify-otp" element={<PublicLayout><LoginPage /></PublicLayout>} />
      <Route path="/forgot-password" element={<PublicLayout><ForgotPasswordPage /></PublicLayout>} />
      <Route path="/reset-password" element={<PublicLayout><ResetPasswordPage /></PublicLayout>} />

      {/* Buyer Dashboard */}
      <Route path="/buyer" element={<ProtectedRoute roles={['buyer', 'admin', 'super_admin']}><DashboardLayout role="buyer" title="Buyer Overview" items={BUYER_NAV}><BuyerOverviewPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/buyer/explore" element={<ProtectedRoute roles={['buyer', 'admin', 'super_admin']}><DashboardLayout role="buyer" title="Explore Marketplace" items={BUYER_NAV}><MarketplacePage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/buyer/wishlist" element={<ProtectedRoute roles={['buyer', 'admin', 'super_admin']}><DashboardLayout role="buyer" title="Saved Wishlist" items={BUYER_NAV}><BuyerWishlistPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/buyer/cart" element={<ProtectedRoute roles={['buyer', 'admin', 'super_admin']}><DashboardLayout role="buyer" title="My Cart" items={BUYER_NAV}><BuyerCartPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/buyer/purchase-requests" element={<ProtectedRoute roles={['buyer', 'admin', 'super_admin']}><DashboardLayout role="buyer" title="Purchase Requests" items={BUYER_NAV}><BuyerPurchaseRequestsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/buyer/orders" element={<ProtectedRoute roles={['buyer', 'admin', 'super_admin']}><DashboardLayout role="buyer" title="My Orders" items={BUYER_NAV}><BuyerOrdersPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/buyer/orders/:id" element={<ProtectedRoute roles={['buyer', 'admin', 'super_admin']}><DashboardLayout role="buyer" title="Order Details" items={BUYER_NAV}><OrderDetailPage role="buyer" /></DashboardLayout></ProtectedRoute>} />
      <Route path="/buyer/payments" element={<ProtectedRoute roles={['buyer', 'admin', 'super_admin']}><DashboardLayout role="buyer" title="Payment History" items={BUYER_NAV}><BuyerPaymentsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/buyer/messages" element={<ProtectedRoute roles={['buyer', 'admin', 'super_admin']}><DashboardLayout role="buyer" title="Messages" items={BUYER_NAV}><MessagesPage role="buyer" /></DashboardLayout></ProtectedRoute>} />
      <Route path="/buyer/messages/:id" element={<ProtectedRoute roles={['buyer', 'admin', 'super_admin']}><DashboardLayout role="buyer" title="Conversation" items={BUYER_NAV}><MessagesPage role="buyer" /></DashboardLayout></ProtectedRoute>} />
      <Route path="/buyer/notifications" element={<ProtectedRoute roles={['buyer', 'admin', 'super_admin']}><DashboardLayout role="buyer" title="Notifications" items={BUYER_NAV}><NotificationsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/buyer/reviews" element={<ProtectedRoute roles={['buyer', 'admin', 'super_admin']}><DashboardLayout role="buyer" title="My Reviews" items={BUYER_NAV}><ReviewsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/buyer/complaints" element={<ProtectedRoute roles={['buyer', 'admin', 'super_admin']}><DashboardLayout role="buyer" title="Complaints" items={BUYER_NAV}><ComplaintsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/buyer/profile" element={<ProtectedRoute roles={['buyer', 'admin', 'super_admin']}><DashboardLayout role="buyer" title="Profile & Account" items={BUYER_NAV}><ProfilePage role="buyer" /></DashboardLayout></ProtectedRoute>} />
      <Route path="/buyer/support" element={<ProtectedRoute roles={['buyer', 'admin', 'super_admin']}><DashboardLayout role="buyer" title="Buyer Support" items={BUYER_NAV}><ContactPage /></DashboardLayout></ProtectedRoute>} />

      {/* Seller Dashboard */}
      <Route path="/seller" element={<ProtectedRoute roles={['seller', 'admin', 'super_admin']}><DashboardLayout role="seller" title="Seller Overview" items={SELLER_NAV}><SellerOverviewPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/seller/listings/new" element={<ProtectedRoute roles={['seller', 'admin', 'super_admin']}><DashboardLayout role="seller" title="Add New Animal / Bird Listing" items={SELLER_NAV}><AddListingPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/seller/listings" element={<ProtectedRoute roles={['seller', 'admin', 'super_admin']}><DashboardLayout role="seller" title="My Listings" items={SELLER_NAV}><SellerListingsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/seller/listings/:id" element={<ProtectedRoute roles={['seller', 'admin', 'super_admin']}><DashboardLayout role="seller" title="Listing Details" items={SELLER_NAV}><SellerListingsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/seller/listings/:id/edit" element={<ProtectedRoute roles={['seller', 'admin', 'super_admin']}><DashboardLayout role="seller" title="Edit Listing" items={SELLER_NAV}><SellerListingsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/seller/inventory" element={<ProtectedRoute roles={['seller', 'admin', 'super_admin']}><DashboardLayout role="seller" title="Inventory Management" items={SELLER_NAV}><SellerInventoryPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/seller/purchase-requests" element={<ProtectedRoute roles={['seller', 'admin', 'super_admin']}><DashboardLayout role="seller" title="Incoming Purchase Requests" items={SELLER_NAV}><SellerRequestsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/seller/orders" element={<ProtectedRoute roles={['seller', 'admin', 'super_admin']}><DashboardLayout role="seller" title="Seller Orders" items={SELLER_NAV}><SellerOrdersPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/seller/orders/:id" element={<ProtectedRoute roles={['seller', 'admin', 'super_admin']}><DashboardLayout role="seller" title="Manage Order" items={SELLER_NAV}><OrderDetailPage role="seller" /></DashboardLayout></ProtectedRoute>} />
      <Route path="/seller/earnings" element={<ProtectedRoute roles={['seller', 'admin', 'super_admin']}><DashboardLayout role="seller" title="Earnings & Commission" items={SELLER_NAV}><SellerEarningsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/seller/settlements" element={<ProtectedRoute roles={['seller', 'admin', 'super_admin']}><DashboardLayout role="seller" title="Payments & Settlements" items={SELLER_NAV}><SellerSettlementsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/seller/advertisements" element={<ProtectedRoute roles={['seller', 'admin', 'super_admin']}><DashboardLayout role="seller" title="Featured Advertisements" items={SELLER_NAV}><SellerAdsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/seller/messages" element={<ProtectedRoute roles={['seller', 'admin', 'super_admin']}><DashboardLayout role="seller" title="Buyer Messages" items={SELLER_NAV}><MessagesPage role="seller" /></DashboardLayout></ProtectedRoute>} />
      <Route path="/seller/messages/:id" element={<ProtectedRoute roles={['seller', 'admin', 'super_admin']}><DashboardLayout role="seller" title="Conversation" items={SELLER_NAV}><MessagesPage role="seller" /></DashboardLayout></ProtectedRoute>} />
      <Route path="/seller/reviews" element={<ProtectedRoute roles={['seller', 'admin', 'super_admin']}><DashboardLayout role="seller" title="Seller Reviews" items={SELLER_NAV}><ReviewsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/seller/notifications" element={<ProtectedRoute roles={['seller', 'admin', 'super_admin']}><DashboardLayout role="seller" title="Notifications" items={SELLER_NAV}><NotificationsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/seller/profile" element={<ProtectedRoute roles={['seller', 'admin', 'super_admin']}><DashboardLayout role="seller" title="Farm Profile & Verification" items={SELLER_NAV}><ProfilePage role="seller" /></DashboardLayout></ProtectedRoute>} />
      <Route path="/seller/support" element={<ProtectedRoute roles={['seller', 'admin', 'super_admin']}><DashboardLayout role="seller" title="Seller Support" items={SELLER_NAV}><ContactPage /></DashboardLayout></ProtectedRoute>} />

      {/* Admin Dashboard */}
      <Route path="/admin" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="Admin Overview" items={ADMIN_NAV}><AdminOverviewPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/admin/users" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="User Management" items={ADMIN_NAV}><AdminUsersPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/admin/buyers" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="Buyers" items={ADMIN_NAV}><AdminUsersPage roleFilter="buyer" /></DashboardLayout></ProtectedRoute>} />
      <Route path="/admin/sellers" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="Sellers" items={ADMIN_NAV}><AdminUsersPage roleFilter="seller" /></DashboardLayout></ProtectedRoute>} />
      <Route path="/admin/verifications" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="Seller Verifications" items={ADMIN_NAV}><AdminVerificationsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/admin/categories" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="Category Management" items={ADMIN_NAV}><AdminCategoriesPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/admin/listings" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="All Listings" items={ADMIN_NAV}><AdminListingsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/admin/listings/pending" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="Pending Listing Approvals" items={ADMIN_NAV}><AdminListingsPage pendingOnly /></DashboardLayout></ProtectedRoute>} />
      <Route path="/admin/orders" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="Order Management" items={ADMIN_NAV}><AdminOrdersPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/admin/orders/:id" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="Order Details" items={ADMIN_NAV}><OrderDetailPage role="admin" /></DashboardLayout></ProtectedRoute>} />
      <Route path="/admin/payments" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="Payments & Reconciliation" items={ADMIN_NAV}><AdminPaymentsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/admin/commissions" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="Commission Ledger (10%)" items={ADMIN_NAV}><AdminCommissionsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/admin/settlements" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="Seller Settlements" items={ADMIN_NAV}><AdminSettlementsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/admin/refunds" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="Refund Management" items={ADMIN_NAV}><AdminRefundsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/admin/advertisements" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="Advertisement Management" items={ADMIN_NAV}><AdminAdsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/admin/reviews" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="Reviews Moderation" items={ADMIN_NAV}><AdminReviewsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/admin/complaints" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="Complaints Management" items={ADMIN_NAV}><AdminComplaintsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/admin/fraud-reports" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="Fraud & Welfare Reports" items={ADMIN_NAV}><AdminFraudReportsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/admin/announcements" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="Announcements" items={ADMIN_NAV}><AdminAnnouncementsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/admin/analytics" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="Marketplace Analytics" items={ADMIN_NAV}><AdminOverviewPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/admin/reports" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="Export CSV Reports" items={ADMIN_NAV}><AdminReportsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/admin/settings" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="Platform Settings" items={ADMIN_NAV}><AdminSettingsPage /></DashboardLayout></ProtectedRoute>} />
      <Route path="/admin/audit-logs" element={<ProtectedRoute roles={['admin', 'super_admin']}><DashboardLayout role="admin" title="Audit Logs" items={ADMIN_NAV}><AdminAuditLogsPage /></DashboardLayout></ProtectedRoute>} />

      {/* System Routes */}
      <Route path="/unauthorized" element={<PublicLayout><UnauthorizedPage /></PublicLayout>} />
      <Route path="/maintenance" element={<PublicLayout><MaintenancePage /></PublicLayout>} />
      <Route path="/not-found" element={<PublicLayout><NotFoundPage /></PublicLayout>} />
      <Route path="*" element={<PublicLayout><NotFoundPage /></PublicLayout>} />
    </Routes>
  )
}
