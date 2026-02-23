import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../lib/auth'
import {
    LayoutDashboard,
    FileText,
    Calendar,
    Settings,
    Facebook,
    Shield,
    ScrollText,
    LogOut,
    Sparkles,
    ChevronRight,
    Building2,
    BarChart3,
    Zap,
} from 'lucide-react'

const NAV_ITEMS = [
    { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/workspaces', label: 'Workspaces', icon: Building2 },
    { to: '/pages', label: 'Facebook Pages', icon: Facebook },
    { to: '/rules', label: 'Content Rules', icon: Shield },
    { to: '/drafts', label: 'Draft Posts', icon: FileText },
    { to: '/schedules', label: 'Schedules', icon: Calendar },
    { to: '/test-posting', label: 'Test Posting', icon: Zap },
    { to: '/logs', label: 'Publish Logs', icon: ScrollText },
    { to: '/audit', label: 'Audit Log', icon: ScrollText },
    { to: '/analytics', label: 'Analytics', icon: BarChart3 },
    { to: '/settings', label: 'Settings', icon: Settings },
]

export default function Layout() {
    const { user, logout } = useAuth()
    const navigate = useNavigate()

    const handleLogout = () => {
        logout()
        navigate('/login')
    }

    return (
        <div className="flex min-h-screen bg-surface-950">
            {/* Sidebar */}
            <aside className="w-64 bg-surface-900/50 border-r border-surface-800 flex flex-col fixed h-full z-30">
                {/* Logo */}
                <div className="px-6 py-5 border-b border-surface-800">
                    <div className="flex items-center gap-2">
                        <div className="w-9 h-9 bg-gradient-to-br from-primary-500 to-accent-purple rounded-xl flex items-center justify-center">
                            <Sparkles className="w-5 h-5 text-white" />
                        </div>
                        <div>
                            <h1 className="text-lg font-bold text-white">BotFB</h1>
                            <p className="text-[10px] text-surface-500 uppercase tracking-widest">AI Auto Post</p>
                        </div>
                    </div>
                </div>

                {/* Navigation */}
                <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
                    {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
                        <NavLink
                            key={to}
                            to={to}
                            className={({ isActive }) =>
                                `sidebar-link ${isActive ? 'active' : ''}`
                            }
                        >
                            <Icon className="w-5 h-5 flex-shrink-0" />
                            <span className="text-sm font-medium">{label}</span>
                        </NavLink>
                    ))}
                </nav>

                {/* User section */}
                <div className="px-4 py-4 border-t border-surface-800">
                    <div className="flex items-center gap-3 mb-3">
                        <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-primary-600 to-accent-purple flex items-center justify-center text-sm font-bold text-white">
                            {user?.full_name?.charAt(0) || 'U'}
                        </div>
                        <div className="flex-1 min-w-0">
                            <p className="text-sm font-medium text-white truncate">{user?.full_name}</p>
                            <p className="text-xs text-surface-400 truncate">{user?.role}</p>
                        </div>
                    </div>
                    <button
                        onClick={handleLogout}
                        className="flex items-center gap-2 w-full px-3 py-2 text-sm text-surface-400 hover:text-accent-rose hover:bg-accent-rose/5 rounded-lg transition-all"
                    >
                        <LogOut className="w-4 h-4" />
                        <span>Logout</span>
                    </button>
                </div>
            </aside>

            {/* Main content */}
            <main className="flex-1 ml-64">
                <div className="p-8 max-w-[1400px] mx-auto animate-fade-in">
                    <Outlet />
                </div>
            </main>
        </div>
    )
}
