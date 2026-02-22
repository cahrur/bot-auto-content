# plan.md — Bot AI Auto Konten + Auto Post/Schedule Facebook Page (OpenAI-compatible)

> Target: sistem siap produksi untuk **membuat konten otomatis dengan AI**, menjalankan **approval (opsional)**, lalu **auto post / schedule** ke **Facebook Page** via **Meta Graph API**.  
> Catatan: fokus “aman & resmi” (Page/Business), bukan automasi akun personal.

---

## 0) Definisi Produk (0–5%)

### 0.1 Tujuan
- Generate konten (caption + CTA + hashtag + opsional link + opsional image prompt)
- Scheduling (jadwal posting)
- Publish ke Facebook Page
- Observability: log, audit trail, metrik, alert
- Safe-guard: anti spam, dedup, human approval, content policy

### 0.2 Scope MVP vs V1
**MVP (wajib):**
- 1 brand, 1+ Page
- Text post + link post (opsional)
- Draft → schedule → publish (internal scheduler + worker)
- Token management (store, expiry handling)
- Retry & idempotency
- Dashboard sederhana: list draft/schedule/log

**V1 (nice to have):**
- Multi brand / multi tenant
- Image publish (upload photo)
- Insight fetch & performance loop (AI belajar dari performa)
- Webhook untuk komentar (auto reply / moderation)
- A/B testing variasi caption

### 0.3 Non-goals
- “Bot main Facebook” untuk akun personal (scroll/like massal) — berisiko ToS dan bukan jalur resmi.

---

## 1) Arsitektur Tingkat Tinggi (5–15%)

### 1.1 Komponen
1. **Admin Web (React + Vite)**  
   - Brand settings (tone, produk, persona, larangan kata, CTA)
   - Kalender posting + preview
   - Approval queue (opsional)
   - Status publish + error log

2. **API Backend (FastAPI / Python)**  
   - Auth + RBAC
   - CRUD brand/page/draft/schedule
   - Endpoint untuk worker publish
   - Audit log

3. **AI Content Service (OpenAI-compatible)**  
   - Prompt templates + schema output JSON
   - Guardrails (regex blacklist, claim checker basic, tone constraint)
   - Optional: multi-model fallback

4. **Scheduler & Worker (Celery + Redis)**  
   - Celery Beat membaca jadwal dari DB → enqueue task
   - Celery Worker konsumsi queue → publish ke Graph API
   - Retry dengan backoff (built-in Celery)
   - Idempotency key per job

5. **Meta Graph API Integration**  
   - OAuth login admin
   - Ambil Page access token
   - Publish post ke Page (`/{page-id}/feed`, `/{page-id}/photos`)

### 1.2 Diagram alur (ringkas)
Admin set brand → AI generate draft → (approve?) → schedule → scheduler enqueue → worker publish → log result → dashboard.

### 1.3 Prinsip produksi
- **Queue-first** (publish tidak langsung dari request user)
- **Idempotent** (safe retry)
- **Least privilege** (permission minimal)
- **Auditability** (siapa buat draft, siapa approve, kapan publish)
- **Observability** (trace, log, metrics)

---

## 2) Teknologi yang Digunakan (15–20%)

### 2.1 Backend
- **Python 3.11+** dengan **FastAPI**
- DB: **MySQL 8.x** (via SQLAlchemy + Alembic migrations)
- Queue: **Celery** + **Redis** sebagai broker
- Cache: **Redis** (opsional)
- Storage: S3-compatible (MinIO/S3) untuk asset gambar/log

### 2.2 Frontend
- **React 18** (Vite) + **React Router v6**
- Styling: **Tailwind CSS** + **shadcn/ui**
- State management: **Zustand** atau **React Query (TanStack Query)**
- Auth: JWT session + refresh token (disimpan httpOnly cookie)

### 2.3 Infra & Deployment (Docker-first)
- **Dev**: Docker Compose (FastAPI + MySQL + Redis + Celery worker + frontend dev server)
- **Production**: Docker Compose / Docker Swarm di VPS (single-server dulu, scale kemudian)
- **Build optimization**: Multi-stage build + BuildKit cache mount (lihat Section 10)
- Observability: OpenTelemetry + Grafana/Prometheus + Loki + Alertmanager (atau Datadog)

### 2.4 OpenAI-compatible
- Provider apa pun yang “OpenAI API compatible” (base URL bisa diganti)
- Tambahkan layer “Model Router” untuk fallback & cost control

---

