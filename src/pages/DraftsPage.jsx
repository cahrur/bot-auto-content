import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../lib/api'
import { Sparkles, Plus, ThumbsUp, ThumbsDown, Trash2, FileText, Calendar, CheckCircle } from 'lucide-react'

export default function DraftsPage() {
    const queryClient = useQueryClient()
    const [showGenerate, setShowGenerate] = useState(false)
    const [topic, setTopic] = useState('')
    const [numVariants, setNumVariants] = useState(2)
    const [filter, setFilter] = useState('')
    const [generating, setGenerating] = useState(false)

    const { data: workspaces } = useQuery({ queryKey: ['workspaces'], queryFn: () => api.get('/workspaces').then(r => Array.isArray(r.data) ? r.data : []) })
    const workspaceId = workspaces?.[0]?.id

    const { data: pages } = useQuery({
        queryKey: ['fb-pages', workspaceId],
        queryFn: () => api.get('/facebook/pages', { params: { workspace_id: workspaceId } }).then(r => Array.isArray(r.data) ? r.data : []),
        enabled: !!workspaceId,
    })
    const pageId = pages?.[0]?.id

    const { data: drafts, isLoading } = useQuery({
        queryKey: ['drafts', workspaceId, filter],
        queryFn: () => api.get('/drafts', { params: { workspace_id: workspaceId, ...(filter && { status_filter: filter }) } }).then(r => Array.isArray(r.data) ? r.data : []),
        enabled: !!workspaceId,
    })

    const generateMutation = useMutation({
        mutationFn: (data) => api.post('/drafts/generate', data),
        onSuccess: () => { queryClient.invalidateQueries(['drafts']); setShowGenerate(false); setTopic('') },
    })

    const approveMutation = useMutation({
        mutationFn: ({ id, action }) => api.post(`/drafts/${id}/approve`, { action }),
        onSuccess: () => queryClient.invalidateQueries(['drafts']),
    })

    const deleteMutation = useMutation({
        mutationFn: (id) => api.delete(`/drafts/${id}`),
        onSuccess: () => queryClient.invalidateQueries(['drafts']),
    })

    const handleGenerate = async (e) => {
        e.preventDefault()
        if (!workspaceId || !pageId) return alert('Need workspace and page first')
        setGenerating(true)
        try {
            await generateMutation.mutateAsync({ workspace_id: workspaceId, page_id: pageId, topic: topic || null, num_variants: numVariants })
        } finally { setGenerating(false) }
    }

    const canApprove = (status) => ['draft', 'pending_approval'].includes(status)
    const canReject = (status) => ['draft', 'pending_approval', 'approved'].includes(status)

    const STATUSES = ['', 'draft', 'pending_approval', 'approved', 'scheduled', 'published', 'failed']
    const statusBadge = {
        draft: 'bg-surface-700 text-surface-300',
        pending_approval: 'bg-amber-500/15 text-amber-400',
        approved: 'bg-emerald-500/15 text-emerald-400',
        scheduled: 'bg-primary-500/15 text-primary-400',
        published: 'bg-green-500/15 text-green-400',
        failed: 'bg-rose-500/15 text-rose-400',
        rejected: 'bg-rose-500/10 text-rose-300',
    }

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold text-white">Draft Posts</h1>
                    <p className="text-surface-400 text-sm mt-1">Generate dan kelola konten AI</p>
                </div>
                <button onClick={() => setShowGenerate(true)} className="btn-primary flex items-center gap-2">
                    <Sparkles className="w-4 h-4" /> Generate with AI
                </button>
            </div>

            {/* AI Generation Form */}
            {showGenerate && (
                <div className="glass-card p-6 animate-slide-up border-primary-500/30">
                    <h3 className="text-lg font-semibold text-white mb-4 flex items-center gap-2"><Sparkles className="w-5 h-5 text-primary-400" /> AI Content Generator</h3>
                    <form onSubmit={handleGenerate} className="space-y-4">
                        <div><label className="block text-sm font-medium text-surface-300 mb-1">Topic (optional)</label><input value={topic} onChange={e => setTopic(e.target.value)} className="input-field" placeholder="Topik spesifik, contoh: Promo Akhir Tahun" /></div>
                        <div><label className="block text-sm font-medium text-surface-300 mb-1">Variants: {numVariants}</label><input type="range" min={1} max={5} value={numVariants} onChange={e => setNumVariants(Number(e.target.value))} className="w-full accent-primary-500" /></div>
                        <div className="flex gap-3">
                            <button type="submit" disabled={generating} className="btn-primary flex items-center gap-2 disabled:opacity-50">
                                {generating ? <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" /> : <Sparkles className="w-4 h-4" />}
                                {generating ? 'Generating...' : 'Generate'}
                            </button>
                            <button type="button" onClick={() => setShowGenerate(false)} className="btn-secondary">Cancel</button>
                        </div>
                    </form>
                </div>
            )}

            {/* Filter */}
            <div className="flex gap-2 flex-wrap">
                {STATUSES.map(s => (
                    <button key={s} onClick={() => setFilter(s)} className={`px-4 py-1.5 text-sm rounded-lg transition ${filter === s ? 'bg-primary-600 text-white' : 'bg-surface-800 text-surface-400 hover:text-white'}`}>
                        {s || 'All'}
                    </button>
                ))}
            </div>

            {/* Drafts List */}
            <div className="space-y-4">
                {drafts?.map(draft => (
                    <div key={draft.id} className="glass-card p-6 hover:border-surface-600 transition-all group">
                        <div className="flex items-start justify-between mb-3">
                            <div className="flex items-center gap-3">
                                <FileText className="w-5 h-5 text-surface-500" />
                                <span className={`text-xs font-medium px-2.5 py-1 rounded-md ${statusBadge[draft.status] || 'bg-surface-700 text-surface-400'}`}>
                                    {draft.status.replace('_', ' ')}
                                </span>
                                {draft.ai_metadata_json?.model && (
                                    <span className="text-xs text-surface-500">AI: {draft.ai_metadata_json.model}</span>
                                )}
                            </div>
                            <div className="flex gap-1 opacity-0 group-hover:opacity-100 transition">
                                {/* Approve button — visible for draft & pending_approval */}
                                {canApprove(draft.status) && (
                                    <button
                                        onClick={() => approveMutation.mutate({ id: draft.id, action: 'approve' })}
                                        className="p-2 text-emerald-400 hover:bg-emerald-500/10 rounded-lg"
                                        title="Approve"
                                    >
                                        <CheckCircle className="w-4 h-4" />
                                    </button>
                                )}
                                {/* Reject button */}
                                {canReject(draft.status) && (
                                    <button
                                        onClick={() => approveMutation.mutate({ id: draft.id, action: 'reject' })}
                                        className="p-2 text-rose-400 hover:bg-rose-500/10 rounded-lg"
                                        title="Reject"
                                    >
                                        <ThumbsDown className="w-4 h-4" />
                                    </button>
                                )}
                                {/* Delete */}
                                <button onClick={() => deleteMutation.mutate(draft.id)} className="p-2 text-surface-400 hover:text-accent-rose rounded-lg" title="Delete">
                                    <Trash2 className="w-4 h-4" />
                                </button>
                            </div>
                        </div>
                        <p className="text-sm text-surface-200 whitespace-pre-wrap leading-relaxed">{draft.message}</p>
                        {draft.hashtags_json?.length > 0 && (
                            <div className="flex flex-wrap gap-2 mt-3">
                                {draft.hashtags_json.map((h, i) => <span key={i} className="text-xs text-primary-400 bg-primary-500/10 px-2 py-0.5 rounded-md">#{h}</span>)}
                            </div>
                        )}
                        <p className="text-xs text-surface-500 mt-3">{new Date(draft.created_at).toLocaleString('id-ID', { timeZone: 'Asia/Jakarta' })}</p>
                    </div>
                ))}
                {!drafts?.length && !isLoading && (
                    <div className="text-center py-16 text-surface-500">No drafts yet. Click "Generate with AI" to create content!</div>
                )}
            </div>
        </div>
    )
}
