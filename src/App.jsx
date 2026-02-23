import { Routes, Route, Navigate } from 'react-router-dom'
import Layout from './components/Layout'
import ProtectedRoute from './components/ProtectedRoute'
import LoginPage from './pages/LoginPage'
import DashboardPage from './pages/DashboardPage'
import WorkspacesPage from './pages/WorkspacesPage'
import FacebookPagesPage from './pages/FacebookPagesPage'
import ContentRulesPage from './pages/ContentRulesPage'
import DraftsPage from './pages/DraftsPage'
import SchedulesPage from './pages/SchedulesPage'
import PublishLogsPage from './pages/PublishLogsPage'
import AuditLogsPage from './pages/AuditLogsPage'
import SettingsPage from './pages/SettingsPage'
import AnalyticsPage from './pages/AnalyticsPage'
import TestPostingPage from './pages/TestPostingPage'

export default function App() {
    return (
        <Routes>
            {/* Public routes */}
            <Route path="/login" element={<LoginPage />} />

            {/* Protected routes */}
            <Route
                element={
                    <ProtectedRoute>
                        <Layout />
                    </ProtectedRoute>
                }
            >
                <Route path="/dashboard" element={<DashboardPage />} />
                <Route path="/workspaces" element={<WorkspacesPage />} />
                <Route path="/pages" element={<FacebookPagesPage />} />
                <Route path="/rules" element={<ContentRulesPage />} />
                <Route path="/drafts" element={<DraftsPage />} />
                <Route path="/schedules" element={<SchedulesPage />} />
                <Route path="/logs" element={<PublishLogsPage />} />
                <Route path="/audit" element={<AuditLogsPage />} />
                <Route path="/settings" element={<SettingsPage />} />
                <Route path="/analytics" element={<AnalyticsPage />} />
                <Route path="/test-posting" element={<TestPostingPage />} />
            </Route>

            {/* Default redirect */}
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
    )
}