## 3) Meta App & Permission (20–30%)

### 3.1 Setup
1. Buat aplikasi di **Meta for Developers**
2. Aktifkan **Facebook Login**
3. Konfigurasi OAuth redirect URL (dev & prod)
4. Tambahkan produk/permission yang relevan untuk manage Page posting

### 3.2 Token flow (konsep)
- User (admin Page) login → dapat **User Access Token**
- Gunakan token itu untuk dapat **Page Access Token**
- Simpan Page token **terenkripsi** di server
- Pantau expiry & re-auth bila perlu

### 3.3 Checklist compliance
- Privacy Policy URL & Data Deletion URL disiapkan
- App Review (kalau butuh permission di luar mode dev)
- Batasi akses: hanya role tertentu yang bisa connect Page

---

## 4) Data Model (DB) (30–40%)

### 4.1 Tabel inti (minimal)
1. `users`
2. `workspaces` (atau `brands`)
3. `facebook_pages`
4. `oauth_tokens` (encrypted)
5. `content_rules` (brand DNA)
6. `draft_posts`
7. `post_schedules`
8. `publish_jobs` (queue mirror)
9. `publish_logs`
10. `audit_logs`

### 4.2 Draft & Schedule field yang penting
**draft_posts**
- id, workspace_id, page_id
- status: `draft|pending_approval|approved|rejected|scheduled|published|failed`
- message, link, hashtags_json, assets_json
- ai_metadata_json: prompt_version, model, temperature, cost_estimate
- dedup_hash (sha256 dari normalized content)
- created_by, created_at

**post_schedules**
- id, draft_id
- publish_at (tz-aware)
- timezone
- policy: max_per_day, spacing_min_minutes
- status: `scheduled|queued|published|cancelled|failed`

**publish_jobs**
- idempotency_key
- attempt_count, next_retry_at
- last_error
- status

**publish_logs**
- fb_post_id
- request_payload_json (redacted)
- response_json (redacted)
- http_status
- latency_ms
- created_at

### 4.3 Normalisasi & indeks (MySQL)
- Engine: **InnoDB** (default)
- Indeks: `(page_id, publish_at)`, `(dedup_hash)`, `(status)`
- Unique: `(idempotency_key)` untuk mencegah double publish
- Charset: `utf8mb4` + collation `utf8mb4_unicode_ci`

---

## 5) AI Content Pipeline (40–55%)

### 5.1 Input yang wajib
- Brand voice: gaya bahasa, kata yang dilarang, tone (santai/profesional)
- Produk/jasa + value prop
- Target persona + pain point
- Goal posting: awareness/lead/sales/engagement
- Kalender: frekuensi & jam preferensi
- Constraint: max panjang, format CTA, no clickbait

### 5.2 Output schema (wajib JSON)
Contoh:
```json
{
  "language": "id",
  "message": "…",
  "cta": "…",
  "hashtags": ["…","…"],
  "link": null,
  "notes": "…(untuk admin, tidak dipublish)…",
  "policy_flags": ["NO_MEDICAL_CLAIMS","NO_GUARANTEE"],
  "variants": [
    {"message":"…v1…"},
    {"message":"…v2…"}
  ]
}
```

### 5.3 Guardrails
- Regex blacklist (SARA, porn, scam, “pasti untung”, dsb)
- Maximum posting frequency per Page
- Dedup check: jika konten mirip, minta AI buat alternatif
- Optional: “brand-safe classifier” (AI) sebelum approve

### 5.4 Human-in-the-loop (opsional tapi disaranin)
- Mode `AUTO`: langsung schedule
- Mode `APPROVAL`: butuh approve admin sebelum schedule

---

## 6) Scheduling & Publishing Engine (55–70%)

### 6.1 Strategi scheduling
**Disarankan (paling stabil): internal scheduler**
- Scheduler jalan tiap 1 menit (atau cron)
- Ambil schedule yang `publish_at <= now` dan status `scheduled`
- Mark `queued` + enqueue job (atomic)
- Worker publish real-time saat job dijalankan

### 6.2 Idempotency
- Buat `idempotency_key = sha256(page_id + draft_id + publish_at)`
- Worker cek `publish_jobs` status, jangan publish dua kali

### 6.3 Retry policy
- Retry untuk error transient (5xx, timeout)
- Backoff: 1m, 5m, 15m, 60m (maks 5x)
- Untuk error permission/token invalid: mark `failed_requires_reauth`

