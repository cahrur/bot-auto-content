import { useQuery } from '@tanstack/react-query'
import api from '../lib/api'
import { useAuth } from '../lib/auth'
import { FileText, Calendar, CheckCircle, AlertTriangle, Clock, TrendingUp } from 'lucide-react'

const STAT_CARDS = [
    { key: 'drafts', label: 'Total Drafts', icon: FileText, color: 'from-primary-600 to-primary-400' },
    { key: 'scheduled', label: 'Scheduled', icon: Calendar, color: 'from-amber-600 to-amber-400' },
    { key: 'published', label: 'Published', icon: CheckCircle, color: 'from-emerald-600 to-emerald-400' },
    { key: 'failed', label: 'Failed', icon: AlertTriangle, color: 'from-rose-600 to-rose-400' },
]

export default function DashboardPage() {
    const { user } = useAuth()

    const { data: workspaces } = useQuery({
        queryKey: ['workspaces'],
        queryFn: () => api.get('/workspaces').then((r) => Array.isArray(r.data) ? r.data : []),
    })

    const workspaceId = workspaces?.[0]?.id

    const { data: drafts } = useQuery({
        queryKey: ['drafts', workspaceId],
        queryFn: () => api.get('/drafts', { params: { workspace_id: workspaceId } }).then((r) => Array.isArray(r.data) ? r.data : []),
        enabled: !!workspaceId,
    })

    const stats = {
        drafts: drafts?.length || 0,
        scheduled: drafts?.filter((d) => d.status === 'scheduled').length || 0,
        published: drafts?.filter((d) => d.status === 'published').length || 0,
        failed: drafts?.filter((d) => d.status === 'failed').length || 0,
    }

    return (
        <div className="space-y-8">
            {/* Header */}
            <div>
                <h1 className="text-3xl font-bold text-white">
                    Welcome, <span className="text-gradient">{user?.full_name}</span>
                </h1>
                <p className="text-surface-400 mt-1">Overview performa posting Facebook Page kamu</p>
            </div>

            {/* Stats Grid */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
                {STAT_CARDS.map(({ key, label, icon: Icon, color }) => (
                    <div key={key} className="glass-card p-6 hover:border-surface-600 transition-all duration-300 group">
                        <div className="flex items-center justify-between mb-4">
                            <div className={`w-11 h-11 rounded-xl bg-gradient-to-br ${color} flex items-center justify-center shadow-lg group-hover:scale-110 transition-transform`}>
                                <Icon className="w-5 h-5 text-white" />
                            </div>
                            <TrendingUp className="w-4 h-4 text-surface-500" />
                        </div>
                        <p className="text-3xl font-bold text-white">{stats[key]}</p>
                        <p className="text-sm text-surface-400 mt-1">{label}</p>
                    </div>
                ))}
            </div>

            {/* Recent Drafts */}
            <div className="glass-card overflow-hidden">
                <div className="px-6 py-4 border-b border-surface-700/50">
                    <h2 className="text-lg font-semibold text-white flex items-center gap-2">
                        <Clock className="w-5 h-5 text-primary-400" />
                        Recent Drafts
                    </h2>
                </div>
                <div className="divide-y divide-surface-800/50">
                    {drafts?.slice(0, 5).map((draft) => (
                        <div key={draft.id} className="px-6 py-4 hover:bg-surface-800/30 transition-colors">
                            <div className="flex items-center justify-between">
                                <div className="flex-1 min-w-0">
                                    <p className="text-sm text-white truncate">{draft.message.substring(0, 80)}...</p>
                                    <p className="text-xs text-surface-500 mt-1">
                                        {new Date(draft.created_at).toLocaleDateString('id-ID', { dateStyle: 'medium' })}
                                    </p>
                                </div>
                                <span className={`badge badge-${draft.status}`}>{draft.status}</span>
                            </div>
                        </div>
                    )) || (
                            <div className="px-6 py-12 text-center text-surface-500">
                                No drafts yet. Create a workspace and generate content!
                            </div>
                        )}
                </div>
            </div>
        </div>
    )
}
