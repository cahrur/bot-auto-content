import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
    plugins: [react()],
    server: {
        port: 5173,
        host: true,
        proxy: {
            '/api': {
                target: 'http://localhost:8000',
                changeOrigin: true,
                configure: (proxy) => {
                    // Follow 307 redirects internally instead of forwarding to browser
                    // This prevents cross-origin Authorization header stripping
                    proxy.on('proxyRes', (proxyRes, req, res) => {
                        if (proxyRes.statusCode === 307 || proxyRes.statusCode === 308) {
                            const location = proxyRes.headers.location
                            if (location) {
                                // Rewrite redirect location to go through proxy
                                const rewritten = location.replace('http://localhost:8000', '')
                                proxyRes.headers.location = rewritten
                            }
                        }
                    })
                },
            },
        },
    },
    build: {
        outDir: 'dist',
        sourcemap: false,
        minify: 'terser',
        rollupOptions: {
            output: {
                manualChunks: {
                    vendor: ['react', 'react-dom', 'react-router-dom'],
                    query: ['@tanstack/react-query', 'axios'],
                },
            },
        },
    },
})