### 6.4 Tipe post yang didukung
- Text post: `POST /{page-id}/feed` dengan `message`
- Link post: `message` + `link`/`attachment` sesuai API
- Photo post: `POST /{page-id}/photos` (URL atau multipart), lalu publish

---

## 7) Keamanan (70–80%)

### 7.1 Token security
- Simpan token terenkripsi (AES-GCM / libsodium sealed box)
- Kunci enkripsi di KMS/secret manager
- Redact token di log (jangan pernah masuk log)

### 7.2 Access control
- RBAC: owner/admin/editor/viewer
- Hanya owner/admin yang boleh connect Page & publish
- Audit log untuk semua aksi sensitif

### 7.3 Webhook hardening (kalau dipakai)
- Verify signature
- Rate limit + replay protection

### 7.4 Rate limiting & anti-spam
- Limit per page: contoh 3 post/hari
- Min interval antar post: contoh 4 jam
- Cooldown saat error beruntun

---

## 8) Observability & Operasional (80–90%)

### 8.1 Logging
- Structured log (JSON)
- Correlation ID (request_id) dari UI → worker → Graph API
- Redaction: token, PII, payload sensitif

### 8.2 Metrics
- posts_published_total
- publish_fail_total by reason
- publish_latency_ms (p95)
- queue_depth
- ai_cost_estimate_total

### 8.3 Alerting
- Token invalid spike
- Publish fail rate > X% dalam 15 menit
- Queue depth > threshold
- Scheduler down (heartbeat)

### 8.4 Backup & DR
- Backup MySQL harian (mysqldump / xtrabackup) + binlog replication
- Restore drill bulanan

---

## 9) Testing & QA (90–95%)

### 9.1 Unit tests
- Prompt-to-schema validator
- Dedup hashing
- Scheduler selection logic
- Retry/backoff

### 9.2 Integration tests
- Meta sandbox Page (test environment)
- Publish mock server untuk Graph API (untuk CI)
- Token encryption/decryption

### 9.3 E2E
- UI: create brand → generate draft → approve → schedule → publish → log terlihat

### 9.4 Load test (minimal)
- Simulasi 100 schedule/min (queue + worker)
- Pastikan tidak double publish

---

## 10) CI/CD & Deploy — Docker Production (95–100%)

### 10.1 Docker Build Strategy (Cache Maksimal)

**Prinsip**: setiap layer di-order agar cache hit maksimal.

#### Backend Dockerfile — `backend/Dockerfile` (multi-stage)
```dockerfile
# Stage 1: Dependencies (jarang berubah → cache layer)
FROM python:3.11-slim AS deps
WORKDIR /app
COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --no-compile -r requirements.txt

# Stage 2: App (sering berubah → layer terakhir)
FROM python:3.11-slim AS runtime
WORKDIR /app
COPY --from=deps /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=deps /usr/local/bin /usr/local/bin
COPY . .
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

#### Frontend Dockerfile — `./Dockerfile` (di root project, multi-stage)
```dockerfile
# Stage 1: Dependencies
FROM node:20-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm \
    npm ci

# Stage 2: Build
FROM deps AS build
COPY . .
RUN npm run build

# Stage 3: Serve (nginx, image kecil)
FROM nginx:alpine AS runtime
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
```

#### Cache techniques yang dipakai:
| Teknik | Tujuan |
|---|---|
| **Multi-stage build** | Image final kecil, tanpa dev dependencies |
| `--mount=type=cache` (BuildKit) | pip/npm cache persist antar build |
| **COPY dependency file dulu** | Layer deps ter-cache selama lockfile tidak berubah |
| **Layer ordering** | File yang jarang berubah di atas, source code di bawah |
| `.dockerignore` | Exclude `node_modules/`, `__pycache__/`, `.git/`, `*.pyc` |

### 10.2 Docker Compose Production
```yaml
# docker-compose.prod.yml (ringkas)
services:
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
      cache_from: ["type=local,src=/tmp/.buildx-cache"]
    restart: always
    env_file: .env.prod
    depends_on: [db, redis]
    networks: [app]

  celery-worker:
    build:
      context: ./backend
      cache_from: ["type=local,src=/tmp/.buildx-cache"]
    command: celery -A app.celery_app worker -l info
    restart: always
    env_file: .env.prod
    depends_on: [db, redis]
    networks: [app]

  celery-beat:
    build:
      context: ./backend
      cache_from: ["type=local,src=/tmp/.buildx-cache"]
    command: celery -A app.celery_app beat -l info
    restart: always
    env_file: .env.prod
    depends_on: [db, redis]
    networks: [app]

  frontend:
    build:
      context: ./
      dockerfile: Dockerfile
      cache_from: ["type=local,src=/tmp/.buildx-cache"]
    restart: always
    ports: ["80:80", "443:443"]
    networks: [app]

  db:
    image: mysql:8.0
    restart: always
    volumes: [mysql_data:/var/lib/mysql]
    env_file: .env.prod
    networks: [app]

  redis:
    image: redis:7-alpine
    restart: always
    volumes: [redis_data:/data]
    networks: [app]

