import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import api from '../lib/api'
import { Settings, Facebook, Sparkles, Shield, Save, Eye, EyeOff, CheckCircle, Bot } from 'lucide-react'

const GROUP_META = {
    facebook: { label: 'Facebook App', icon: Facebook, color: 'from-blue-600 to-blue-400', desc: 'Konfigurasi Facebook App untuk OAuth & posting' },
    ai: { label: 'AI / LLM', icon: Sparkles, color: 'from-purple-600 to-purple-400', desc: 'Konfigurasi API untuk AI content generation' },
    posting: { label: 'Posting Rules', icon: Shield, color: 'from-emerald-600 to-emerald-400', desc: 'Batasan dan aturan posting otomatis' },
    autopilot: { label: 'Auto-Pilot 🤖', icon: Bot, color: 'from-amber-600 to-orange-400', desc: 'Auto generate konten AI & auto schedule posting' },
}

export default function SettingsPage() {
    const queryClient = useQueryClient()
    const [form, setForm] = useState({})
    const [visibleSecrets, setVisibleSecrets] = useState({})
    const [saved, setSaved] = useState(false)

    const { data: settings, isLoading } = useQuery({
        queryKey: ['settings'],
        queryFn: () => api.get('/settings').then(r => Array.isArray(r.data) ? r.data : []),
    })

    useEffect(() => {
        if (settings) {
            const map = {}
            settings.forEach(s => { map[s.key] = s.value || '' })
            setForm(map)
        }
    }, [settings])

    const updateMutation = useMutation({
        mutationFn: (updates) => api.put('/settings', updates),
        onSuccess: () => {
            queryClient.invalidateQueries(['settings'])
            setSaved(true)
            setTimeout(() => setSaved(false), 3000)
        },
    })

    const handleSave = (group) => {
        const groupKeys = settings.filter(s => s.group === group).map(s => s.key)
        const updates = groupKeys.map(key => ({ key, value: form[key] || '' }))
        updateMutation.mutate(updates)
    }

    const toggleSecret = (key) => {
        setVisibleSecrets(prev => ({ ...prev, [key]: !prev[key] }))
    }

    // Group settings
    const groups = {}
    settings?.forEach(s => {
        if (!groups[s.group]) groups[s.group] = []
        groups[s.group].push(s)
    })

    if (isLoading) {
        return (
            <div className="flex items-center justify-center py-20">
                <div className="w-8 h-8 border-3 border-primary-500 border-t-transparent rounded-full animate-spin" />
            </div>
        )
    }

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold text-white flex items-center gap-2">
                        <Settings className="w-6 h-6 text-primary-400" /> Settings
                    </h1>
                    <p className="text-surface-400 text-sm mt-1">Konfigurasi aplikasi BotFB</p>
                </div>
                {saved && (
                    <div className="flex items-center gap-2 text-emerald-400 animate-fade-in">
                        <CheckCircle className="w-5 h-5" />
                        <span className="text-sm font-medium">Saved!</span>
                    </div>
                )}
            </div>

            {Object.entries(groups).map(([group, items]) => {
                const meta = GROUP_META[group] || { label: group, icon: Settings, color: 'from-surface-600 to-surface-400', desc: '' }
                const Icon = meta.icon

                return (
                    <div key={group} className="glass-card overflow-hidden">
                        {/* Group Header */}
                        <div className="px-6 py-4 border-b border-surface-700/50 flex items-center justify-between">
                            <div className="flex items-center gap-3">
                                <div className={`w-10 h-10 rounded-xl bg-gradient-to-br ${meta.color} flex items-center justify-center`}>
                                    <Icon className="w-5 h-5 text-white" />
                                </div>
                                <div>
                                    <h2 className="text-lg font-semibold text-white">{meta.label}</h2>
                                    <p className="text-xs text-surface-500">{meta.desc}</p>
                                </div>
                            </div>
                            <button
                                onClick={() => handleSave(group)}
                                disabled={updateMutation.isPending}
                                className="btn-primary flex items-center gap-2 text-sm px-4 py-2"
                            >
                                <Save className="w-4 h-4" />
                                {updateMutation.isPending ? 'Saving...' : 'Save'}
                            </button>
                        </div>

                        {/* Fields */}
                        <div className="p-6 space-y-4">
                            {items.map(item => (
                                <div key={item.key} className="flex flex-col sm:flex-row sm:items-center gap-2">
                                    <label className="text-sm font-medium text-surface-300 w-full sm:w-56 flex-shrink-0">
                                        {item.label || item.key}
                                    </label>
                                    <div className="relative flex-1">
                                        <input
                                            type={item.is_secret && !visibleSecrets[item.key] ? 'password' : 'text'}
                                            value={form[item.key] || ''}
                                            onChange={e => setForm(prev => ({ ...prev, [item.key]: e.target.value }))}
                                            className="input-field pr-12 text-sm"
                                            placeholder={item.label || item.key}
                                        />
                                        {item.is_secret ? (
                                            <button
                                                type="button"
                                                onClick={() => toggleSecret(item.key)}
                                                className="absolute right-3 top-1/2 -translate-y-1/2 text-surface-400 hover:text-white transition"
                                            >
                                                {visibleSecrets[item.key] ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                                            </button>
                                        ) : null}
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>
                )
            })}
        </div>
    )
}
