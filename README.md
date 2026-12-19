# CafeSeat â€” Agent Context Pack

Kumpulan dokumen Markdown ini menjadi konteks, aturan, dan batasan bagi AI agent yang membantu pengembangan **CafeSeat**, aplikasi web booking dan pemantauan ketersediaan tempat kafe multi-cabang.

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
| `docs/03-business-rules-and-states.md` | BR-01â€“BR-12, rumus menu minimum, state machine, overlap dan anti-double-booking. |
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
