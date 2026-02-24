import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../lib/api'
import { Calendar, Clock, Plus, XCircle, Bug, RefreshCw, CheckCircle2, AlertTriangle } from 'lucide-react'

export default function SchedulesPage() {
    const queryClient = useQueryClient()
    const [showForm, setShowForm] = useState(false)
    const [draftId, setDraftId] = useState('')
    const [publishAt, setPublishAt] = useState('')
    const [timezone, setTimezone] = useState('Asia/Jakarta')
    const [debugResult, setDebugResult] = useState(null)
    const [debugLoading, setDebugLoading] = useState(false)

    const { data: schedules, isLoading } = useQuery({
        queryKey: ['schedules'],
        queryFn: () => api.get('/schedules').then(r => Array.isArray(r.data) ? r.data : []),
    })

    const { data: workspaces } = useQuery({ queryKey: ['workspaces'], queryFn: () => api.get('/workspaces').then(r => Array.isArray(r.data) ? r.data : []) })
    const workspaceId = workspaces?.[0]?.id

    const { data: approvedDrafts } = useQuery({
        queryKey: ['drafts-approved', workspaceId],
        queryFn: () => api.get('/drafts', { params: { workspace_id: workspaceId, status_filter: 'approved' } }).then(r => Array.isArray(r.data) ? r.data : []),
        enabled: !!workspaceId,
    })

    const createMutation = useMutation({
        mutationFn: (data) => api.post('/schedules', data),
        onSuccess: () => { queryClient.invalidateQueries(['schedules']); queryClient.invalidateQueries(['drafts']); setShowForm(false) },
    })

    const cancelMutation = useMutation({
        mutationFn: (id) => api.delete(`/schedules/${id}`),
        onSuccess: () => { queryClient.invalidateQueries(['schedules']); queryClient.invalidateQueries(['drafts']) },
    })

    const handleSubmit = (e) => {
        e.preventDefault()
        createMutation.mutate({ draft_id: Number(draftId), publish_at: new Date(publishAt).toISOString(), timezone })
    }

    const triggerScheduler = async () => {
        setDebugLoading(true)
        setDebugResult(null)
        try {
            const res = await api.post('/debug/trigger-scheduler')
            setDebugResult(res.data)
            queryClient.invalidateQueries(['schedules'])
        } catch (err) {
            setDebugResult({ error: err.response?.data?.detail || err.message })
        } finally {
            setDebugLoading(false)
        }
    }

    const statusColor = {
        scheduled: 'text-primary-400 bg-primary-500/10',
        queued: 'text-amber-400 bg-amber-500/10',
        published: 'text-emerald-400 bg-emerald-500/10',
        cancelled: 'text-surface-400 bg-surface-700',
        failed: 'text-rose-400 bg-rose-500/10',
    }

    const hasStuck = schedules?.some(s => s.status === 'queued' || (s.status === 'scheduled' && new Date(s.publish_at) < new Date()))

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold text-white">Schedules</h1>
                    <p className="text-surface-400 text-sm mt-1">Jadwal posting otomatis ke Facebook</p>
                </div>
                <div className="flex items-center gap-2">
                    <button
                        onClick={triggerScheduler}
                        disabled={debugLoading}
                        className="flex items-center gap-2 px-4 py-2 rounded-xl bg-amber-500/10 text-amber-400 border border-amber-500/20 hover:bg-amber-500/20 transition font-medium text-sm disabled:opacity-50"
                    >
                        {debugLoading
                            ? <RefreshCw className="w-4 h-4 animate-spin" />
                            : <Bug className="w-4 h-4" />
                        }
                        {debugLoading ? 'Running...' : '🔧 Force Publish'}
                    </button>
                    <button onClick={() => setShowForm(true)} className="btn-primary flex items-center gap-2">
                        <Plus className="w-4 h-4" /> Schedule Post
                    </button>
                </div>
            </div>

            {/* Debug Result Panel */}
            {debugResult && (
                <div className="glass-card p-5 animate-slide-up border border-amber-500/20 space-y-4">
                    <div className="flex items-center justify-between">
                        <h3 className="text-base font-semibold text-amber-400 flex items-center gap-2">
                            <Bug className="w-4 h-4" /> Scheduler Debug Result
                        </h3>
                        <button onClick={() => setDebugResult(null)} className="text-surface-400 hover:text-white text-sm">✕ Close</button>
                    </div>

                    {debugResult.error && (
                        <div className="bg-rose-500/10 border border-rose-500/20 rounded-lg p-3 text-rose-300 text-sm">
                            ❌ {debugResult.error}
                        </div>
                    )}

                    {/* Summary */}
                    <div className="grid grid-cols-2 md:grid-cols-3 gap-3 text-sm">
                        <div className="bg-surface-800/50 rounded-lg p-3 text-center">
                            <div className="text-2xl font-bold text-primary-400">{debugResult.overdue_scheduled?.length || 0}</div>
                            <div className="text-surface-400 text-xs mt-1">Overdue Scheduled</div>
                        </div>
                        <div className="bg-surface-800/50 rounded-lg p-3 text-center">
                            <div className="text-2xl font-bold text-amber-400">{debugResult.stuck_queued?.length || 0}</div>
                            <div className="text-surface-400 text-xs mt-1">Stuck Queued</div>
                        </div>
                        <div className="bg-surface-800/50 rounded-lg p-3 text-center">
                            <div className="text-surface-300 text-xs">UTC Now</div>
                            <div className="text-surface-200 text-xs mt-1 font-mono">{debugResult.utc_now?.slice(0, 19)}</div>
                        </div>
                    </div>

                    {/* Stuck Queued Details */}
                    {debugResult.stuck_queued?.length > 0 && (
                        <div className="space-y-2">
                            <h4 className="text-sm font-semibold text-amber-400">Stuck Queued</h4>
                            {debugResult.stuck_queued.map((s, i) => (
                                <div key={i} className="bg-surface-900/50 rounded-lg p-3 text-xs font-mono text-surface-300 space-y-1">
                                    <div>Schedule #{s.schedule_id} → Draft #{s.draft_id}</div>
                                    <div>publish_at: {s.publish_at} | job: #{s.job_id} ({s.job_status})</div>
                                    {s.job_error && <div className="text-rose-400">error: {s.job_error}</div>}
                                </div>
                            ))}
                        </div>
                    )}

                    {/* Publish Attempt */}
                    {debugResult.publish_attempt && (
                        <div className="space-y-2">
                            <h4 className="text-sm font-semibold text-emerald-400">Publish Attempt (Schedule #{debugResult.publish_attempt.schedule_id})</h4>
                            <div className="bg-surface-900/50 rounded-lg p-3 space-y-1">
                                {debugResult.publish_attempt.steps?.map((step, i) => (
                                    <div key={i} className="text-sm text-surface-300">{step}</div>
                                ))}
                                {debugResult.publish_attempt.fb_response && (
                                    <div className="mt-2 text-xs font-mono text-surface-400 bg-surface-800 rounded p-2">
                                        FB Response: {JSON.stringify(debugResult.publish_attempt.fb_response)}
                                    </div>
                                )}
                                {debugResult.publish_attempt.error && (
                                    <div className="text-rose-400 text-sm mt-2">❌ {debugResult.publish_attempt.error}</div>
                                )}
                                {debugResult.publish_attempt.traceback && (
                                    <pre className="text-rose-300/70 text-xs mt-1 overflow-x-auto">{debugResult.publish_attempt.traceback}</pre>
                                )}
                            </div>
                        </div>
                    )}
                </div>
            )}

            {showForm && (
                <div className="glass-card p-6 animate-slide-up">
                    <h3 className="text-lg font-semibold text-white mb-4">Schedule a Draft</h3>
                    <form onSubmit={handleSubmit} className="space-y-4">
                        <div>
                            <label className="block text-sm font-medium text-surface-300 mb-1">Approved Draft</label>
                            <select value={draftId} onChange={e => setDraftId(e.target.value)} className="input-field" required>
                                <option value="">Select draft...</option>
                                {approvedDrafts?.map(d => <option key={d.id} value={d.id}>{d.message.substring(0, 60)}...</option>)}
                            </select>
                        </div>
                        <div>
                            <label className="block text-sm font-medium text-surface-300 mb-1">Publish At</label>
                            <input type="datetime-local" value={publishAt} onChange={e => setPublishAt(e.target.value)} className="input-field" required />
                        </div>
                        <div className="flex gap-3">
                            <button type="submit" className="btn-primary">Schedule</button>
                            <button type="button" onClick={() => setShowForm(false)} className="btn-secondary">Cancel</button>
                        </div>
                    </form>
                </div>
            )}

            <div className="glass-card overflow-hidden">
                <div className="divide-y divide-surface-800/50">
                    {schedules?.map(s => (
                        <div key={s.id} className="px-6 py-4 hover:bg-surface-800/30 transition-colors group flex items-center justify-between">
                            <div className="flex items-center gap-4">
                                <div className="w-10 h-10 rounded-xl bg-surface-800 flex items-center justify-center">
                                    <Calendar className="w-5 h-5 text-primary-400" />
                                </div>
                                <div>
                                    <div className="flex items-center gap-2">
                                        <span className={`badge ${statusColor[s.status] || ''}`}>{s.status}</span>
                                        <span className="text-sm text-white font-medium">Draft #{s.draft_id}</span>
                                    </div>
                                    <div className="flex items-center gap-2 mt-1 text-xs text-surface-500">
                                        <Clock className="w-3 h-3" />
                                        {new Date(s.publish_at).toLocaleString('id-ID', { dateStyle: 'medium', timeStyle: 'short' })}
                                        <span className="text-surface-600">•</span>
                                        {s.timezone}
                                    </div>
                                </div>
                            </div>
                            {s.status === 'scheduled' && (
                                <button onClick={() => cancelMutation.mutate(s.id)} className="p-2 text-surface-400 hover:text-accent-rose opacity-0 group-hover:opacity-100 transition">
                                    <XCircle className="w-5 h-5" />
                                </button>
                            )}
                        </div>
                    ))}
                    {!schedules?.length && !isLoading && (
                        <div className="px-6 py-16 text-center text-surface-500">No schedules yet.</div>
                    )}
                </div>
            </div>
        </div>
    )
}
