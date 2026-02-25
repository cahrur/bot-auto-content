import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import api from '../lib/api'
import {
    BarChart3, TrendingUp, Eye, Users, Heart, Share2, MessageCircle,
    MousePointerClick, Sparkles, Trophy, ArrowUpRight, Lightbulb, Clock, RefreshCw,
} from 'lucide-react'

function StatCard({ icon: Icon, label, value, color }) {
    return (
        <div className="glass-card p-4 flex items-center gap-3">
            <div className={`w-10 h-10 rounded-xl bg-gradient-to-br ${color} flex items-center justify-center flex-shrink-0`}>
                <Icon className="w-5 h-5 text-white" />
            </div>
            <div>
                <p className="text-xs text-surface-500">{label}</p>
                <p className="text-lg font-bold text-white">{typeof value === 'number' ? value.toLocaleString() : value}</p>
            </div>
        </div>
    )
}

function TopPostCard({ insight, rank }) {
    const rankColors = ['from-yellow-500 to-amber-400', 'from-slate-400 to-slate-300', 'from-amber-700 to-amber-600']
    return (
        <div className="glass-card p-4 flex gap-4 items-start">
            <div className={`w-8 h-8 rounded-lg bg-gradient-to-br ${rankColors[rank] || 'from-surface-600 to-surface-400'} flex items-center justify-center flex-shrink-0 text-sm font-bold text-white`}>
                #{rank + 1}
            </div>
            <div className="flex-1 min-w-0">
                <p className="text-sm text-surface-300 line-clamp-2">{insight.post_message || 'No message'}</p>
                <div className="flex items-center gap-4 mt-2 text-xs text-surface-500">
                    <span className="flex items-center gap-1"><Eye className="w-3 h-3" /> {(insight.reach || 0).toLocaleString()}</span>
                    <span className="flex items-center gap-1"><Heart className="w-3 h-3" /> {(insight.reactions_total || 0).toLocaleString()}</span>
                    <span className="flex items-center gap-1"><Share2 className="w-3 h-3" /> {(insight.shares || 0).toLocaleString()}</span>
                    <span className="flex items-center gap-1"><MessageCircle className="w-3 h-3" /> {(insight.comments || 0).toLocaleString()}</span>
                </div>
            </div>
            <div className="text-right flex-shrink-0">
                <div className="text-lg font-bold text-primary-400">{insight.performance_score}</div>
                <p className="text-[10px] text-surface-500">Score</p>
                <p className="text-xs text-emerald-400 mt-1">{insight.engagement_rate}% ER</p>
            </div>
        </div>
    )
}

function SuggestionCard({ suggestion, index }) {
    return (
        <div className="glass-card p-5 border-l-2 border-primary-500">
            <div className="flex items-start justify-between mb-3">
                <div className="flex items-center gap-2">
                    <Lightbulb className="w-4 h-4 text-yellow-400" />
                    <span className="text-sm font-medium text-white">Saran #{index + 1}</span>
                    {suggestion.type && (
                        <span className="text-[10px] px-2 py-0.5 bg-primary-500/20 text-primary-300 rounded-full">{suggestion.type}</span>
                    )}
                </div>
                {suggestion.best_time && (
                    <span className="text-[10px] text-surface-500 flex items-center gap-1"><Clock className="w-3 h-3" /> {suggestion.best_time}</span>
                )}
            </div>
            <p className="text-sm text-surface-300 whitespace-pre-wrap leading-relaxed">{suggestion.message}</p>
            {suggestion.reasoning && (
                <p className="text-xs text-surface-500 mt-3 italic">💡 {suggestion.reasoning}</p>
            )}
            {suggestion.hashtags && suggestion.hashtags.length > 0 && (
                <div className="flex flex-wrap gap-1.5 mt-3">
                    {suggestion.hashtags.map((tag, i) => (
                        <span key={i} className="text-[11px] px-2 py-0.5 bg-primary-600/20 text-primary-300 rounded-full">#{tag}</span>
                    ))}
                </div>
            )}
        </div>
    )
}

