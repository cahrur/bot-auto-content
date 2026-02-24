import { useQuery } from '@tanstack/react-query'
import api from '../lib/api'
import { Shield, User, Clock } from 'lucide-react'

const ACTION_COLORS = {
    create: 'text-emerald-400 bg-emerald-500/10',
    update: 'text-amber-400 bg-amber-500/10',
    delete: 'text-rose-400 bg-rose-500/10',
    login: 'text-primary-400 bg-primary-500/10',
    approve: 'text-emerald-400 bg-emerald-500/10',
    reject: 'text-rose-400 bg-rose-500/10',
    publish: 'text-primary-400 bg-primary-500/10',
}

export default function AuditLogsPage() {
    const { data: logs, isLoading } = useQuery({
        queryKey: ['audit-logs'],
        queryFn: () => api.get('/logs/audit').then(r => Array.isArray(r.data) ? r.data : []),
    })

    return (
        <div className="space-y-6">
            <div>
                <h1 className="text-2xl font-bold text-white">Audit Log</h1>
                <p className="text-surface-400 text-sm mt-1">Riwayat semua aksi sensitif di sistem</p>
            </div>

            <div className="glass-card overflow-hidden">
                <div className="divide-y divide-surface-800/50">
                    {logs?.map(log => (
                        <div key={log.id} className="px-6 py-4 hover:bg-surface-800/30 transition-colors">
                            <div className="flex items-start gap-4">
                                <div className="w-10 h-10 rounded-xl bg-surface-800 flex items-center justify-center flex-shrink-0 mt-0.5">
                                    <Shield className="w-5 h-5 text-surface-500" />
                                </div>
                                <div className="flex-1 min-w-0">
                                    <div className="flex items-center gap-2 flex-wrap">
                                        <span className={`badge ${ACTION_COLORS[log.action] || 'bg-surface-700 text-surface-300'}`}>
                                            {log.action}
                                        </span>
                                        <span className="text-sm text-white font-medium">{log.resource_type}</span>
                                        {log.resource_id && <span className="text-xs text-surface-500">#{log.resource_id}</span>}
                                    </div>
                                    <div className="flex items-center gap-3 mt-2 text-xs text-surface-500">
                                        <span className="flex items-center gap-1"><User className="w-3 h-3" /> User #{log.user_id || 'system'}</span>
                                        <span className="flex items-center gap-1"><Clock className="w-3 h-3" /> {new Date(log.created_at).toLocaleString('id-ID', { timeZone: 'Asia/Jakarta' })}</span>
                                        {log.ip_address && <span>IP: {log.ip_address}</span>}
                                        {log.request_id && <span className="font-mono">req: {log.request_id.substring(0, 8)}</span>}
                                    </div>
                                    {log.details && (
                                        <pre className="mt-2 text-xs text-surface-400 bg-surface-800/50 rounded-lg p-3 overflow-x-auto">{JSON.stringify(log.details, null, 2)}</pre>
                                    )}
                                </div>
                            </div>
                        </div>
                    ))}
                    {!logs?.length && !isLoading && (
                        <div className="px-6 py-16 text-center text-surface-500">No audit logs yet.</div>
                    )}
                </div>
            </div>
        </div>
    )
}
