import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../lib/api'
import { Facebook, ExternalLink, Trash2, Link2 } from 'lucide-react'

export default function FacebookPagesPage() {
    const queryClient = useQueryClient()

    const { data: workspaces } = useQuery({
        queryKey: ['workspaces'],
        queryFn: () => api.get('/workspaces').then((r) => Array.isArray(r.data) ? r.data : []),
    })

    const workspaceId = workspaces?.[0]?.id

    const { data: pages, isLoading } = useQuery({
        queryKey: ['fb-pages', workspaceId],
        queryFn: () => api.get('/facebook/pages', { params: { workspace_id: workspaceId } }).then((r) => Array.isArray(r.data) ? r.data : []),
        enabled: !!workspaceId,
    })

    const deleteMutation = useMutation({
        mutationFn: (id) => api.delete(`/facebook/pages/${id}`),
        onSuccess: () => queryClient.invalidateQueries(['fb-pages']),
    })

    const handleConnect = async () => {
        if (!workspaceId) return alert('Create a workspace first')
        try {
            const { data } = await api.get('/facebook/oauth/start', { params: { workspace_id: workspaceId } })
            window.location.href = data.redirect_url
        } catch (err) {
            alert(err.response?.data?.detail || 'Failed to start OAuth')
        }
    }

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold text-white">Facebook Pages</h1>
                    <p className="text-surface-400 text-sm mt-1">Kelola halaman Facebook yang terhubung</p>
                </div>
                <button onClick={handleConnect} className="btn-primary flex items-center gap-2">
                    <Link2 className="w-4 h-4" /> Connect Page
                </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                {pages?.map((page) => (
                    <div key={page.id} className="glass-card p-6 hover:border-surface-600 transition-all group">
                        <div className="flex items-start justify-between">
                            <div className="w-11 h-11 rounded-xl bg-gradient-to-br from-blue-600 to-blue-400 flex items-center justify-center mb-4">
                                <Facebook className="w-5 h-5 text-white" />
                            </div>
                            <button
                                onClick={() => deleteMutation.mutate(page.id)}
                                className="p-2 text-surface-400 hover:text-accent-rose hover:bg-accent-rose/10 rounded-lg transition opacity-0 group-hover:opacity-100"
                            >
                                <Trash2 className="w-4 h-4" />
                            </button>
                        </div>
                        <h3 className="text-lg font-semibold text-white">{page.page_name}</h3>
                        <p className="text-xs text-surface-500 mt-1 font-mono">ID: {page.page_id}</p>
                        <a
                            href={`https://facebook.com/${page.page_id}`}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 text-xs text-primary-400 hover:text-primary-300 mt-3"
                        >
                            <ExternalLink className="w-3 h-3" /> View on Facebook
                        </a>
                    </div>
                ))}
                {!pages?.length && !isLoading && (
                    <div className="col-span-full text-center py-16 text-surface-500">
                        No pages connected. Click "Connect Page" to link your Facebook Page.
                    </div>
                )}
            </div>
        </div>
    )
}
