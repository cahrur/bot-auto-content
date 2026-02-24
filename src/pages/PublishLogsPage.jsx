import { useQuery } from '@tanstack/react-query'
import api from '../lib/api'
import { ScrollText, CheckCircle, XCircle, Clock, AlertTriangle } from 'lucide-react'

const STATUS_ICON = { completed: CheckCircle, failed: XCircle, pending: Clock, processing: Clock, failed_requires_reauth: AlertTriangle, dead_letter: XCircle }
const STATUS_COLOR = { completed: 'text-emerald-400', failed: 'text-rose-400', pending: 'text-amber-400', processing: 'text-primary-400', failed_requires_reauth: 'text-amber-400', dead_letter: 'text-rose-400' }

export default function PublishLogsPage() {
    const { data: jobs, isLoading } = useQuery({
        queryKey: ['publish-jobs'],
        queryFn: () => api.get('/logs/publish-jobs').then(r => Array.isArray(r.data) ? r.data : []),
        refetchInterval: 10000,
    })

    const { data: logs } = useQuery({
        queryKey: ['publish-logs'],
        queryFn: () => api.get('/logs/publish-logs').then(r => Array.isArray(r.data) ? r.data : []),
        refetchInterval: 10000,
    })

    return (
        <div className="space-y-6">
            <div>
                <h1 className="text-2xl font-bold text-white">Publish Logs</h1>
                <p className="text-surface-400 text-sm mt-1">Monitor status publish ke Facebook</p>
            </div>

            {/* Jobs */}
            <div className="glass-card overflow-hidden">
                <div className="px-6 py-4 border-b border-surface-700/50">
                    <h2 className="text-lg font-semibold text-white flex items-center gap-2">
                        <ScrollText className="w-5 h-5 text-primary-400" /> Publish Jobs
                    </h2>
                </div>
                <div className="overflow-x-auto">
                    <table className="w-full">
                        <thead><tr className="text-xs text-surface-500 uppercase">
                            <th className="px-6 py-3 text-left">ID</th>
                            <th className="px-6 py-3 text-left">Status</th>
                            <th className="px-6 py-3 text-left">Attempts</th>
                            <th className="px-6 py-3 text-left">error</th>
                            <th className="px-6 py-3 text-left">Created</th>
                        </tr></thead>
                        <tbody className="divide-y divide-surface-800/50">
                            {jobs?.map(job => {
                                const Icon = STATUS_ICON[job.status] || Clock
                                return (
                                    <tr key={job.id} className="hover:bg-surface-800/30 transition">
                                        <td className="px-6 py-3 text-sm font-mono text-surface-300">#{job.id}</td>
                                        <td className="px-6 py-3"><span className={`flex items-center gap-1.5 text-sm ${STATUS_COLOR[job.status]}`}><Icon className="w-4 h-4" />{job.status}</span></td>
                                        <td className="px-6 py-3 text-sm text-surface-400">{job.attempt_count}/{job.max_attempts}</td>
                                        <td className="px-6 py-3 text-xs text-surface-500 max-w-xs truncate">{job.last_error || '—'}</td>
                                        <td className="px-6 py-3 text-xs text-surface-500">{new Date(job.created_at).toLocaleString('id-ID', { timeZone: 'Asia/Jakarta' })}</td>
                                    </tr>
                                )
                            })}
                        </tbody>
                    </table>
                    {!jobs?.length && !isLoading && <div className="px-6 py-12 text-center text-surface-500">No publish jobs yet.</div>}
                </div>
            </div>

            {/* Logs */}
            <div className="glass-card overflow-hidden">
                <div className="px-6 py-4 border-b border-surface-700/50">
                    <h2 className="text-lg font-semibold text-white">API Response Logs</h2>
                </div>
                <div className="overflow-x-auto">
                    <table className="w-full">
                        <thead><tr className="text-xs text-surface-500 uppercase">
                            <th className="px-6 py-3 text-left">Job</th>
                            <th className="px-6 py-3 text-left">FB Post ID</th>
                            <th className="px-6 py-3 text-left">HTTP</th>
                            <th className="px-6 py-3 text-left">Latency</th>
                            <th className="px-6 py-3 text-left">Time</th>
                        </tr></thead>
                        <tbody className="divide-y divide-surface-800/50">
                            {logs?.map(log => (
                                <tr key={log.id} className="hover:bg-surface-800/30 transition">
                                    <td className="px-6 py-3 text-sm font-mono text-surface-300">#{log.job_id}</td>
                                    <td className="px-6 py-3 text-sm text-primary-400 font-mono">{log.fb_post_id || '—'}</td>
                                    <td className="px-6 py-3"><span className={`text-sm font-medium ${log.http_status === 200 ? 'text-emerald-400' : 'text-rose-400'}`}>{log.http_status || '—'}</span></td>
                                    <td className="px-6 py-3 text-sm text-surface-400">{log.latency_ms ? `${log.latency_ms}ms` : '—'}</td>
                                    <td className="px-6 py-3 text-xs text-surface-500">{new Date(log.created_at).toLocaleString('id-ID', { timeZone: 'Asia/Jakarta' })}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                    {!logs?.length && !isLoading && <div className="px-6 py-12 text-center text-surface-500">No publish logs yet.</div>}
                </div>
            </div>
        </div>
    )
}
