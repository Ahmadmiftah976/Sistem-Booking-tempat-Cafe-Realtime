# CafeSeat — Booking & Pemantauan Ketersediaan Tempat Kafe Multi-Cabang

Aplikasi web booking dan pemantauan ketersediaan tempat kafe multi-organisasi dan multi-cabang. Dokumentasi di bawah menjadi acuan arsitektur, aturan bisnis, panduan menjalankan seluruh service, dan bukti verifikasi **CafeSeat**.

## Mulai dari sini

1. Baca [`AGENTS.md`](AGENTS.md) terlebih dahulu. File ini berisi aturan utama yang wajib dipatuhi agent.
2. Baca [`docs/00-project-context.md`](docs/00-project-context.md) untuk memahami tujuan, pengguna, dan ruang lingkup.
3. Baca [`docs/03-business-rules-and-states.md`](docs/03-business-rules-and-states.md) sebelum mengubah logika booking/payment/availability.
4. Baca dokumen spesifik sesuai area kerja: arsitektur, database, API, realtime, UI, keamanan, testing, atau materi praktikum.

## Daftar dokumen

| File | Isi |
|---|---|
| `AGENTS.md` | Aturan utama dan instruksi kerja agent. |
| `docs/00-project-context.md` | Ringkasan proyek, masalah, tujuan, pengguna, ruang lingkup, dan sumber acuan. |
| `docs/01-requirements.md` | PRD, functional requirements, non-functional requirements, aktor dan kebutuhan. |
| `docs/02-business-process.md` | Proses As-Is/To-Be, booking, pembayaran, operasional staff, admin dan pemilik. |
| `docs/03-business-rules-and-states.md` | BR-01–BR-12, rumus menu minimum, state machine, overlap dan anti-double-booking. |
| `docs/04-system-architecture.md` | Stack, komponen, layered architecture, alur komunikasi dan tanggung jawab. |
| `docs/05-data-model-and-erd.md` | ERD Mermaid, tabel, atribut inti, relasi, constraint, indeks dan query ketersediaan. |
| `docs/06-api-contract.md` | Konvensi dan daftar endpoint REST, contoh payload, response, dan HTTP status. |
| `docs/07-realtime-and-websocket.md` | Room cabang, event, online count, server push, outbox dan Redis Pub/Sub. |
| `docs/08-ui-and-navigation.md` | Sitemap, halaman, wireframe tekstual dan prinsip UI. |
| `docs/09-security.md` | Kontrol keamanan, role/scope, risiko dan mitigasi. |
| `docs/10-practical-materials.md` | Pemetaan dan implementasi 10 materi praktikum wajib. |
| `docs/11-testing-and-acceptance.md` | Strategi testing, skenario aturan bisnis, retry/fallback, WebSocket dan Lighthouse. |
| `docs/12-development-workflow.md` | Struktur repository, Git workflow, environment, CI/CD dan deployment. |
| `docs/13-implementation-roadmap.md` | Urutan implementasi yang direkomendasikan dan deliverable. |
| `docs/14-decisions-and-open-questions.md` | Keputusan yang sudah ditetapkan, konfigurasi contoh, dan hal yang belum diputuskan. |
| `docs/15-glossary.md` | Istilah domain dan status penting. |
| `docs/16-development-audit-and-plan.md` | Audit awal, milestone, dan hasil aktual implementasi. |
| `docs/17-database-foundation.md` | Konfigurasi PostgreSQL, model SQLAlchemy, Alembic, seed dan integration tests. |
| `docs/18-milestone-3-auth-master-data.md` | Authentication dan master data. |
| `docs/19-milestone-4-booking-payment.md` | Implementasi dan bukti verifikasi booking/payment engine. |
| `docs/20-milestone-5-realtime-websocket.md` | Arsitektur, setup, test dan batasan server realtime. |
| `docs/21-milestone-6-ui-ux-design-specification.md` | Spesifikasi UI/UX *Cafe timetable, with a warm editorial margin*. |
| `docs/22-milestone-6-phase-2-frontend-foundation.md` | Fondasi frontend, token warna, audit kontras, dan komponen dasar. |
| `docs/23-milestone-6-phase-3a-public-experience.md` | Halaman publik `/`, `/cafes`, dan `/cafes/[branchId]`. |
| `docs/24-milestone-6-phase-3b-authentication-booking.md` | Autentikasi, akun customer, alur booking, dan simulasi pembayaran. |
| `docs/25-milestone-6-phase-3c-staff-operations-dashboard-reports.md` | Operasional staff, CRUD meja/menu, dashboard, dan laporan. |
| `docs/26-milestone-6-frontend-visual-audit-and-repair.md` | Audit visual lintas 14 route produksi × 3 viewport beserta perbaikan CSS. |
| `docs/27-practical-materials-and-3-role-flow.md` | Pemetaan bukti 10 materi praktikum dan alur fokus Guest, Customer, Owner. |
| `docs/28-use-case-and-class-diagrams.md` | Use Case Diagram dan Class Diagram (interface, abstract class & SOLID). |

