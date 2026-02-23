import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../lib/api'
import { Shield, Plus, Save, Trash2, Zap, MessageSquare, Target } from 'lucide-react'

const CONTENT_STYLES = [
    { value: 'storytelling', label: '📖 Storytelling', desc: 'Cerita personal yang relatable' },
    { value: 'tips_listicle', label: '📋 Tips & Listicle', desc: 'Tips praktis format list' },
    { value: 'question', label: '❓ Question', desc: 'Pertanyaan yang pancing komentar' },
    { value: 'controversial', label: '🔥 Controversial', desc: 'Opini berani yang bikin diskusi' },
    { value: 'motivation', label: '💪 Motivation', desc: 'Inspirasi yang bikin share' },
    { value: 'behind_the_scene', label: '🎬 Behind the Scene', desc: 'Proses kerja yang bangun trust' },
]

const DEFAULT_HOOKS = `Gue hampir nyerah, sampai akhirnya...
3 hal yang jarang orang tau tentang {niche}...
Ini kesalahan yang 90% orang masih lakuin...
Bukan bermaksud sombong, tapi...
Cerita ini mengubah cara pandang gue...`

const DEFAULT_CTAS = `Tag teman kamu yang perlu baca ini!
Share kalau kamu setuju 👊
Tulis di komentar, kamu tim yang mana?
Save postingan ini buat nanti!
Setuju atau nggak? Drop pendapat lo!`

