import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../lib/api'
import { Calendar, Clock, Plus, XCircle } from 'lucide-react'

export default function SchedulesPage() {
    const queryClient = useQueryClient()
    const [showForm, setShowForm] = useState(false)
    const [draftId, setDraftId] = useState('')
    const [publishAt, setPublishAt] = useState('')
    const [timezone, setTimezone] = useState('Asia/Jakarta')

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

    const statusColor = { scheduled: 'text-primary-400 bg-primary-500/10', queued: 'text-amber-400 bg-amber-500/10', published: 'text-emerald-400 bg-emerald-500/10', cancelled: 'text-surface-400 bg-surface-700', failed: 'text-rose-400 bg-rose-500/10' }

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold text-white">Schedules</h1>
                    <p className="text-surface-400 text-sm mt-1">Jadwal posting otomatis ke Facebook</p>
                </div>
                <button onClick={() => setShowForm(true)} className="btn-primary flex items-center gap-2">
                    <Plus className="w-4 h-4" /> Schedule Post
                </button>
            </div>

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