## Konteks dan status dokumen

- Acuan tugas: `SOAL FP PEMLAN.pdf` (28 halaman), khususnya ketentuan proyek, 10 materi praktikum, struktur proyek, keamanan, dokumentasi, testing/CI-CD, deployment dan Oral Code Defense.
- Acuan desain: `Rancangan_Sistem_CafeSeat.docx`, versi rancangan konseptual tanggal 18 Desember 2026.
- Dokumen ini menjabarkan rancangan konseptual ke file Markdown modular. Diagram Mermaid merupakan diagram konseptual yang dapat diperbarui saat desain final dan kode aktual tersedia.
- Ini **bukan** bukti bahwa aplikasi telah diimplementasikan, diuji, atau di-deploy. Semua hasil test, screenshot, angka Lighthouse, dan status implementasi harus berasal dari bukti aktual.

## Prinsip desain paling penting

**Booking `PENDING_PAYMENT` tidak mengunci meja.** Meja baru terpesan setelah backend mengonfirmasi payment dan booking secara atomik setelah memeriksa deadline serta konflik slot. Ketersediaan selalu dihitung untuk cabang, meja, dan rentang waktu tertentu.
## Prasyarat

- Python 3.12 atau lebih baru dengan `pip` (`python -m pip`).
- PostgreSQL service aktif dan database `cafeseat_dev` tersedia; kredensial koneksi diatur pada `.env`.
- PowerShell pada Windows untuk perintah di bawah.
- Node.js 20+ dan npm diperlukan untuk WebSocket server. Docker opsional dan bukan prasyarat karena service dapat dijalankan langsung.

## Menyiapkan dan menjalankan backend

Jalankan dari root repository:

```powershell
python -m venv .venv

.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env } else { Write-Host '.env already exists; kept it unchanged.' }
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
```

Server lokal berjalan di `http://127.0.0.1:8000`. `GET http://127.0.0.1:8000/health/live` memeriksa proses API; `GET http://127.0.0.1:8000/health/ready` menjalankan `SELECT 1` ke PostgreSQL. Swagger tersedia di `http://127.0.0.1:8000/docs` dan OpenAPI di `http://127.0.0.1:8000/openapi.json`.

`.env` lokal diabaikan Git. Jangan gunakan nilai placeholder `.env.example` sebagai secret deployment.

## Migration dan seed database

Jalankan dari root repository setelah memastikan PostgreSQL aktif dan `DATABASE_URL` mengarah ke `cafeseat_dev`:

```powershell
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe backend/scripts/seed_demo_data.py
```

Alembic membuat dan memperbarui schema; jangan buat tabel manual. Seeder aman dijalankan berulang. Akun seed memiliki hash acak tanpa password demo, sehingga tidak dapat digunakan untuk login.

## Integration test database

Tes memakai database terpisah bernama `cafeseat_test`. Buat database tersebut sekali (script tidak menghapus database):

```powershell
.\.venv\Scripts\python.exe backend/scripts/create_test_database.py
.\.venv\Scripts\python.exe -m pytest
```

## Booking & payment engine (Milestone 4)

Setelah PostgreSQL tersedia dan migration terpasang, jalankan API seperti biasa dengan Uvicorn. Availability dapat dilihat tanpa login; pembuatan booking dan simulasi payment memerlukan bearer token. Payment simulation hanya aktif pada `APP_ENV=development`, `demo`, atau `test` dan tidak terhubung ke payment gateway.

Pengaturan opsional pada `.env`:

