# 🤖 BotFB — AI Auto Content & Auto Post for Facebook Pages

Bot otomatis untuk generate konten AI dan posting terjadwal ke Facebook Pages. Dilengkapi dashboard admin, approval workflow, dan monitoring real-time.

---

## ✨ Fitur Utama

### 🧠 AI Content Generator
- Generate konten otomatis menggunakan OpenAI-compatible API (GPT-4o, DeepSeek, dll)
- Konfigurasi **Brand DNA**: voice, tone, persona, pain points, banned words
- Multi-variant generation (1-5 variasi per request)
- Content guardrails: regex blacklist (SARA, spam, scam)
- Hashtag auto-generation

### 📱 Facebook Page Management
- OAuth 2.0 connect — hubungkan Facebook Page dalam 1 klik
- Token enkripsi AES-256-GCM
- Long-lived token exchange otomatis
- Multi-page support per workspace

### 📝 Draft & Approval Workflow
- Status tracking: `draft` → `pending_approval` → `approved` → `scheduled` → `published`
- Approve/reject dengan satu klik
- Edit draft sebelum approval
- Dedup hash untuk cegah konten duplikat

### ⏰ Auto Scheduling & Publishing
- Jadwal posting dengan timezone (Asia/Jakarta default)
- Celery Beat cek setiap 60 detik
- Auto-publish ke Graph API saat waktunya tiba
- Support: text post, link post, photo post

### 🔄 Retry & Error Handling
- Exponential backoff (max 3 retry)
- Idempotency key per publish job
- Dead-letter queue untuk gagal permanen
- Separate handling: auth error vs transient error

### 📊 Analytics & AI Suggestions
- **Post Insights**: impressions, reach, engaged users, clicks, shares, comments
- **Reactions breakdown**: like, love, haha, wow, sad, angry
- **Performance Score**: weighted composite score (0-100)
- **Top Posts**: ranking berdasarkan performance score
- **AI Suggestions**: AI analisa top posts → generate saran konten baru
- Celery auto-fetch insights setiap 6 jam

### 📊 Monitoring & Audit
- Dashboard: stats (draft/scheduled/published/failed)
- Publish Logs: detail API response + HTTP status + latency
- Audit Log: immutable log semua aksi sensitif

### 🔐 Security
- Argon2id password hashing
- JWT access + refresh token (rotation)
- AES-256-GCM encryption untuk Facebook token
- Role-Based Access Control (OWNER, ADMIN, EDITOR, VIEWER)
- Rate limiting (slowapi)
- CORS strict config
- Structured logging (structlog)

### ⚙️ Dashboard Settings
- Konfigurasi Facebook App (App ID, Secret) dari dashboard
- Konfigurasi AI (API Key, Model, Temperature) dari dashboard
- Konfigurasi Posting Rules (max posts/day, min interval) dari dashboard
- Secret fields otomatis di-mask

---

## 🏗️ Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend** | Python 3.12, FastAPI, SQLAlchemy 2.0 (async), Pydantic v2 |
| **Database** | MySQL 8.x (utf8mb4) |
| **Cache/Broker** | Redis 7 |
| **Worker** | Celery 5.x (Redis broker) |
| **Frontend** | React 18, Vite 6, Tailwind CSS 3 |
| **State** | TanStack Query (React Query), Zustand |
| **Auth** | JWT (python-jose), Argon2 (argon2-cffi) |
| **Encryption** | cryptography (AES-GCM) |
| **Logging** | structlog (JSON in prod) |
| **Docker** | Multi-stage builds, docker-compose |

---

## 🚀 Quick Start (Local tanpa Docker)

### Prerequisites
- Python 3.12
- Node.js 18+
- MySQL 8 (via Laragon/XAMPP/standalone)
- Redis (via Memurai/WSL/standalone)

### 1. Clone & Install

```bash
# Clone
git clone <repo-url> botfb
cd botfb

# Frontend
npm install

# Backend
cd backend
py -3.12 -m venv venv
.\venv\Scripts\activate        # Windows
# source venv/bin/activate     # Linux/Mac
pip install -r requirements.txt
```

### 2. Setup Database

```bash
# Jalankan MySQL, lalu:
python setup_db.py
```

Atau manual via MySQL CLI:
```sql
CREATE DATABASE botfb CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'botfb'@'localhost' IDENTIFIED BY 'botfbpass123';
GRANT ALL PRIVILEGES ON botfb.* TO 'botfb'@'localhost';
FLUSH PRIVILEGES;
```

### 3. Konfigurasi `.env`

