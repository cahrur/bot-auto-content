import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../lib/api'
import { Calendar, Clock, Plus, XCircle, Bug, RefreshCw, Send, Pencil, Check, X } from 'lucide-react'

export default function SchedulesPage() {
    const queryClient = useQueryClient()
    const [showForm, setShowForm] = useState(false)
    const [draftId, setDraftId] = useState('')
    const [publishAt, setPublishAt] = useState('')
    const [timezone, setTimezone] = useState('Asia/Jakarta')
    const [debugResult, setDebugResult] = useState(null)
    const [debugLoading, setDebugLoading] = useState(false)
    const [editingId, setEditingId] = useState(null)
    const [editDate, setEditDate] = useState('')
    const [publishingId, setPublishingId] = useState(null)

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
        // publishAt is entered as WIB — convert to UTC by subtracting 7 hours
        const wibDate = new Date(publishAt)
        const utcDate = new Date(wibDate.getTime() - 7 * 60 * 60 * 1000)
        createMutation.mutate({ draft_id: Number(draftId), publish_at: utcDate.toISOString(), timezone })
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

    const publishOne = async (scheduleId) => {
        setPublishingId(scheduleId)
        try {
            const res = await api.post(`/debug/publish-one/${scheduleId}`)
            if (res.data.success) {
                queryClient.invalidateQueries(['schedules'])
                queryClient.invalidateQueries(['drafts'])
            } else {
                alert(`Publish failed:\n${res.data.steps?.join('\n') || res.data.error || 'Unknown error'}`)
            }
        } catch (err) {
            alert(`Error: ${err.response?.data?.detail || err.message}`)
        } finally {
            setPublishingId(null)
        }
    }

    // Convert UTC date to WIB string for datetime-local input (YYYY-MM-DDTHH:MM)
    const utcToWibInput = (utcStr) => {
        const dt = new Date(utcStr)
        const wib = new Date(dt.getTime() + 7 * 60 * 60 * 1000)
        return wib.toISOString().slice(0, 16)
    }

    const startEdit = (schedule) => {
        setEditingId(schedule.id)
        setEditDate(utcToWibInput(schedule.publish_at))
    }

    const saveEdit = async (scheduleId) => {
        try {
            // editDate is WIB — convert to UTC by subtracting 7 hours
            const wibDate = new Date(editDate)
            const utcDate = new Date(wibDate.getTime() - 7 * 60 * 60 * 1000)
            await api.patch(`/schedules/${scheduleId}`, {
                publish_at: utcDate.toISOString(),
            })
            queryClient.invalidateQueries(['schedules'])
            setEditingId(null)
        } catch (err) {
            alert(`Error: ${err.response?.data?.detail || err.message}`)
        }
    }

    const statusColor = {
        scheduled: 'text-primary-400 bg-primary-500/10',
        queued: 'text-amber-400 bg-amber-500/10',
        published: 'text-emerald-400 bg-emerald-500/10',
        cancelled: 'text-surface-400 bg-surface-700',
        failed: 'text-rose-400 bg-rose-500/10',
    }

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
                        {debugLoading ? 'Running...' : '🔧 Force Publish All'}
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
                            <Bug className="w-4 h-4" /> Force Publish Result
                        </h3>
                        <button onClick={() => setDebugResult(null)} className="text-surface-400 hover:text-white text-sm">✕ Close</button>
                    </div>

                    {debugResult.error && (
                        <div className="bg-rose-500/10 border border-rose-500/20 rounded-lg p-3 text-rose-300 text-sm">
                            ❌ {debugResult.error}
                        </div>
                    )}

                    <div className="grid grid-cols-3 gap-3 text-sm">
                        <div className="bg-surface-800/50 rounded-lg p-3 text-center">
                            <div className="text-2xl font-bold text-white">{debugResult.total_found || 0}</div>
                            <div className="text-surface-400 text-xs mt-1">Found</div>
                        </div>
                        <div className="bg-emerald-500/10 rounded-lg p-3 text-center">
                            <div className="text-2xl font-bold text-emerald-400">{debugResult.published?.length || 0}</div>
                            <div className="text-surface-400 text-xs mt-1">Published ✅</div>
                        </div>
                        <div className="bg-rose-500/10 rounded-lg p-3 text-center">
                            <div className="text-2xl font-bold text-rose-400">{debugResult.failed?.length || 0}</div>
                            <div className="text-surface-400 text-xs mt-1">Failed ❌</div>
                        </div>
                    </div>

                    {debugResult.published?.length > 0 && (
                        <div className="space-y-2">
                            <h4 className="text-sm font-semibold text-emerald-400">✅ Published</h4>
                            {debugResult.published.map((p, i) => (
                                <div key={i} className="bg-emerald-500/5 border border-emerald-500/10 rounded-lg p-3 text-sm space-y-1">
                                    <div className="text-emerald-300 font-medium">Schedule #{p.schedule_id} → Draft #{p.draft_id}</div>
                                    {p.steps?.map((s, j) => <div key={j} className="text-surface-300 text-xs">{s}</div>)}
                                    {p.fb_post_id && <div className="text-emerald-400 text-xs font-mono mt-1">Post ID: {p.fb_post_id}</div>}
                                </div>
                            ))}
                        </div>
                    )}

                    {debugResult.failed?.length > 0 && (
                        <div className="space-y-2">
                            <h4 className="text-sm font-semibold text-rose-400">❌ Failed</h4>
                            {debugResult.failed.map((f, i) => (
                                <div key={i} className="bg-rose-500/5 border border-rose-500/10 rounded-lg p-3 text-sm space-y-1">
                                    <div className="text-rose-300 font-medium">Schedule #{f.schedule_id}</div>
                                    {f.steps?.map((s, j) => <div key={j} className="text-surface-300 text-xs">{s}</div>)}
                                    {f.error && <div className="text-rose-400 text-xs">{f.error}</div>}
                                    {f.fb_response && <div className="text-rose-300/70 text-xs font-mono">{JSON.stringify(f.fb_response)}</div>}
                                </div>
                            ))}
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
                            <label className="block text-sm font-medium text-surface-300 mb-1">Publish At <span className="text-primary-400 text-xs">(WIB)</span></label>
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
                        <div key={s.id} className="px-6 py-4 hover:bg-surface-800/30 transition-colors group">
                            <div className="flex items-center justify-between">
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
                                            {new Date(new Date(s.publish_at).getTime() + 7 * 60 * 60 * 1000).toLocaleString('id-ID', { dateStyle: 'medium', timeStyle: 'short' })}
                                            <span className="text-primary-400 text-xs font-medium">WIB</span>
                                        </div>
                                    </div>
                                </div>

                                {/* Action buttons */}
                                <div className="flex items-center gap-2">
                                    {/* Publish button — for scheduled/queued */}
                                    {(s.status === 'scheduled' || s.status === 'queued') && (
                                        <button
                                            onClick={() => publishOne(s.id)}
                                            disabled={publishingId === s.id}
                                            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 hover:bg-emerald-500/20 transition text-xs font-medium disabled:opacity-50"
                                            title="Publish sekarang"
                                        >
                                            {publishingId === s.id
                                                ? <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                                                : <Send className="w-3.5 h-3.5" />
                                            }
                                            Publish
                                        </button>
                                    )}

                                    {/* Edit button — for scheduled only */}
                                    {s.status === 'scheduled' && (
                                        <button
                                            onClick={() => startEdit(s)}
                                            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-primary-500/10 text-primary-400 border border-primary-500/20 hover:bg-primary-500/20 transition text-xs font-medium"
                                            title="Edit jadwal"
                                        >
                                            <Pencil className="w-3.5 h-3.5" />
                                            Edit
                                        </button>
                                    )}

                                    {/* Cancel button */}
                                    {s.status === 'scheduled' && (
                                        <button
                                            onClick={() => cancelMutation.mutate(s.id)}
                                            className="p-2 text-surface-400 hover:text-accent-rose opacity-0 group-hover:opacity-100 transition"
                                            title="Cancel jadwal"
                                        >
                                            <XCircle className="w-5 h-5" />
                                        </button>
                                    )}
                                </div>
                            </div>

                            {/* Inline Edit Row */}
                            {editingId === s.id && (
                                <div className="mt-3 ml-14 flex items-center gap-3 animate-slide-up">
                                    <input
                                        type="datetime-local"
                                        value={editDate}
                                        onChange={e => setEditDate(e.target.value)}
                                        className="input-field text-sm !py-1.5 !px-3 max-w-xs"
                                        title="Waktu WIB (Jakarta)"
                                    />
                                    <button
                                        onClick={() => saveEdit(s.id)}
                                        className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-emerald-500/10 text-emerald-400 hover:bg-emerald-500/20 transition text-xs font-medium"
                                    >
                                        <Check className="w-3.5 h-3.5" /> Save
                                    </button>
                                    <button
                                        onClick={() => setEditingId(null)}
                                        className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-surface-700 text-surface-300 hover:bg-surface-600 transition text-xs font-medium"
                                    >
                                        <X className="w-3.5 h-3.5" /> Cancel
                                    </button>
                                </div>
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
