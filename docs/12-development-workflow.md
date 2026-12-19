# 12 — Struktur Proyek, Git, Environment, CI/CD dan Deployment

## 1. Struktur repository yang disarankan

```text
cafeseat/
├── AGENTS.md
├── README.md
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── app/                 # atau pages/, mengikuti framework
│   │   ├── services/
│   │   ├── hooks/
│   │   └── styles/
│   └── package.json
├── backend/
│   ├── presentation/
│   │   ├── routes/
│   │   └── handlers.py
│   ├── business_logic/
│   │   ├── booking_service.py
│   │   ├── availability_service.py
│   │   ├── payment_service.py
│   │   └── exceptions.py
│   ├── data_access/
│   │   ├── repositories/
│   │   └── database.py
│   ├── models/
│   ├── schemas/
│   ├── api/
│   ├── audit_log/
│   ├── ai_evaluator/
│   ├── retry_fallback/
│   ├── workers/
│   ├── tests/
│   ├── main.py
│   └── requirements.txt
├── websocket-server/
│   ├── server.js
│   └── package.json
├── database/
│   └── migrations/
├── docs/
├── logs/
├── .github/
│   └── workflows/
│       └── ci.yml
├── .env.example
├── .gitignore
└── docker-compose.yml
```

Struktur ini mengikuti ketentuan tugas dan rancangan sistem. Nama folder boleh disesuaikan selama pemisahan tanggung jawab dan seluruh materi praktikum tetap terjaga.

## 2. Git workflow

1. Inisialisasi repository dan branch `main`.
2. Commit awal berisi struktur proyek dan README.
3. Buat branch terpisah untuk fitur utama.
4. Buat commit kecil dengan pesan yang menjelaskan perubahan.
5. Merge ke `main` menggunakan `--no-ff` agar riwayat branch tetap terlihat.
6. Buat tag rilis `v1.0.0` setelah versi demonstrasi stabil.
7. Simpan bukti repo, commit, branch, merge, tag, `.gitignore` dan `.env.example`.

Contoh branch fitur:

- `feat/authentication`
- `feat/audit-log`
- `feat/database`
- `feat/booking`
- `feat/payment-simulation`
- `feat/websocket`
- `feat/ai-evaluator`
- `feat/csr-ssr`

Contoh perintah:

```bash
git init
git branch -M main
git add .
git commit -m "chore: initial CafeSeat project"

git checkout -b feat/audit-log
# implementasi audit log
git add .
git commit -m "feat: add audit log"

git checkout main
git merge --no-ff feat/audit-log -m "merge: audit log"
git tag v1.0.0
```

## 3. Environment configuration

Contoh `.env.example`:

```dotenv
DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/cafeseat
SECRET_TOKEN=replace-with-local-secret
ACCESS_TOKEN_EXPIRE_MINUTES=30
PAYMENT_SESSION_DURATION_MINUTES=5
WEBSOCKET_URL=ws://localhost:3001
REDIS_URL=redis://localhost:6379/0
```

- `.env.example` hanya template, bukan tempat menyimpan secret asli.
- `.env` lokal wajib masuk `.gitignore`.
- Gunakan `python-dotenv` untuk membaca konfigurasi backend.
- Skrip pemeriksaan secret hanya boleh mengecek keberadaan/validitas, bukan mencetak nilainya.
- Konfigurasi deployment harus disimpan sebagai secret/environment variable milik platform.

Contoh `.gitignore` minimum:

```gitignore
.venv/
__pycache__/
*.pyc
.env
node_modules/
dist/
build/
logs/*.log
```

## 4. CI/CD GitHub Actions

Pipeline minimal:

```mermaid
flowchart TD
    A[Developer push / Pull Request] --> B[GitHub Actions]
    B --> C[Install Dependencies]
    C --> D[Lint / Static Check]
    D --> E[Python Tests: pytest]
    E --> F[Frontend Tests: Vitest/Jest]
    F --> G[Build Frontend + Backend Check]
    G --> H{Semua berhasil?}
    H -- Ya --> I[Success]
    H -- Tidak --> J[Failed]
```

Pipeline wajib minimal memuat lint/static check, unit testing dan build. Simpan screenshot hasil workflow sebagai bukti.

## 5. Deployment/demo lokal

Deployment dianjurkan. Jika tidak memungkinkan, aplikasi harus dapat dijalankan dan didemonstrasikan secara lokal. Komponen yang perlu tersedia bersama:

| Komponen | Contoh alamat lokal | Pemeriksaan |
|---|---|---|
| Frontend | `localhost:3000` | Halaman pelanggan/dashboard terbuka. |
| Backend | `localhost:8000` | `/health` dan `/docs` dapat diakses. |
| PostgreSQL | `localhost:5432` | Koneksi dan migration berhasil. |
| WebSocket | `localhost:3001` | Handshake dan join room cabang berhasil. |
| Redis | `localhost:6379` | Pub/Sub berfungsi bila digunakan. |
| Worker | Proses terpisah | Expiration dan outbox diproses. |

Jaga konfigurasi environment untuk tiap layanan. Jangan menaruh rahasia di source code atau commit.

## 6. Bukti pengembangan yang harus disiapkan

- Screenshot repository.
- Riwayat commit dan daftar branch.
- Bukti merge `--no-ff` dan tag.
- Isi `.gitignore` dan `.env.example`.
- Hasil CI pipeline.
- README cara menjalankan semua service.
- Screenshot demo alur pelanggan dan dashboard pengelola.
- Output pengujian backend, frontend, WebSocket, dan Lighthouse.

### Menjalankan WebSocket secara lokal

Pastikan PostgreSQL, backend FastAPI, dan Redis berjalan. Salin `websocket-server/.env.example` menjadi `.env`, set konfigurasi backend `REDIS_URL`, lalu dari folder `websocket-server` jalankan `npm.cmd ci`, `npm.cmd test`, dan `npm.cmd start`. Jalankan `backend/scripts/publish_realtime_outbox.py` sebagai proses worker terpisah. Worker dapat dijalankan lebih dari satu karena claim memakai `SKIP LOCKED`; presence masih lokal satu Node process. Detail ada di dokumen Milestone 5.