volumes:
  mysql_data:
  redis_data:

networks:
  app:
```

### 10.3 CI pipeline
- Lint + unit test (dalam container)
- `docker buildx build --cache-to type=local,dest=/tmp/.buildx-cache`
- Security scan: Trivy (image vulnerability) + bandit (Python SAST)
- Migration check: `alembic upgrade head --sql` (dry-run)

### 10.4 CD pipeline
- Build image → push ke registry (Docker Hub / GHCR / private)
- Deploy: `docker compose -f docker-compose.prod.yml pull && docker compose up -d`
- Health check → smoke test → rollback otomatis jika gagal
- Feature flags untuk:
  - auto-approval
  - multi-page
  - image posting

### 10.5 Secrets & config
- `.env.prod` (tidak masuk git) — atau Docker secrets untuk Swarm
- Rotate key & token strategy
- Sensitive values: `DOCKER_SECRET` atau vault integration

### 10.6 Runbook produksi
- `docker compose logs -f backend` — debug
- `docker compose exec backend alembic upgrade head` — migration
- `docker compose restart celery-worker` — restart worker
- Cara re-auth token Page
- Cara rollback: `docker compose up -d --force-recreate`
- Cara replay job yang gagal
- Kontak support + incident severity

---

## 11) Roadmap Setelah Prod

### 11.1 Performance loop (AI belajar)
- Tarik insights (reach, engagement) per post
- Simpan sebagai `post_metrics`
- AI rekomendasi: topik/jam terbaik/format yang perform

### 11.2 Moderasi komentar (opsional)
- Webhook komentar masuk
- AI klasifikasi: spam/toxic/question/lead
- Suggested reply + approval

### 11.3 Multi-channel
- IG (jika terhubung), TikTok, X — satu content plan, beda formatter

---

## 12) Checklist “Siap Prod” (Ringkas)

- [ ] Meta app config lengkap (privacy, deletion, redirect)
- [ ] Token encryption + rotation siap
- [ ] RBAC + audit log jalan
- [ ] Scheduler & worker idempotent
- [ ] Retry/backoff + dead-letter flow
- [ ] Observability: metrics + alert + logs redacted
- [ ] Backup & restore tested
- [ ] Staging E2E success
- [ ] Runbook & incident response ada
- [ ] Rate limit & anti-spam guardrails aktif
- [ ] Docker multi-stage build + BuildKit cache optimal
- [ ] `.dockerignore` lengkap
- [ ] `docker-compose.prod.yml` tested
- [ ] Health check endpoint `/health` aktif
- [ ] Image size < 200MB (backend), < 50MB (frontend/nginx)

---

## 13) Deliverables

Struktur project:
```
botfb/                          ← root = React frontend
├── src/                         ← React source code
├── public/                      ← static assets
├── package.json                 ← frontend dependencies
├── vite.config.js               ← Vite config
├── Dockerfile                   ← frontend Docker (multi-stage → nginx)
├── nginx.conf                   ← nginx config untuk SPA
├── backend/                     ← FastAPI backend
│   ├── app/                     ← FastAPI app package
│   ├── requirements.txt
│   ├── Dockerfile               ← backend Docker (multi-stage)
│   └── alembic/                 ← DB migrations
├── docker-compose.yml           ← dev environment
├── docker-compose.prod.yml      ← production environment
├── .dockerignore
└── docs/
    ├── plan.md                  ← file ini
    ├── runbook.md
    ├── security.md
    ├── promptbook.md
    └── meta-setup.md
```

---

## 14) Next Action (mulai eksekusi)

1) Setup project: **FastAPI backend** + **React (Vite) frontend** + **MySQL** + **Redis** via Docker Compose.  
2) Buat Meta app + dapatkan Page token untuk 1 Page sandbox.  
3) Implement MVP flow: **Draft → Schedule → Celery Worker publish → Log**.  
4) Baru tambah UI approval + guardrails.

