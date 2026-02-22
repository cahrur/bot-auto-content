/**
 * API Client — Axios instance with JWT interceptors.
 *
 * Auto-attaches Bearer token, handles 401 with token refresh, and redirects on auth failure.
 */

import axios from 'axios'

const API_BASE = '/api/v1'

const api = axios.create({
    baseURL: API_BASE,
    headers: { 'Content-Type': 'application/json' },
    timeout: 30000,
})

// ---- Request Interceptor: attach JWT + ensure trailing slash ----
api.interceptors.request.use((config) => {
    // Ensure URL ends with trailing slash to prevent FastAPI 307 redirect
    if (config.url && !config.url.endsWith('/') && !config.url.includes('?')) {
        config.url = config.url + '/'
    }

    const token = localStorage.getItem('access_token')
    if (token) {
        config.headers.Authorization = `Bearer ${token}`
    }
    return config
})

// ---- Response Interceptor: refresh on 401 ----
let isRefreshing = false
let failedQueue = []

const processQueue = (error, token = null) => {
    failedQueue.forEach(({ resolve, reject }) => {
        if (error) reject(error)
        else resolve(token)
    })
    failedQueue = []
}

api.interceptors.response.use(
    (response) => response,
    async (error) => {
        const originalRequest = error.config

        if (error.response?.status === 401 && !originalRequest._retry) {
            if (isRefreshing) {
                return new Promise((resolve, reject) => {
                    failedQueue.push({ resolve, reject })
                }).then((token) => {
                    originalRequest.headers.Authorization = `Bearer ${token}`
                    return api(originalRequest)
                })
            }

            originalRequest._retry = true
            isRefreshing = true

            try {
                const refreshToken = localStorage.getItem('refresh_token')
                if (!refreshToken) throw new Error('No refresh token')

                const { data } = await axios.post(`${API_BASE}/auth/refresh`, {
                    refresh_token: refreshToken,
                })

                localStorage.setItem('access_token', data.access_token)
                localStorage.setItem('refresh_token', data.refresh_token)

                api.defaults.headers.Authorization = `Bearer ${data.access_token}`
                processQueue(null, data.access_token)

                originalRequest.headers.Authorization = `Bearer ${data.access_token}`
                return api(originalRequest)
            } catch (refreshError) {
                processQueue(refreshError)
                localStorage.removeItem('access_token')
                localStorage.removeItem('refresh_token')
                window.location.href = '/login'
                return Promise.reject(refreshError)
            } finally {
                isRefreshing = false
            }
        }

        return Promise.reject(error)
    }
)

export default api
