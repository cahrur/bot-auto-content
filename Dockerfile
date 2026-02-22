# ============================================================
# BotFB — Single Container (nginx + FastAPI + Celery)
# Everything in 1 container for Coolify single-app deployment
# ============================================================

# Stage 1: Build React frontend
FROM node:20-alpine AS frontend-build
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm install --legacy-peer-deps
COPY src/ src/
COPY public/ public/
COPY index.html vite.config.js tailwind.config.js postcss.config.js ./
ARG VITE_API_URL=/api
ENV VITE_API_URL=${VITE_API_URL}
RUN npm run build

# Stage 2: Build Python deps
FROM python:3.11-slim AS backend-deps
WORKDIR /app
RUN apt-get update && \
    apt-get install -y --no-install-recommends gcc libmariadb-dev && \
    rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt .
RUN pip install --no-cache-dir --no-compile -r requirements.txt

# Stage 3: Final runtime — nginx + Python + supervisord
FROM python:3.11-slim AS runtime
WORKDIR /app

# Install nginx + supervisor + runtime deps
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        nginx \
        supervisor \
        libmariadb3 \
        curl \
    && rm -rf /var/lib/apt/lists/*

# Copy Python packages from deps stage
COPY --from=backend-deps /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=backend-deps /usr/local/bin /usr/local/bin

# Copy backend code
COPY backend/ /app/

# Copy frontend build to nginx
COPY --from=frontend-build /app/dist /var/www/html

# Copy nginx config
COPY nginx.conf /etc/nginx/sites-available/default
RUN rm -f /etc/nginx/sites-enabled/default && \
    ln -s /etc/nginx/sites-available/default /etc/nginx/sites-enabled/default

# Supervisord config — runs nginx + uvicorn + celery worker + celery beat
RUN cat > /etc/supervisor/conf.d/botfb.conf << 'EOF'
[supervisord]
nodaemon=true
user=root
logfile=/var/log/supervisor/supervisord.log
pidfile=/var/run/supervisord.pid

[program:nginx]
command=nginx -g "daemon off;"
autostart=true
autorestart=true
stderr_logfile=/var/log/nginx/error.log
stdout_logfile=/var/log/nginx/access.log

[program:backend]
command=uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
directory=/app
autostart=true
autorestart=true
stderr_logfile=/var/log/backend.err.log
stdout_logfile=/var/log/backend.out.log

[program:celery-worker]
command=celery -A app.celery_app:celery_app worker -l warning -c 2 -Q default,publish --without-heartbeat
directory=/app
autostart=true
autorestart=true
stderr_logfile=/var/log/celery-worker.err.log
stdout_logfile=/var/log/celery-worker.out.log

[program:celery-beat]
command=celery -A app.celery_app:celery_app beat -l warning --pidfile=/tmp/celerybeat.pid
directory=/app
autostart=true
autorestart=true
stderr_logfile=/var/log/celery-beat.err.log
stdout_logfile=/var/log/celery-beat.out.log
EOF

# Create log directories
RUN mkdir -p /var/log/supervisor /var/log/nginx

EXPOSE 80

CMD ["supervisord", "-c", "/etc/supervisor/supervisord.conf"]