```dotenv
PAYMENT_SESSION_DURATION_MINUTES=5
# PAYMENT_MAX_ATTEMPTS=3
```

`PAYMENT_MAX_ATTEMPTS` bila tidak diatur tidak membatasi jumlah attempt, tetapi hanya satu payment PENDING diizinkan per booking. Setiap invocation expiry worker memproses satu batch; jalankan berulang menggunakan Task Scheduler/cron sesuai kebutuhan:

```powershell
.\.venv\Scripts\python.exe backend/scripts/expire_payments.py --batch-size 100
```

Endpoint booking dan payment tercantum pada [`docs/06-api-contract.md`](docs/06-api-contract.md). Detail lifecycle, transaksi konfirmasi, migration, dan hasil test aktual dicatat di [`docs/19-milestone-4-booking-payment.md`](docs/19-milestone-4-booking-payment.md).

Jika `DATABASE_TEST_URL` tersedia, URL tersebut harus menuju database bernama persis `cafeseat_test`. Jika tidak, test URL diturunkan dari `DATABASE_URL` hanya saat database development bernama `cafeseat_dev`. Fixture memverifikasi nama database sebelum membuat dan membersihkan tabel, sehingga tidak menyentuh schema development.

## Menjalankan test backend

Perintah berikut memakai interpreter virtual environment proyek:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

## Authentication dan master data (Milestone 3)

Atur `SECRET_TOKEN` lokal menjadi string acak minimal 32 karakter. Jangan mencetak atau meng-commit nilainya. Registrasi hanya membuat akun CUSTOMER; payload registrasi tidak dapat menetapkan role. Membuat organization mensyaratkan akun yang sudah menjadi OWNER. Owner pertama diprovisikan melalui CLI lokal tepercaya `python backend/scripts/provision_first_owner.py` (terbatas ke database `cafeseat_dev`); jalur ini tidak tersedia lewat registrasi publik. OWNER membuat branch dan menetapkan membership STAFF/BRANCH_ADMIN. BRANCH_ADMIN mengelola meja/menu pada branch yang ditugaskan. Organization/table/menu dinonaktifkan secara lunak agar relasi historis tetap utuh.

Bearer token bersifat opaque, berumur `ACCESS_TOKEN_EXPIRE_MINUTES`, dan hanya HMAC digest yang disimpan ke `auth_sessions`; logout mencabut sesi. Password disimpan sebagai hash scrypt. Setelah memperbarui kode, jalankan migration pada `cafeseat_dev`:

```powershell
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini check
```

Jalankan suite regresi dan API dengan perintah python -m pytest dari virtual environment proyek; semua integration test hanya boleh memakai `cafeseat_test`. Dokumentasi endpoint lengkap tersedia di Swagger `/docs` dan `docs/06-api-contract.md`.

Dependency pengujian (`pytest` dan `httpx2`) tercantum di `backend/requirements-dev.txt`, yang juga memasang dependency aplikasi dari `backend/requirements.txt`.

## WebSocket dan realtime (Milestone 5)

WebSocket server Socket.IO berada di `websocket-server/`. PostgreSQL tetap menjadi sumber kebenaran; backend memasukkan event ke transactional outbox, worker menerbitkannya ke Redis Pub/Sub, lalu Node.js mengirimnya ke room `branch:<branch_id>`. Siapkan Redis lokal (contoh Redis pada `localhost:6379`) dan backend yang berjalan sebelum menjalankan worker dan server realtime.

```powershell
cd websocket-server
npm.cmd ci
Copy-Item .env.example .env # hanya jika .env belum tersedia
npm.cmd test
npm.cmd start
```

Konfigurasi backend `.env` membutuhkan `REDIS_URL` dan `REDIS_EVENTS_CHANNEL`; WebSocket `.env` memakai variabel di `websocket-server/.env.example`. Jangan salin credential nyata ke dokumentasi atau Git. Worker outbox berjalan terus-menerus dan aman dijalankan oleh beberapa worker karena menggunakan `FOR UPDATE SKIP LOCKED`:

```powershell
cd ..
.\.venv\Scripts\python.exe backend/scripts/publish_realtime_outbox.py
# Satu batch untuk pemeriksaan manual:
.\.venv\Scripts\python.exe backend/scripts/publish_realtime_outbox.py --once
```