export default function ContentRulesPage() {
    const queryClient = useQueryClient()
    const [showForm, setShowForm] = useState(false)
    const [form, setForm] = useState({
        brand_voice: '', tone: 'casual', products_description: '', target_persona: '',
        pain_points: '', posting_goal: 'engagement', banned_words: '', cta_format: '',
        max_caption_length: 500, language: 'id',
        content_style: 'storytelling', hook_template: DEFAULT_HOOKS, engagement_cta: DEFAULT_CTAS,
    })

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
        createMutation.mutate({
            ...form,
            workspace_id: workspaceId,
            banned_words: form.banned_words.split(',').map(w => w.trim()).filter(Boolean),
        })
    }

    const updateField = (field, value) => setForm(prev => ({ ...prev, [field]: value }))

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold text-white flex items-center gap-2">
                        <Zap className="w-6 h-6 text-yellow-400" /> Content Rules
                    </h1>
                    <p className="text-surface-400 text-sm mt-1">Konfigurasi AI untuk konten viral FB Pro</p>
                </div>
                <button onClick={() => setShowForm(true)} className="btn-primary flex items-center gap-2">
                    <Plus className="w-4 h-4" /> New Rule
                </button>
            </div>

            {showForm && (
                <div className="glass-card p-6 animate-slide-up space-y-6">
                    <h3 className="text-lg font-semibold text-white">🚀 Create Content Rule</h3>
                    <form onSubmit={handleSubmit} className="space-y-6">

                        {/* Section: Brand DNA */}
                        <div className="space-y-1">
                            <h4 className="text-sm font-semibold text-primary-400 uppercase tracking-wider flex items-center gap-2">
                                <Shield className="w-4 h-4" /> Brand DNA
                            </h4>
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-3">
                                <div className="md:col-span-2">
                                    <label className="block text-sm font-medium text-surface-300 mb-1">Brand Voice</label>
                                    <textarea value={form.brand_voice} onChange={(e) => updateField('brand_voice', e.target.value)} className="input-field" placeholder="Contoh: Santai kayak ngobrol sama temen, pakai bahasa sehari-hari, sesekali pakai slang" rows={2} />
                                </div>
                                <div>
                                    <label className="block text-sm font-medium text-surface-300 mb-1">Tone</label>
                                    <select value={form.tone} onChange={(e) => updateField('tone', e.target.value)} className="input-field">
                                        <option value="casual">🗣️ Casual</option>
                                        <option value="friendly">😊 Friendly</option>
                                        <option value="humorous">😂 Humorous</option>
                                        <option value="professional">💼 Professional</option>
                                        <option value="formal">📜 Formal</option>
                                    </select>
                                </div>
                                <div>
                                    <label className="block text-sm font-medium text-surface-300 mb-1">Bahasa</label>
                                    <select value={form.language} onChange={(e) => updateField('language', e.target.value)} className="input-field">
                                        <option value="id">🇮🇩 Indonesia</option>
                                        <option value="en">🇬🇧 English</option>
                                        <option value="id-casual">🇮🇩 Indo Gaul (lo/gue)</option>
                                    </select>
                                </div>
                                <div className="md:col-span-2">
                                    <label className="block text-sm font-medium text-surface-300 mb-1">Produk / Jasa</label>
                                    <textarea value={form.products_description} onChange={(e) => updateField('products_description', e.target.value)} className="input-field" placeholder="Deskripsi produk/jasa yang dipromosikan" rows={2} />
                                </div>
                                <div>
                                    <label className="block text-sm font-medium text-surface-300 mb-1">Target Audiens</label>
                                    <textarea value={form.target_persona} onChange={(e) => updateField('target_persona', e.target.value)} className="input-field" placeholder="Usia 25-35, pengusaha online, butuh scale up" rows={2} />
                                </div>
                                <div>
                                    <label className="block text-sm font-medium text-surface-300 mb-1">Pain Points</label>
                                    <textarea value={form.pain_points} onChange={(e) => updateField('pain_points', e.target.value)} className="input-field" placeholder="Masalah yang diselesaikan produk kamu" rows={2} />
                                </div>
                            </div>
                        </div>

                        {/* Section: Engagement Strategy */}
                        <div className="space-y-1">
                            <h4 className="text-sm font-semibold text-yellow-400 uppercase tracking-wider flex items-center gap-2">
                                <Zap className="w-4 h-4" /> Engagement Strategy
                            </h4>
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-3">
                                <div>
                                    <label className="block text-sm font-medium text-surface-300 mb-1">Posting Goal</label>
                                    <select value={form.posting_goal} onChange={(e) => updateField('posting_goal', e.target.value)} className="input-field">
                                        <option value="engagement">🔥 Max Engagement (Like, Share, Comment)</option>
                                        <option value="awareness">📢 Brand Awareness</option>
                                        <option value="lead">🎯 Lead Generation</option>
                                        <option value="sales">💰 Sales</option>
                                    </select>
                                </div>
                                <div>
                                    <label className="block text-sm font-medium text-surface-300 mb-1">Content Style</label>
                                    <select value={form.content_style} onChange={(e) => updateField('content_style', e.target.value)} className="input-field">
                                        {CONTENT_STYLES.map(s => (
                                            <option key={s.value} value={s.value}>{s.label} — {s.desc}</option>
                                        ))}
                                    </select>
                                </div>
                                <div className="md:col-span-2">
                                    <label className="block text-sm font-medium text-surface-300 mb-1">
                                        🎣 Hook Templates <span className="text-surface-500">(1 per baris — AI akan pakai sebagai inspirasi)</span>
                                    </label>
                                    <textarea value={form.hook_template} onChange={(e) => updateField('hook_template', e.target.value)} className="input-field font-mono text-sm" placeholder={DEFAULT_HOOKS} rows={5} />
                                </div>
                                <div className="md:col-span-2">
                                    <label className="block text-sm font-medium text-surface-300 mb-1">
                                        📣 Engagement CTA <span className="text-surface-500">(1 per baris — ajakan di akhir post)</span>
                                    </label>
                                    <textarea value={form.engagement_cta} onChange={(e) => updateField('engagement_cta', e.target.value)} className="input-field font-mono text-sm" placeholder={DEFAULT_CTAS} rows={5} />
                                </div>
                            </div>
                        </div>

                        {/* Section: Guardrails */}
                        <div className="space-y-1">
                            <h4 className="text-sm font-semibold text-accent-rose uppercase tracking-wider flex items-center gap-2">
                                <Target className="w-4 h-4" /> Guardrails
                            </h4>
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-3">
                                <div>
                                    <label className="block text-sm font-medium text-surface-300 mb-1">Banned Words (comma-separated)</label>
                                    <input value={form.banned_words} onChange={(e) => updateField('banned_words', e.target.value)} className="input-field" placeholder="scam, clickbait, hoax" />
                                </div>
                                <div>
                                    <label className="block text-sm font-medium text-surface-300 mb-1">CTA Format</label>
                                    <input value={form.cta_format} onChange={(e) => updateField('cta_format', e.target.value)} className="input-field" placeholder="Tag teman, Share, Comment" />
                                </div>
                                <div>
                                    <label className="block text-sm font-medium text-surface-300 mb-1">Max Caption Length</label>
                                    <input type="number" value={form.max_caption_length} onChange={(e) => updateField('max_caption_length', parseInt(e.target.value))} className="input-field" min={100} max={5000} />
                                </div>
                            </div>
                        </div>

                        <div className="flex gap-3 pt-2">
                            <button type="submit" disabled={createMutation.isPending} className="btn-primary flex items-center gap-2">
                                <Save className="w-4 h-4" /> {createMutation.isPending ? 'Saving...' : 'Save Rule'}
                            </button>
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
                                <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-yellow-500 to-orange-600 flex items-center justify-center">
                                    <Zap className="w-5 h-5 text-white" />
                                </div>
                                <div className="flex flex-wrap gap-2">
                                    <span className="badge badge-approved">{rule.tone}</span>
                                    <span className="badge badge-scheduled">{rule.posting_goal}</span>
                                    <span className="badge" style={{ background: 'rgba(234, 179, 8, 0.15)', color: '#eab308', border: '1px solid rgba(234, 179, 8, 0.3)' }}>
                                        {CONTENT_STYLES.find(s => s.value === rule.content_style)?.label || rule.content_style}
                                    </span>
                                </div>
                            </div>
                            <button onClick={() => deleteMutation.mutate(rule.id)} className="p-2 text-surface-400 hover:text-accent-rose rounded-lg opacity-0 group-hover:opacity-100 transition">
                                <Trash2 className="w-4 h-4" />
                            </button>
                        </div>
                        <div className="grid grid-cols-2 md:grid-cols-3 gap-4 mt-4 text-sm">
                            <div><span className="text-surface-500">Voice:</span> <span className="text-surface-200">{rule.brand_voice || '—'}</span></div>
                            <div><span className="text-surface-500">Language:</span> <span className="text-surface-200">{rule.language}</span></div>
                            <div><span className="text-surface-500">Max Length:</span> <span className="text-surface-200">{rule.max_caption_length}</span></div>
                            <div><span className="text-surface-500">Target:</span> <span className="text-surface-200">{rule.target_persona || '—'}</span></div>
                            <div><span className="text-surface-500">Banned:</span> <span className="text-surface-200">{rule.banned_words?.join(', ') || '—'}</span></div>
                            <div><span className="text-surface-500">Products:</span> <span className="text-surface-200 line-clamp-1">{rule.products_description || '—'}</span></div>
                        </div>
                        {(rule.hook_template || rule.engagement_cta) && (
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-4 text-sm">
                                {rule.hook_template && (
                                    <div className="bg-surface-900/50 rounded-lg p-3">
                                        <span className="text-yellow-400 text-xs font-semibold">🎣 HOOKS</span>
                                        <p className="text-surface-300 mt-1 whitespace-pre-line text-xs line-clamp-3">{rule.hook_template}</p>
                                    </div>
                                )}
                                {rule.engagement_cta && (
                                    <div className="bg-surface-900/50 rounded-lg p-3">
                                        <span className="text-green-400 text-xs font-semibold">📣 CTA</span>
                                        <p className="text-surface-300 mt-1 whitespace-pre-line text-xs line-clamp-3">{rule.engagement_cta}</p>
                                    </div>
                                )}
                            </div>
                        )}
                    </div>
                ))}
                {!rules?.length && !isLoading && (
                    <div className="text-center py-16">
                        <Zap className="w-12 h-12 text-yellow-400/30 mx-auto mb-3" />
                        <p className="text-surface-400">Belum ada content rules.</p>
                        <p className="text-surface-500 text-sm mt-1">Buat rules untuk mulai generate konten viral! 🔥</p>
                    </div>
                )}
            </div>
        </div>
    )
}
