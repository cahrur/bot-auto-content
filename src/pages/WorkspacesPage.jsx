import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../lib/api'
import { Plus, Pencil, Trash2, Building2 } from 'lucide-react'

export default function WorkspacesPage() {
    const queryClient = useQueryClient()
    const [showForm, setShowForm] = useState(false)
    const [editId, setEditId] = useState(null)
    const [name, setName] = useState('')
    const [description, setDescription] = useState('')

    const { data: workspaces, isLoading } = useQuery({
        queryKey: ['workspaces'],
        queryFn: () => api.get('/workspaces').then((r) => Array.isArray(r.data) ? r.data : []),
    })

    const createMutation = useMutation({
        mutationFn: (data) => api.post('/workspaces', data),
        onSuccess: () => { queryClient.invalidateQueries(['workspaces']); resetForm() },
    })

    const updateMutation = useMutation({
        mutationFn: ({ id, data }) => api.patch(`/workspaces/${id}`, data),
        onSuccess: () => { queryClient.invalidateQueries(['workspaces']); resetForm() },
    })

    const deleteMutation = useMutation({
        mutationFn: (id) => api.delete(`/workspaces/${id}`),
        onSuccess: () => queryClient.invalidateQueries(['workspaces']),
    })

    const resetForm = () => { setShowForm(false); setEditId(null); setName(''); setDescription('') }

    const handleSubmit = (e) => {
        e.preventDefault()
        const data = { name, description }
        if (editId) updateMutation.mutate({ id: editId, data })
        else createMutation.mutate(data)
    }

    const startEdit = (ws) => { setEditId(ws.id); setName(ws.name); setDescription(ws.description || ''); setShowForm(true) }

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold text-white">Workspaces</h1>
                    <p className="text-surface-400 text-sm mt-1">Kelola brand/workspace kamu</p>
                </div>
                <button onClick={() => { resetForm(); setShowForm(true) }} className="btn-primary flex items-center gap-2">
                    <Plus className="w-4 h-4" /> New Workspace
                </button>
            </div>

            {/* Form */}
            {showForm && (
                <div className="glass-card p-6 animate-slide-up">
                    <h3 className="text-lg font-semibold text-white mb-4">{editId ? 'Edit' : 'Create'} Workspace</h3>
                    <form onSubmit={handleSubmit} className="space-y-4">
                        <input value={name} onChange={(e) => setName(e.target.value)} className="input-field" placeholder="Workspace Name" required />
                        <textarea value={description} onChange={(e) => setDescription(e.target.value)} className="input-field" placeholder="Description (optional)" rows={3} />
                        <div className="flex gap-3">
                            <button type="submit" className="btn-primary">{editId ? 'Update' : 'Create'}</button>
                            <button type="button" onClick={resetForm} className="btn-secondary">Cancel</button>
                        </div>
                    </form>
                </div>
            )}

            {/* List */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                {workspaces?.map((ws) => (
                    <div key={ws.id} className="glass-card p-6 hover:border-surface-600 transition-all group">
                        <div className="flex items-start justify-between">
                            <div className="w-11 h-11 rounded-xl bg-gradient-to-br from-primary-600 to-accent-purple flex items-center justify-center mb-4">
                                <Building2 className="w-5 h-5 text-white" />
                            </div>
                            <div className="flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                                <button onClick={() => startEdit(ws)} className="p-2 text-surface-400 hover:text-white hover:bg-surface-700 rounded-lg transition">
                                    <Pencil className="w-4 h-4" />
                                </button>
                                <button onClick={() => deleteMutation.mutate(ws.id)} className="p-2 text-surface-400 hover:text-accent-rose hover:bg-accent-rose/10 rounded-lg transition">
                                    <Trash2 className="w-4 h-4" />
                                </button>
                            </div>
                        </div>
                        <h3 className="text-lg font-semibold text-white">{ws.name}</h3>
                        <p className="text-sm text-surface-400 mt-1 line-clamp-2">{ws.description || 'No description'}</p>
                        <p className="text-xs text-surface-500 mt-3">{new Date(ws.created_at).toLocaleDateString('id-ID')}</p>
                    </div>
                ))}
                {!workspaces?.length && !isLoading && (
                    <div className="col-span-full text-center py-16 text-surface-500">
                        No workspaces yet. Create one to get started!
                    </div>
                )}
            </div>
        </div>
    )
}