Sesudah reconnect, client harus mengambil snapshot terbaru melalui REST availability sebelum memperlakukan event berikutnya sebagai update incremental. Panduan komponen, event dan batas operasional ada di [`docs/20-milestone-5-realtime-websocket.md`](docs/20-milestone-5-realtime-websocket.md). Pengembangan UI monitoring tetap berada di milestone selanjutnya.

## Frontend foundation (Milestone 6 Phase 2)

The Next.js App Router foundation is in `frontend/`. Use Node.js 24.12.0+ (Next.js 16 requires Node.js 20.9 or newer) and npm. From the repository root:

```powershell
cd frontend
npm ci
Copy-Item .env.example .env.local # optional; keep any existing local env file
npm run dev
```

The internal design-system preview is at `http://localhost:3000/design-system` in development. Configure `CAFESEAT_API_BASE_URL` and `CAFESEAT_WEBSOCKET_URL` in `.env.local` only if the default local service URLs differ. Run `npm run lint`, `npm run typecheck`, `npm run test`, `npm run contrast`, and `npm run build` from `frontend/`. See [`docs/22-milestone-6-phase-2-frontend-foundation.md`](docs/22-milestone-6-phase-2-frontend-foundation.md) for the verified versions, design, accessibility audit, API boundary, and current limitations.

## Panduan Demo Cepat (3 Role Utama: Guest, Customer, Owner)

Urutan menjalankan seluruh service lokal di PowerShell (masing-masing di terminal terpisah):

1. Pastikan **PostgreSQL** (`:5432`) dan **Memurai/Redis** (`:6379`) aktif.
2. **Backend FastAPI** (dari root repository):
   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
   ```
3. **Outbox Publisher** (dari root repository):
   ```powershell
   .\.venv\Scripts\python.exe backend/scripts/publish_realtime_outbox.py
   ```
4. **WebSocket Server** (dari `websocket-server/`):
   ```powershell
   npm.cmd start
   ```
5. **Frontend Next.js** (dari `frontend/`):
   ```powershell
   npm.cmd run build
   npm.cmd run start
   ```
   *(Atau gunakan `npm.cmd run dev` selama pengembangan.)*

Buka **`http://localhost:3000`** (gunakan `localhost`, bukan `127.0.0.1`).

### Alur Demo

- **Guest:** buka `/` → `/cafes` → `/cafes/[branchId]` untuk melihat katalog cabang, menu, dan cek ketersediaan meja.
- **Customer:** daftar di `/register` atau masuk di `/login` (otomatis ke `/account`) → buat booking dengan total quantity menu `>= ceil(kapasitas / 2)` → selesaikan simulasi pembayaran di `/payment/[paymentId]` → lihat detail di `/bookings/[bookingId]` dan coba **AI Review Evaluator** simulasi.
- **Owner:** masuk di `/login` (otomatis diarahkan ke **`/owner/dashboard`**) → gunakan navigasi atas untuk mengelola **Monitoring** (`/staff/monitoring`), **Bookings** (`/staff/bookings`), **Tables** (`/admin/tables`), **Menus** (`/admin/menus`), **Branch reports** (`/admin/dashboard`), dan **Audit logs** (`/admin/audit-logs`).

### Pengujian CSR, SSR & Lighthouse (Materi 10)

1. Buka `http://localhost:3000/csr` (HTML awal shell; data diambil browser lewat `/api/customer?directory=1`) dan `http://localhost:3000/ssr` (data dirender server di HTML awal).
2. Di Chrome DevTools → tab **Lighthouse**, pilih throttling **Fast 3G** dan jalankan audit untuk kedua halaman.
3. Catat nilai **FCP**, **LCP**, dan **Performance Score** aktual beserta screenshot hasilnya.

### CI/CD

Workflow GitHub Actions tersedia di [`.github/workflows/ci.yml`](.github/workflows/ci.yml) dan menjalankan 3 job otomatis pada `push` (`main`, `feat/**`) dan `pull_request`:
- **Backend:** migrasi Alembic + `pytest backend/tests` dengan PostgreSQL 16 service.
- **WebSocket:** `npm test` di `websocket-server/`.
- **Frontend:** `typecheck`, `lint`, `test`, `contrast`, dan `build` di `frontend/`.
