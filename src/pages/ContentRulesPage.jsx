import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../lib/api'
import { Shield, Plus, Save, Trash2 } from 'lucide-react'

export default function ContentRulesPage() {
    const queryClient = useQueryClient()
    const [showForm, setShowForm] = useState(false)
    const [form, setForm] = useState({ brand_voice: '', tone: 'professional', products_description: '', target_persona: '', pain_points: '', posting_goal: 'engagement', banned_words: '', cta_format: '', max_caption_length: 2000, language: 'id' })

    const { data: workspaces } = useQuery({ queryKey: ['workspaces'], queryFn: () => api.get('/workspaces').then((r) => Array.isArray(r.data) ? r.data : []) })
    const workspaceId = workspaces?.[0]?.id

    const { data: rules, isLoading } = useQuery({
        queryKey: ['content-rules', workspaceId],
        queryFn: () => api.get('/content-rules', { params: { workspace_id: workspaceId } }).then((r) => Array.isArray(r.data) ? r.data : []),
        enabled: !!workspaceId,
    })

    const createMutation = useMutation({
        mutationFn: (data) => api.post('/content-rules', data),
        onSuccess: () => { queryClient.invalidateQueries(['content-rules']); setShowForm(false) },
    })

    const deleteMutation = useMutation({
        mutationFn: (id) => api.delete(`/content-rules/${id}`),
        onSuccess: () => queryClient.invalidateQueries(['content-rules']),
    })

    const handleSubmit = (e) => {
        e.preventDefault()
        createMutation.mutate({ ...form, workspace_id: workspaceId, banned_words: form.banned_words.split(',').map(w => w.trim()).filter(Boolean) })
    }

    const updateField = (field, value) => setForm(prev => ({ ...prev, [field]: value }))

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold text-white">Content Rules</h1>
                    <p className="text-surface-400 text-sm mt-1">Konfigurasi brand DNA untuk AI content generation</p>
                </div>
                <button onClick={() => setShowForm(true)} className="btn-primary flex items-center gap-2">
                    <Plus className="w-4 h-4" /> New Rule
                </button>
            </div>

            {showForm && (
                <div className="glass-card p-6 animate-slide-up">
                    <h3 className="text-lg font-semibold text-white mb-4">Create Content Rule</h3>
                    <form onSubmit={handleSubmit} className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div className="md:col-span-2">
                            <label className="block text-sm font-medium text-surface-300 mb-1">Brand Voice</label>
                            <textarea value={form.brand_voice} onChange={(e) => updateField('brand_voice', e.target.value)} className="input-field" placeholder="Gaya bahasa brand, contoh: 'Santai tapi informatif, pakai bahasa anak muda'" rows={2} />
                        </div>
                        <div><label className="block text-sm font-medium text-surface-300 mb-1">Tone</label><select value={form.tone} onChange={(e) => updateField('tone', e.target.value)} className="input-field"><option value="professional">Professional</option><option value="casual">Casual</option><option value="friendly">Friendly</option><option value="formal">Formal</option><option value="humorous">Humorous</option></select></div>
                        <div><label className="block text-sm font-medium text-surface-300 mb-1">Posting Goal</label><select value={form.posting_goal} onChange={(e) => updateField('posting_goal', e.target.value)} className="input-field"><option value="engagement">Engagement</option><option value="awareness">Awareness</option><option value="lead">Lead Gen</option><option value="sales">Sales</option></select></div>
                        <div className="md:col-span-2"><label className="block text-sm font-medium text-surface-300 mb-1">Products/Services</label><textarea value={form.products_description} onChange={(e) => updateField('products_description', e.target.value)} className="input-field" placeholder="Deskripsi produk/jasa" rows={2} /></div>
                        <div><label className="block text-sm font-medium text-surface-300 mb-1">Target Persona</label><textarea value={form.target_persona} onChange={(e) => updateField('target_persona', e.target.value)} className="input-field" placeholder="Siapa target audience?" rows={2} /></div>
                        <div><label className="block text-sm font-medium text-surface-300 mb-1">Pain Points</label><textarea value={form.pain_points} onChange={(e) => updateField('pain_points', e.target.value)} className="input-field" placeholder="Masalah yg diselesaikan" rows={2} /></div>
                        <div><label className="block text-sm font-medium text-surface-300 mb-1">Banned Words (comma-separated)</label><input value={form.banned_words} onChange={(e) => updateField('banned_words', e.target.value)} className="input-field" placeholder="scam, clickbait, hoax" /></div>
                        <div><label className="block text-sm font-medium text-surface-300 mb-1">CTA Format</label><input value={form.cta_format} onChange={(e) => updateField('cta_format', e.target.value)} className="input-field" placeholder="Hubungi kami di..." /></div>
                        <div className="md:col-span-2 flex gap-3">
                            <button type="submit" className="btn-primary flex items-center gap-2"><Save className="w-4 h-4" /> Save Rule</button>
                            <button type="button" onClick={() => setShowForm(false)} className="btn-secondary">Cancel</button>
                        </div>
                    </form>
                </div>
            )}

            <div className="space-y-4">
                {rules?.map((rule) => (
                    <div key={rule.id} className="glass-card p-6 hover:border-surface-600 transition-all group">
                        <div className="flex items-start justify-between">
                            <div className="flex items-center gap-3">
                                <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-accent-purple to-primary-600 flex items-center justify-center">
                                    <Shield className="w-5 h-5 text-white" />
                                </div>
                                <div>
                                    <span className="badge badge-approved">{rule.tone}</span>
                                    <span className="badge badge-scheduled ml-2">{rule.posting_goal}</span>
                                </div>
                            </div>
                            <button onClick={() => deleteMutation.mutate(rule.id)} className="p-2 text-surface-400 hover:text-accent-rose rounded-lg opacity-0 group-hover:opacity-100 transition">
                                <Trash2 className="w-4 h-4" />
                            </button>
                        </div>
                        <div className="grid grid-cols-2 gap-4 mt-4 text-sm">
                            <div><span className="text-surface-500">Voice:</span> <span className="text-surface-200">{rule.brand_voice || '—'}</span></div>
                            <div><span className="text-surface-500">Language:</span> <span className="text-surface-200">{rule.language}</span></div>
                            <div><span className="text-surface-500">Max Length:</span> <span className="text-surface-200">{rule.max_caption_length}</span></div>
                            <div><span className="text-surface-500">Banned:</span> <span className="text-surface-200">{rule.banned_words?.join(', ') || '—'}</span></div>
                        </div>
                    </div>
                ))}
                {!rules?.length && !isLoading && (
                    <div className="text-center py-16 text-surface-500">No content rules yet. Create one to configure AI generation!</div>
                )}
            </div>
        </div>
    )
}