```bash
cp ../.env.example .env
```

Edit `.env`:
```env
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root          # sesuaikan
MYSQL_PASSWORD=           # sesuaikan
MYSQL_DATABASE=botfb
REDIS_URL=redis://localhost:6379/0
JWT_SECRET_KEY=ganti-dengan-random-string-64-char
```

### 4. Migrasi Database

```bash
alembic upgrade head
```

### 5. Jalankan

**Terminal 1 — Backend:**
```bash
cd backend
.\venv\Scripts\activate
uvicorn app.main:app --reload --port 8000
```

**Terminal 2 — Frontend:**
```bash
cd botfb   # root project
npm run dev
```

**Terminal 3 — Celery Worker (opsional, untuk auto-publish):**
```bash
cd backend
.\venv\Scripts\activate
celery -A app.celery_app:celery_app worker --loglevel=info --pool=solo
```

**Terminal 4 — Celery Beat (opsional, untuk scheduler):**
```bash
cd backend
.\venv\Scripts\activate
celery -A app.celery_app:celery_app beat --loglevel=info
```

### 6. Akses

| URL | Keterangan |
|-----|-----------|
| http://localhost:5173 | Frontend Dashboard |
| http://localhost:8000/docs | Swagger API Docs |
| http://localhost:8000/health | Health Check |

---

## 🚀 Quick Start (Docker)

```bash
# Development
docker-compose up -d

# Production
docker-compose -f docker-compose.prod.yml up -d
```

---

## 📘 Guide: Setup Facebook Page

### Step 1: Buat Facebook App

1. Buka **https://developers.facebook.com/**
2. Klik **My Apps** → **Create App**
3. Pilih **Use Case**: "Other" → **App Type**: "Business"
4. Isi nama (misal: `BotFB`), email, dan Business Account
5. Klik **Create App**

### Step 2: Dapatkan Credentials

1. Di dashboard app, buka **Settings → Basic**
2. Copy **App ID** dan **App Secret**
3. Di bagian **App Domains**, tambahkan `localhost`
4. Di **Website → Site URL**, isi `http://localhost:5173`

### Step 3: Setup Product & Permissions

1. Di sidebar kiri, klik **Add Product** → tambahkan **Facebook Login for Business**
2. Di **Facebook Login → Settings**:
   - Valid OAuth Redirect URIs: `http://localhost:8000/api/v1/facebook/callback`
   - Pastikan toggle **Embedded Browser OAuth Login** = ON
3. Di **App Review → Permissions and Features**, aktifkan:
   - `pages_manage_posts` — untuk posting
   - `pages_read_engagement` — untuk baca data
   - `pages_show_list` — untuk list page
   - `pages_read_user_content` — untuk baca konten

> **Note:** Selama App dalam **Development Mode**, permission otomatis aktif untuk admin/developer/tester.

### Step 4: Tambahkan Test User (opsional)

1. Buka **App Roles → Roles**
2. Klik **Add People** → masukkan Facebook user yang akan konek
3. User harus **accept invitation** di Facebook

### Step 5: Masukkan ke BotFB

