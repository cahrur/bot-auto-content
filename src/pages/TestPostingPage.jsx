import { useState } from 'react'
import { useQuery, useMutation } from '@tanstack/react-query'
import api from '../lib/api'
import { Send, CheckCircle, XCircle, Zap, AlertTriangle } from 'lucide-react'

export default function TestPostingPage() {
    const [selectedPage, setSelectedPage] = useState('')
    const [message, setMessage] = useState('🔥 Test posting dari BotFB! Ini adalah test otomatis.\n\nJika kamu melihat post ini, berarti koneksi Facebook sudah berhasil! ✅\n\n#BotFB #TestPost')
    const [result, setResult] = useState(null)

    const { data: workspaces } = useQuery({ queryKey: ['workspaces'], queryFn: () => api.get('/workspaces').then(r => r.data) })
    const workspaceId = workspaces?.[0]?.id

    const { data: pages, isLoading: loadingPages } = useQuery({
        queryKey: ['fb-pages', workspaceId],
        queryFn: () => api.get('/facebook/pages', { params: { workspace_id: workspaceId } }).then(r => Array.isArray(r.data) ? r.data : []),
        enabled: !!workspaceId,
    })

    const postMutation = useMutation({
        mutationFn: (data) => api.post('/facebook/test-post', data),
        onSuccess: (res) => {
            setResult(res.data)
        },
        onError: (err) => {
            setResult({ success: false, error: err.response?.data?.detail || err.message })
        },
    })

    const handleSubmit = (e) => {
        e.preventDefault()
        if (!selectedPage || !message.trim()) return
        setResult(null)
        postMutation.mutate({ page_id: Number(selectedPage), message: message.trim() })
    }

    return (
        <div className="space-y-6">
            <div>
                <h1 className="text-2xl font-bold text-white flex items-center gap-3">
                    <Zap className="w-6 h-6 text-amber-400" /> Test Posting
                </h1>
                <p className="text-surface-400 text-sm mt-1">
                    Kirim test post ke Facebook Page untuk memastikan koneksi berfungsi
                </p>
            </div>

            {/* Warning */}
            <div className="flex items-start gap-3 p-4 rounded-xl bg-amber-500/10 border border-amber-500/20">
                <AlertTriangle className="w-5 h-5 text-amber-400 flex-shrink-0 mt-0.5" />
                <div className="text-sm text-amber-200">
                    <strong>Perhatian:</strong> Post ini akan <strong>benar-benar terkirim</strong> ke Facebook Page kamu.
                    Gunakan pesan test yang aman, dan hapus dari Facebook setelah testing.
                </div>
            </div>

            {/* Form */}
            <div className="glass-card p-6">
                <h3 className="text-lg font-semibold text-white mb-4">Kirim Test Post</h3>
                <form onSubmit={handleSubmit} className="space-y-4">
                    <div>
                        <label className="block text-sm font-medium text-surface-300 mb-1">Facebook Page</label>
                        <select
                            value={selectedPage}
                            onChange={e => setSelectedPage(e.target.value)}
                            className="input-field"
                            required
                        >
                            <option value="">Pilih page...</option>
                            {pages?.map(p => (
                                <option key={p.id} value={p.id}>{p.page_name} ({p.page_id})</option>
                            ))}
                        </select>
                        {!loadingPages && pages?.length === 0 && (
                            <p className="text-xs text-rose-400 mt-1">Belum ada page terhubung. Connect dulu di Facebook Pages.</p>
                        )}
                    </div>
                    <div>
                        <label className="block text-sm font-medium text-surface-300 mb-1">Pesan</label>
                        <textarea
                            value={message}
                            onChange={e => setMessage(e.target.value)}
                            className="input-field"
                            rows={6}
                            placeholder="Tulis pesan test..."
                            required
                        />
                        <p className="text-xs text-surface-500 mt-1">{message.length} karakter</p>
                    </div>
                    <button
                        type="submit"
                        disabled={postMutation.isPending || !selectedPage}
                        className="btn-primary flex items-center gap-2 disabled:opacity-50"
                    >
                        {postMutation.isPending ? (
                            <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                        ) : (
                            <Send className="w-4 h-4" />
                        )}
                        {postMutation.isPending ? 'Mengirim...' : 'Kirim ke Facebook'}
                    </button>
                </form>
            </div>

            {/* Result */}
            {result && (
                <div className={`glass-card p-6 animate-slide-up ${result.success ? 'border-emerald-500/30' : 'border-rose-500/30'}`}>
                    <div className="flex items-center gap-3 mb-3">
                        {result.success ? (
                            <CheckCircle className="w-6 h-6 text-emerald-400" />
                        ) : (
                            <XCircle className="w-6 h-6 text-rose-400" />
                        )}
                        <h3 className={`text-lg font-semibold ${result.success ? 'text-emerald-400' : 'text-rose-400'}`}>
                            {result.success ? 'Berhasil Terkirim! 🎉' : 'Gagal Mengirim'}
                        </h3>
                    </div>
                    {result.success && result.fb_post_id && (
                        <div className="space-y-2">
                            <p className="text-sm text-surface-300">
                                <strong>FB Post ID:</strong> <code className="text-primary-400">{result.fb_post_id}</code>
                            </p>
                            <a
                                href={`https://www.facebook.com/${result.fb_post_id}`}
                                target="_blank"
                                rel="noreferrer"
                                className="text-sm text-primary-400 hover:text-primary-300 underline"
                            >
                                Lihat post di Facebook →
                            </a>
                        </div>
                    )}
                    {!result.success && result.error && (
                        <div className="bg-rose-500/10 rounded-lg p-3 mt-2">
                            <p className="text-sm text-rose-300 font-mono break-all">{result.error}</p>
                        </div>
                    )}
                </div>
            )}
        </div>
    )
}