export default function AnalyticsPage() {
    const [tab, setTab] = useState('overview')
    const [sugTopic, setSugTopic] = useState('')
    const [refreshing, setRefreshing] = useState(false)
    const queryClient = useQueryClient()

    const refreshInsights = async () => {
        setRefreshing(true)
        try {
            await api.post('/debug/fetch-insights')
            queryClient.invalidateQueries(['analytics-summary'])
            queryClient.invalidateQueries(['analytics-insights'])
        } catch (err) {
            alert(`Error: ${err.response?.data?.detail || err.message}`)
        } finally {
            setRefreshing(false)
        }
    }

    const { data: summary, isLoading: loadingSummary } = useQuery({
        queryKey: ['analytics-summary'],
        queryFn: () => api.get('/analytics/summary').then(r => r.data),
    })

    const { data: insights, isLoading: loadingInsights } = useQuery({
        queryKey: ['analytics-insights'],
        queryFn: () => api.get('/analytics/insights').then(r => Array.isArray(r.data) ? r.data : []),
    })

    const { data: suggestions, isLoading: loadingSuggestions, refetch: refetchSuggestions } = useQuery({
        queryKey: ['analytics-suggestions', sugTopic],
        queryFn: () => api.get('/analytics/ai-suggestions', { params: { topic: sugTopic || undefined } }).then(r => r.data),
        enabled: tab === 'ai',
    })

    const tabs = [
        { id: 'overview', label: 'Overview', icon: BarChart3 },
        { id: 'posts', label: 'Top Posts', icon: Trophy },
        { id: 'ai', label: 'AI Suggestions', icon: Sparkles },
    ]

    if (loadingSummary) {
        return (
            <div className="flex items-center justify-center py-20">
                <div className="w-8 h-8 border-3 border-primary-500 border-t-transparent rounded-full animate-spin" />
            </div>
        )
    }

    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold text-white flex items-center gap-2">
                        <BarChart3 className="w-6 h-6 text-primary-400" /> Analytics
                    </h1>
                    <p className="text-surface-400 text-sm mt-1">Performa konten dan AI suggestions</p>
                </div>
                <button
                    onClick={refreshInsights}
                    disabled={refreshing}
                    className="btn-primary flex items-center gap-2 text-sm px-4 py-2"
                >
                    <RefreshCw className={`w-4 h-4 ${refreshing ? 'animate-spin' : ''}`} />
                    {refreshing ? 'Fetching...' : 'Refresh Insights'}
                </button>
            </div>

            {/* Tabs */}
            <div className="flex gap-1 bg-surface-800/50 p-1 rounded-xl w-fit">
                {tabs.map(t => (
                    <button
                        key={t.id}
                        onClick={() => setTab(t.id)}
                        className={`flex items-center gap-1.5 px-4 py-2 rounded-lg text-sm font-medium transition-all ${tab === t.id ? 'bg-primary-600 text-white' : 'text-surface-400 hover:text-white hover:bg-surface-700'
                            }`}
                    >
                        <t.icon className="w-4 h-4" />
                        {t.label}
                    </button>
                ))}
            </div>

            {/* Overview Tab */}
            {tab === 'overview' && (
                <div className="space-y-6">
                    {/* Summary Cards */}
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                        <StatCard icon={Eye} label="Total Impressions" value={summary?.total_impressions || 0} color="from-blue-600 to-blue-400" />
                        <StatCard icon={Users} label="Total Reach" value={summary?.total_reach || 0} color="from-emerald-600 to-emerald-400" />
                        <StatCard icon={Heart} label="Total Reactions" value={summary?.total_reactions || 0} color="from-rose-600 to-rose-400" />
                        <StatCard icon={MousePointerClick} label="Total Engaged" value={summary?.total_engaged || 0} color="from-amber-600 to-amber-400" />
                    </div>

                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                        <StatCard icon={Share2} label="Total Shares" value={summary?.total_shares || 0} color="from-purple-600 to-purple-400" />
                        <StatCard icon={MessageCircle} label="Total Comments" value={summary?.total_comments || 0} color="from-cyan-600 to-cyan-400" />
                        <StatCard icon={TrendingUp} label="Avg Engagement Rate" value={`${summary?.avg_engagement_rate || 0}%`} color="from-teal-600 to-teal-400" />
                        <StatCard icon={ArrowUpRight} label="Avg Performance" value={summary?.avg_performance_score || 0} color="from-indigo-600 to-indigo-400" />
                    </div>

                    {/* Best Post */}
                    {summary?.best_post_message && (
                        <div className="glass-card p-5">
                            <div className="flex items-center gap-2 mb-3">
                                <Trophy className="w-5 h-5 text-yellow-400" />
                                <h3 className="text-sm font-semibold text-white">Best Performing Post</h3>
                                <span className="text-xs text-yellow-400 font-bold ml-auto">Score: {summary.best_post_score}</span>
                            </div>
                            <p className="text-sm text-surface-300">{summary.best_post_message}</p>
                        </div>
                    )}

                    {summary?.total_posts === 0 && (
                        <div className="glass-card p-8 text-center">
                            <BarChart3 className="w-12 h-12 text-surface-600 mx-auto mb-3" />
                            <p className="text-surface-400">Belum ada data analytics.</p>
                            <p className="text-surface-500 text-sm mt-1">Publish beberapa post dulu, insights akan otomatis terkumpul.</p>
                        </div>
                    )}
                </div>
            )}

            {/* Top Posts Tab */}
            {tab === 'posts' && (
                <div className="space-y-3">
                    {loadingInsights ? (
                        <div className="flex justify-center py-10">
                            <div className="w-6 h-6 border-2 border-primary-500 border-t-transparent rounded-full animate-spin" />
                        </div>
                    ) : insights?.length > 0 ? (
                        insights.map((insight, i) => (
                            <TopPostCard key={insight.id} insight={insight} rank={i} />
                        ))
                    ) : (
                        <div className="glass-card p-8 text-center">
                            <Trophy className="w-12 h-12 text-surface-600 mx-auto mb-3" />
                            <p className="text-surface-400">Belum ada insights.</p>
                            <p className="text-surface-500 text-sm mt-1">Publish post dan tunggu beberapa jam untuk insights terkumpul.</p>
                        </div>
                    )}
                </div>
            )}

            {/* AI Suggestions Tab */}
            {tab === 'ai' && (
                <div className="space-y-4">
                    <div className="glass-card p-4 flex items-center gap-3">
                        <input
                            type="text"
                            value={sugTopic}
                            onChange={e => setSugTopic(e.target.value)}
                            className="input-field text-sm flex-1"
                            placeholder="Topic (opsional) — misal: promo Ramadan, tips kesehatan..."
                        />
                        <button
                            onClick={() => refetchSuggestions()}
                            disabled={loadingSuggestions}
                            className="btn-primary flex items-center gap-2 text-sm px-4 py-2 flex-shrink-0"
                        >
                            <Sparkles className="w-4 h-4" />
                            {loadingSuggestions ? 'Generating...' : 'Generate Saran'}
                        </button>
                    </div>

                    {suggestions?.based_on_posts > 0 && (
                        <p className="text-xs text-surface-500">
                            Berdasarkan analisa <span className="text-primary-400 font-medium">{suggestions.based_on_posts} top posts</span> · Model: {suggestions.model}
                        </p>
                    )}

                    {loadingSuggestions ? (
                        <div className="flex items-center justify-center py-10 gap-3">
                            <div className="w-6 h-6 border-2 border-primary-500 border-t-transparent rounded-full animate-spin" />
                            <span className="text-surface-400 text-sm">AI sedang menganalisa post terbaik...</span>
                        </div>
                    ) : suggestions?.suggestions?.length > 0 ? (
                        suggestions.suggestions.map((s, i) => (
                            <SuggestionCard key={i} suggestion={s} index={i} />
                        ))
                    ) : (
                        <div className="glass-card p-8 text-center">
                            <Sparkles className="w-12 h-12 text-surface-600 mx-auto mb-3" />
                            <p className="text-surface-400">Klik "Generate Saran" untuk mendapat AI suggestions.</p>
                            <p className="text-surface-500 text-sm mt-1">AI akan analisa post terbaik kamu dan beri saran konten baru.</p>
                        </div>
                    )}
                </div>
            )}
        </div>
    )
}