1. Login ke BotFB Dashboard (http://localhost:5173)
2. Buka **Settings** di sidebar
3. Isi **Facebook App ID** dan **Facebook App Secret**
4. Klik **Save**

### Step 6: Connect Facebook Page

1. Buka **Facebook Pages** di sidebar
2. Klik **Connect Page**
3. Login Facebook → pilih Page yang ingin dihubungkan
4. Klik **Allow/Continue**
5. Page akan muncul di daftar ✅

### ⚠️ Catatan Penting

| Kondisi | Penjelasan |
|---------|-----------|
| **Development Mode** | Hanya admin/developer/tester app bisa OAuth. Posted content hanya visible oleh mereka. |
| **Live Mode** | Perlu submit App Review ke Meta. Semua user bisa OAuth. |
| **Token Expiry** | Long-lived token valid ~60 hari. BotFB otomatis exchange ke long-lived saat connect. |
| **Page Admin** | User yang connect harus jadi **admin** Facebook Page tersebut. |

---

## 📘 Guide: Setup AI Content Generator

### OpenAI

1. Buka **Settings** → section **AI / LLM**
2. Isi:
   - **API Base URL**: `https://api.openai.com/v1`
   - **API Key**: `sk-xxxx` (dari https://platform.openai.com/api-keys)
   - **Model**: `gpt-4o-mini` (murah) atau `gpt-4o` (lebih bagus)
3. Klik **Save**

### Alternatif: DeepSeek / Groq / Local LLM

BotFB compatible dengan semua API yang OpenAI-compatible:

| Provider | Base URL | Model |
|----------|----------|-------|
| OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` |
| DeepSeek | `https://api.deepseek.com/v1` | `deepseek-chat` |
| Groq | `https://api.groq.com/openai/v1` | `llama-3.1-70b-versatile` |
| Ollama (local) | `http://localhost:11434/v1` | `llama3.1` |
| LM Studio | `http://localhost:1234/v1` | (model yang di-load) |

---

## 📘 Guide: Workflow Lengkap

```
1. Setup
   └── Settings → isi FB App & AI config

2. Connect Page
   └── Facebook Pages → Connect Page → OAuth

3. Brand DNA
   └── Content Rules → buat rule untuk workspace
       (voice, tone, persona, banned words)

4. Generate Content
   └── Draft Posts → Generate with AI
       (pilih topic, jumlah variant)

5. Approve
   └── Review draft → 👍 Approve / 👎 Reject

6. Schedule
   └── Schedules → pilih draft approved → set waktu

7. Auto Publish
   └── Celery Worker otomatis posting saat waktunya

8. Monitor
   └── Dashboard + Publish Logs + Audit Log
```

---

## 📁 Struktur Project

```
botfb/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry point
│   │   ├── config.py            # Pydantic settings
│   │   ├── database.py          # Async SQLAlchemy
│   │   ├── security.py          # JWT, Argon2, AES-GCM
│   │   ├── dependencies.py      # Auth + RBAC
│   │   ├── models/              # 12 SQLAlchemy models
│   │   ├── schemas/             # Pydantic schemas
│   │   ├── routers/             # 9 API routers
│   │   ├── services/            # AI + Facebook + Insights services
│   │   ├── tasks/               # Celery tasks (publish, scheduler, insights)
│   │   └── celery_app.py        # Celery configuration
│   ├── alembic/                 # Database migrations
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env
├── src/
│   ├── main.jsx                 # React entry
│   ├── App.jsx                  # Router
│   ├── lib/
│   │   ├── api.js               # Axios + JWT interceptor
│   │   └── auth.jsx             # Auth context
│   ├── components/
│   │   ├── Layout.jsx           # Sidebar layout
│   │   └── ProtectedRoute.jsx   # Auth guard
│   └── pages/                   # 11 pages
├── docker-compose.yml           # Dev environment
├── docker-compose.prod.yml      # Production
├── Dockerfile                   # Frontend (nginx)
├── package.json
├── vite.config.js
└── tailwind.config.js
```

---

## 🔑 Setup Admin

Buat user pertama lalu upgrade ke OWNER via terminal:

```bash
cd backend
.\venv\Scripts\python.exe -c "
import pymysql
c = pymysql.connect(host='localhost', user='botfb', password='YOUR_MYSQL_PASSWORD', database='botfb')
c.cursor().execute(\"UPDATE users SET role='OWNER' WHERE id=1\")
c.commit()
print('Done')
c.close()
"
```

> **Note:** Gunakan user MySQL `botfb` (bukan root). Password sesuai `.env` → `MYSQL_PASSWORD`.

---

## 📄 API Endpoints

| Method | Endpoint | Deskripsi |
|--------|----------|-----------|
| POST | `/api/v1/auth/login` | Login → JWT tokens |
| POST | `/api/v1/auth/refresh` | Refresh access token |
| GET | `/api/v1/auth/me` | Profile user |
| GET/POST/PATCH/DELETE | `/api/v1/workspaces/` | CRUD Workspaces |
| GET | `/api/v1/facebook/oauth/start` | Start FB OAuth |
| GET | `/api/v1/facebook/callback` | FB OAuth callback |
| GET/DELETE | `/api/v1/facebook/pages/` | Manage FB Pages |
| GET/POST/PATCH/DELETE | `/api/v1/content-rules/` | CRUD Content Rules |
| GET/POST/PATCH/DELETE | `/api/v1/drafts/` | CRUD Draft Posts |
| POST | `/api/v1/drafts/generate` | AI Generate Content |
| POST | `/api/v1/drafts/{id}/approve` | Approve/Reject |
| GET/POST/DELETE | `/api/v1/schedules/` | Manage Schedules |
| GET | `/api/v1/logs/publish-jobs` | List Publish Jobs |
| GET | `/api/v1/logs/publish-logs` | List API Logs |
| GET | `/api/v1/logs/audit` | Audit Trail |
| GET/PUT | `/api/v1/settings/` | App Config (OWNER) |
| GET | `/api/v1/analytics/insights` | Post insights (sorted) |
| GET | `/api/v1/analytics/summary` | Aggregated analytics |
| GET | `/api/v1/analytics/ai-suggestions` | AI saran dari top posts |
| GET | `/health` | Health Check |

---

## 🚀 Deploy ke Coolify (Production)

### Arsitektur (Single Domain)

Semua jalan di **1 domain** — nginx serve frontend + proxy `/api` ke backend:

```
       ┌─────────────────────────────────────┐
       │          botfb.domain.com           │
       └──────────────┬──────────────────────┘
                      │
                ┌─────▼──────┐
                │   nginx    │ ← Frontend + Reverse Proxy
                │   :80      │
                └──┬─────┬───┘
                   │     │
          /app/*   │     │  /api/*
        (static)   │     │
                   │  ┌──▼──────┐
                   │  │ Backend │
                   │  │(FastAPI)│
                   │  │ :8000   │
                   │  └──┬──┬───┘
                   │     │  │
              ┌────┘     │  └──────┐
              │          │         │
       ┌──────▼──┐ ┌─────▼───┐ ┌───▼──────┐
       │ Worker  │ │  MySQL  │ │  Redis   │
       │(Celery) │ │  :3306  │ │  :6379   │
       └─────────┘ └─────────┘ └──────────┘
```

> **1 domain, 1 resource di Coolify.** nginx handle routing:
> - `botfb.domain.com/` → React app (static)
> - `botfb.domain.com/api/*` → FastAPI backend

### Metode 1: Docker Compose (Recommended)

Deploy semua service sekaligus lewat satu resource di Coolify.

#### Step 1: Push ke Git Repository

```bash
git init
git add .
git commit -m "initial commit"
git remote add origin https://github.com/username/botfb.git
git push -u origin main
```

#### Step 2: Buat Resource di Coolify

1. Login ke **Coolify Dashboard**
2. Pilih **Project** → **+ New** → **+ Resource**
3. Pilih **Docker Compose**
4. Connect ke Git repo (GitHub/GitLab/custom)
5. Pilih branch: `main`
6. Set **Docker Compose Location**: `docker-compose.prod.yml`

#### Step 3: Setup Environment Variables

Di Coolify resource, buka **Environment Variables** dan tambahkan:

```env
# ---- Database (Coolify managed / external MySQL) ----
MYSQL_HOST=your-mysql-hostname          # Hostname internal Coolify
MYSQL_PORT=3306
MYSQL_USER=botfb
MYSQL_PASSWORD=password_dari_coolify
MYSQL_DATABASE=botfb

# ---- Redis (Coolify managed / external Redis) ----
REDIS_URL=redis://your-redis-hostname:6379/0

# ---- JWT ----
# Generate: openssl rand -hex 64
JWT_SECRET_KEY=generate_random_64_char_string
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# ---- Encryption Key ----
# Generate: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
ENCRYPTION_KEY=generate_fernet_key_here

# ---- App ----
APP_NAME=BotFB
APP_ENV=production
APP_DEBUG=false
CORS_ORIGINS=https://botfb.domain.com
BACKEND_URL=https://botfb.domain.com

# ---- Facebook (isi nanti dari dashboard Settings) ----
FB_APP_ID=
FB_APP_SECRET=
FB_REDIRECT_URI=https://botfb.domain.com/api/v1/facebook/callback
FB_GRAPH_API_VERSION=v21.0

# ---- AI (isi nanti dari dashboard Settings) ----
AI_BASE_URL=https://api.openai.com/v1
AI_API_KEY=
AI_MODEL=gpt-4o-mini

# ---- Rate Limiting ----
RATE_LIMIT_PER_MINUTE=60
MAX_POSTS_PER_PAGE_PER_DAY=3
MIN_POST_INTERVAL_MINUTES=240
```

> **MySQL & Redis dibuat sendiri** di Coolify → Resources → Database.
> Copy hostname internal dari Coolify ke `MYSQL_HOST` dan `REDIS_URL`.

#### Step 4: Setup Domain di Coolify

Buka **Settings** pada resource, set **1 domain saja** untuk service `frontend`:

| Service | Domain | Port |
|---------|--------|------|
| **frontend** | `botfb.domain.com` | 80 |

> Backend, Worker, MySQL, Redis **tidak perlu domain** — semua internal.
> nginx di frontend otomatis proxy `/api/*` ke backend via Docker network.

Coolify akan otomatis setup:
- ✅ Reverse proxy (Traefik/Caddy)
- ✅ SSL certificate (Let's Encrypt)
- ✅ Auto-renew HTTPS

#### Step 5: Deploy

Klik **Deploy** di Coolify. Proses:
1. Pull repo dari Git
2. Build Docker images (multi-stage)
3. Start containers: `db` → `redis` → `backend` → `worker` → `beat` → `frontend`
4. Run healthcheck

#### Step 6: Migrasi Database (Pertama kali)

Setelah deploy berhasil, buka **Terminal** di Coolify untuk container `backend`:

```bash
alembic upgrade head
```

#### Step 7: Setup Admin

1. Buka `https://botfb.domain.com/login`
2. Buat akun pertama via terminal Coolify di container `backend`:

```bash
python -c "
import pymysql
from app.security import hash_password
c = pymysql.connect(host='db', user='botfb', password='YOUR_MYSQL_PASSWORD', database='botfb')
cur = c.cursor()
cur.execute(\"INSERT INTO users (email, hashed_password, full_name, role, is_active) VALUES (%s, %s, %s, 'OWNER', 1)\", ('admin@example.com', hash_password('password_kuat'), 'Admin'))
c.commit()
print('Admin user created')
c.close()
"
```

3. Login dengan email & password yang sudah dibuat
4. Buka **Settings** → isi FB App & AI config

---

### Metode 2: Service Terpisah

Kalau mau kontrol per-service (misal MySQL sudah ada di Coolify):

#### Frontend + Backend (single domain)

1. Coolify → **+ Resource** → **Dockerfile**
2. Git repo: project root
3. **Dockerfile**: `./Dockerfile` (nginx serve React + proxy `/api` ke backend)
4. Domain: `botfb.domain.com`
5. Port: `80`

#### Backend (no domain, internal)

1. Coolify → **+ Resource** → **Dockerfile**
2. Git repo: sama
3. **Dockerfile**: `./backend/Dockerfile`
4. **Tidak perlu domain** — hanya bisa diakses via nginx proxy
5. Health check: `/health`
6. Environment variables: (sama seperti di atas)

#### Celery Worker

1. Coolify → **+ Resource** → **Dockerfile**
2. Git repo: sama
3. **Dockerfile**: `./backend/Dockerfile`
4. **Custom Start Command**:
   ```
   celery -A app.celery_app:celery_app worker --loglevel=info --concurrency=2
   ```
5. Tidak perlu domain (internal service)

#### Celery Beat

1. Coolify → **+ Resource** → **Dockerfile**
2. Git repo: sama
3. **Dockerfile**: `./backend/Dockerfile`
4. **Custom Start Command**:
   ```
   celery -A app.celery_app:celery_app beat --loglevel=info
   ```
5. Tidak perlu domain

#### MySQL & Redis

Pakai **Coolify Database** resources:
1. **+ Resource** → **Database** → **MySQL** → set password
2. **+ Resource** → **Database** → **Redis**
3. Copy internal hostname dari Coolify ke env backend

---

### Checklist Production

| Item | Status |
|------|--------|
| Set `APP_ENV=production` | ⬜ |
| Set `APP_DEBUG=false` | ⬜ |
| Generate strong `JWT_SECRET_KEY` (`openssl rand -hex 64`) | ⬜ |
| Generate `ENCRYPTION_KEY` (Fernet key) | ⬜ |
| Set strong `MYSQL_PASSWORD` | ⬜ |
| Set `CORS_ORIGINS` ke domain production | ⬜ |
| Update `FB_REDIRECT_URI` ke domain production | ⬜ |
| Run `alembic upgrade head` | ⬜ |
| Create admin user via terminal | ⬜ |
| Isi FB App & AI config di Settings | ⬜ |
| Test health check: `curl https://botfb.domain.com/api/v1/health` | ⬜ |
| Verify Celery worker connected (check logs) | ⬜ |

---

### Troubleshooting Coolify

| Problem | Solution |
|---------|----------|
| Build gagal | Cek build logs, pastikan Dockerfile path benar |
| Backend 502 | Cek apakah MySQL/Redis sudah running, cek env vars |
| Celery not connecting | Pastikan `REDIS_URL` pakai hostname internal Coolify |
| OAuth redirect error | Pastikan `FB_REDIRECT_URI` pakai domain production + HTTPS |
| CORS error | Pastikan `CORS_ORIGINS` include frontend domain |
| Migration error | Buka terminal container backend, jalankan `alembic upgrade head` |
| SSL not working | Tunggu 1-2 menit, Coolify auto-provision Let's Encrypt |

---

## �📜 License

MIT License — free for personal and commercial use.
