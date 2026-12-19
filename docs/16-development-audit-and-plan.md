# Audit Awal dan Rencana Implementasi

## Cakupan audit

Audit dilakukan terhadap `AGENTS.md`, `README.md`, serta seluruh dokumen `docs/00` sampai `docs/15`. File acuan eksternal `SOAL FP PEMLAN.pdf` disebut dalam dokumentasi tetapi tidak tersedia di root workspace saat audit.

## Temuan repository

- Workspace awal hanya berisi instruksi, dokumen rancangan, dan `Rancangan_Sistem_CafeSeat.docx`.
- Belum ada implementasi backend, frontend, WebSocket, model database, migration, dependency manifest, environment template, atau workflow CI.
- Direktori ini belum menjadi repository Git saat pemeriksaan awal.
- Dokumen menetapkan FastAPI/Pydantic, SQLAlchemy/Alembic/PostgreSQL, JavaScript/Next.js, serta Node.js Socket.IO; Redis direkomendasikan untuk komunikasi antarproses.
- Aturan kritis telah konsisten: booking `PENDING_PAYMENT` tidak memblokir slot; konfirmasi harus memeriksa deadline dan overlap secara atomik; minimum menu adalah `ceil(kapasitas/2)`; harga memakai snapshot; event dipublikasikan setelah commit.

## Risiko dan keputusan terbuka

Sebelum alur booking/payment final dibangun, rujuk `docs/14-decisions-and-open-questions.md`: durasi booking, jam operasional, kebijakan pembatalan, retry payment, status konflik, status cleaning, no-show, multi-role per cabang, dan rubrik evaluator belum final. Nilai contoh pada dokumen tidak dianggap sebagai keputusan produk.

Desain transaksi final juga perlu mempertahankan aturan bahwa payment `SUCCESS` hanya tersimpan bersama booking `CONFIRMED`. Untuk konflik konfirmasi, dokumen merekomendasikan status `REJECTED`; implementasi harus menyinkronkan enum, API, dan transaksi sebelum fitur itu dibuat.

## Implementation plan

| Milestone | Pekerjaan | Area utama | Kriteria penerimaan |
|---|---|---|---|
| 1. Fondasi | Konfigurasi environment, aplikasi FastAPI, struktur lapisan, scaffold frontend, PostgreSQL/Alembic, petunjuk lokal | Root, `backend/`, `frontend/`, `database/` | Aplikasi backend hidup; konfigurasi tidak membocorkan secret; service lokal dapat dijalankan. |
| 2. Model data | SQLAlchemy models, constraint, repository interface/implementasi, migration dan seed demo | `backend/data_access/`, `backend/models/`, `database/` | Relasi dan constraint mengikuti ERD; migration upgrade/rollback dapat diverifikasi. |
| 3. Master data dan akses | Auth, memberships, branch/table/menu CRUD, scope authorization | `backend/presentation/`, `backend/business_logic/`, `backend/data_access/` | Role dan akses cabang ditegakkan di server; CRUD memakai PostgreSQL. |
| 4. Booking dan payment | Availability, kapasitas/menu, pending booking, payment simulation, expiry, locking, idempotency, outbox | Service/repository/API dan worker | Aturan BR-01–BR-12 terpenuhi; uji konkurensi menunjukkan paling banyak satu konfirmasi. |
| 5. Realtime dan operasional | Socket.IO auth/rooms, heartbeat, online count, outbox publisher, check-in/checkout/cleaning | `websocket-server/`, worker, frontend | Event sesudah commit; isolasi cabang dan reconnect terverifikasi. |
| 6. UI dan praktikum | Customer/admin UI, CSR/SSR, audit log, evaluator, retry/fallback, dashboards | `frontend/`, backend services | Sepuluh materi terhubung ke alur nyata dan bukti pengujian tersedia. |
| 7. QA dan finalisasi | CI, test suite, Lighthouse Fast 3G, dokumentasi demo | `.github/`, docs | Hasil aktual dicatat; tidak ada klaim tanpa bukti. |

## Fondasi yang dibuat pada milestone awal

- Tambahkan `.gitignore` dan `.env.example` yang mengabaikan `.env` lokal dan memakai nilai placeholder.
- Sediakan manifest dependency backend dan settings berbasis environment.
- Sediakan endpoint liveness `/health/live`; endpoint ini hanya memeriksa proses API, bukan koneksi database.
- Pertahankan milestone ini tanpa mengimplementasikan aturan booking sebelum layer data, transaksi, dan keputusan yang diperlukan tersedia.

## File yang direncanakan per milestone

1. **Fondasi (sekarang):** `.gitignore`, `.env.example`, `backend/requirements.txt`, `backend/app/{__init__.py,config.py,main.py}`, dokumen audit ini.
2. **Database:** `backend/data_access/`, `backend/models/`, `backend/migrations/` (Alembic), konfigurasi PostgreSQL dan seed; update dokumentasi model.
3. **Master data:** schemas, repository contracts/implementations, services, routes dan integration tests.
4. **Booking/payment:** domain exceptions, booking/payment services, locking/idempotency, worker expiry dan outbox; update API/business-rule docs.
5. **Realtime:** `websocket-server/`, client connection flow dan outbox publishing.
6. **Frontend/praktikum:** `frontend/`, audit persistence, evaluator, retry/fallback, dashboards dan CSR/SSR.
7. **Delivery:** GitHub Actions, runbook, hasil QA dan Lighthouse.

## Verifikasi

- Milestone 1: import/start API dan GET `/health/live`.
- Milestone 2: migration upgrade/downgrade dan repository integration tests terhadap PostgreSQL.
- Milestone 3: API CRUD/auth tests, termasuk IDOR/cross-branch denial.
- Milestone 4: aturan minimum menu, expiry, idempotency, overlap dan simultaneous confirmation tests.
- Milestone 5: dua klien WebSocket, heartbeat, authorized room, reconnect dan outbox retry.
- Milestone 6: frontend behavior, CSR/SSR content comparison, evaluator/retry tests, Lighthouse aktual.
- Milestone 7: CI dan acceptance suite penuh.

## Hasil verifikasi fondasi backend (18 Desember 2026)

- Lingkungan: Python 3.12.10 dan pip 25.0.1 tersedia melalui `python`; launcher Windows `py` tidak terpasang. Node.js 24.12.0 dan npm 11.6.2 tersedia. Docker CLI 29.4.0 tersedia, tetapi daemon tidak terdeteksi dan tidak diperlukan untuk milestone ini.
- `.venv` proyek berhasil dibuat. Seluruh dependency aplikasi terpasang di dalamnya: FastAPI 0.168.3, Uvicorn 0.58.0, pydantic-settings 2.16.4, SQLAlchemy 2.1.10, Alembic 1.20.1, psycopg 3.3.10 dan binary driver 3.3.10. Dependency test: pytest 8.4.2 dan httpx2 2.18.1. `httpx2` ditambahkan karena versi Starlette yang terpasang memintanya untuk `TestClient`; dependency test dipisahkan di `backend/requirements-dev.txt`.
- Tes `backend/tests/test_health.py`: **4 passed** (health status/body, metode POST yang tidak didukung, Swagger/OpenAPI, dan pembacaan `APP_ENV` dari `.env` sementara).
- Server Uvicorn dijalankan pada loopback port 8765. Request HTTP nyata menghasilkan `GET /health/live` 200 dengan `{"status":"ok","environment":"development"}`, `/docs` 200 dan memuat Swagger UI, serta `/openapi.json` 200 dengan path `/health/live`.
- `.env` tidak ada di workspace dan terabaikan oleh Git; `.env.example` tidak terabaikan. Pemeriksaan dilakukan tanpa menampilkan nilai secret.
- `pip check` dan verifikasi akhir dependency dilakukan setelah instalasi. Belum ada koneksi database pada endpoint liveness. Tidak ada commit yang dibuat.

Sandbox awal menolak akses indeks paket dan request TestClient/loopback. Instalasi dependency, seluruh pytest, dan pemeriksaan HTTP dilakukan setelah memperoleh akses yang dibutuhkan; hasil di atas berasal dari eksekusi tersebut.

## Hasil Milestone 2 — Database Foundation (18 Desember 2026)

### Implementasi

- Environment `.env` diperiksa tanpa mencetak nilai. `DATABASE_URL` memuat prefix nama variabel yang terduplikasi; prefix itu diperbaiki tanpa mengubah kredensial yang tersisa. Settings sekarang memakai `SecretStr` untuk URL database. `.env.example` menyediakan target `cafeseat_dev` dan `cafeseat_test` dengan placeholder.
- PostgreSQL service lokal aktif. Database `cafeseat_dev` awalnya tidak memiliki tabel aplikasi. Database `cafeseat_test` dibuat hanya jika belum ada; tidak ada database yang dihapus.
- Koneksi menggunakan SQLAlchemy synchronous 2.x dengan psycopg, `pool_pre_ping`, session-per-request, dan readiness endpoint `GET /health/ready` (`SELECT 1`).
- Dua revision Alembic diterapkan pada `cafeseat_dev`: `92d5691168f3` membuat schema awal 12 tabel; `d762c8f4e672` menyelaraskan index menu `(branch_id, is_available)`. `alembic check` menyatakan tidak ada operasi upgrade baru.
- Seeder idempotent menghasilkan 2 organizations, 3 branches, 5 users, 5 memberships, 9 tables, dan 9 menu items. Seeder dijalankan dua kali dengan jumlah yang sama. Hash password seed berasal dari secret acak yang tidak disimpan; akun demo belum dapat login.
- `booking.table_id` dan `booking.branch_id` terikat dengan composite foreign key. ERD `booking_items` tidak memuat `branch_id`, jadi pemeriksaan menu satu cabang dengan booking masih harus dilakukan oleh booking service.

### Pengujian dan bukti

- `python -m pytest -q`: **14 passed** pada PostgreSQL `cafeseat_test`; tes mencakup koneksi, model/relasi, FK, unique/check constraint, CRUD, isolasi cabang meja, seed idempotent, readiness API, dan redaksi URL database pada `Settings`. Fixture menolak database selain `cafeseat_test` dan hanya membuat/membersihkan tabel dalam DB tersebut.
- Uvicorn berjalan sementara pada loopback port 8766. HTTP nyata: `/health/live` 200, `/health/ready` 200 dengan `{"status":"ok","database":"ready"}`, `/docs` 200 berisi Swagger UI, dan `/openapi.json` 200 memuat path readiness.
- PostgreSQL menunjukkan revision Alembic `d762c8f4e672` sebagai head dan schema konsisten dengan metadata. Tidak ada commit yang dibuat.

## Hasil Milestone 3 — Authentication & Master Data (19 Desember 2026)

### Implementasi dan keputusan schema

- Branch kerja: `feat/auth-master-data`. Tidak ada commit/push/merge. Implementasi memanfaatkan FastAPI, Pydantic, SQLAlchemy synchronous dan PostgreSQL yang telah tersedia; tidak ada dependency aplikasi tambahan. `requirements.txt` tidak berubah.
- Authentication: register/login mengeluarkan opaque bearer token; yang disimpan hanya HMAC-SHA256 digest pada tabel `auth_sessions`. Sesi memiliki masa berlaku configurable dan logout mencabutnya. Password baru memakai salted scrypt melalui standard library; verifier tetap mendukung PBKDF2 untuk kompatibilitas akun seed. API response models menghapus `password_hash` dan owner UUID dari response.
- Login/register dibatasi secara per-IP dan per proses (10/20 request per menit). Deployment multi-worker perlu shared rate-limit store. Registrasi hanya membuat CUSTOMER; create organization mewajibkan OWNER existing. First owner dibuat lewat CLI lokal tepercaya `backend/scripts/provision_first_owner.py`, dibatasi untuk `cafeseat_dev`.
- Schema tambahan disetujui oleh instruksi milestone karena ERD belum mendukung organization ownership, session revocation dan deactivation: `organizations.owner_id`, `organizations.is_active`, `cafe_tables.is_active`, tabel `auth_sessions`. Migration `f3a9c120b641` mengisi owner existing dari membership OWNER pertama berdasarkan UUID branch dan gagal secara transaksional jika tidak dapat memetakan organization. Organization/table/branch/menu dihapus secara soft delete/deactivation.
- OWNER mengelola organisasi, cabang dan membership STAFF/BRANCH_ADMIN; BRANCH_ADMIN dapat mengelola meja dan menu di cabangnya; STAFF/CUSTOMER ditolak untuk mutasi katalog. Public listing hanya mengembalikan entitas aktif/tersedia. Booking, payment, dashboard dan realtime tetap di luar milestone.

### Verifikasi aktual

- `alembic upgrade head` pada `cafeseat_dev`: berhasil; current revision `f3a9c120b641 (head)`.
- `alembic check`: `No new upgrade operations detected.`
- Inspeksi PostgreSQL read-only menunjukkan 13 tabel aplikasi (ditambah `alembic_version`) dan seluruh 2 organization existing memiliki owner terisi.
- `pytest -q`: **21 passed** pada `cafeseat_test`. Meliputi semua 14 regression test sebelumnya, 5 security/OpenAPI checks, dan 2 database-backed API test untuk auth, role/object scope, branch isolation, membership, table/menu CRUD dan soft delete.
- API OpenAPI berisi 17 path (15 path `/api/v1` ditambah health readiness/liveness) untuk auth, organization, branch, membership, table dan menu. Uvicorn dijalankan sementara di loopback port 8767; HTTP aktual: `/health/live` 200, `/health/ready` 200 (`database: ready`), dan `/docs` 200. TestClient API menguji request/response, termasuk response password-free. Proses Uvicorn dihentikan setelah verifikasi.
- Pemeriksaan Git final review: 23 file relevan (14 modified, 9 file baru); semuanya akan di-stage untuk review commit. `.env` tidak tracked; `.env.example` tracked. `.venv`, `__pycache__` dan `.pytest_cache` cocok dengan aturan ignore; `git diff --check` lulus. Tidak ada credential/secret yang ditambahkan. Setelah review, staging berisi 23 file tanpa commit.

### File milestone

- Schema/API: `backend/app/presentation/schemas.py`, `backend/app/presentation/routes/auth_master_data.py`, `backend/app/main.py`.
- Password/session/bootstrap support: `backend/app/business_logic/security.py`, `backend/app/business_logic/provisioning.py`, `backend/scripts/provision_first_owner.py`.
- ORM dan migration: `backend/app/data_access/models/{identity,organization,catalog}.py`, `backend/app/data_access/seed.py`, `backend/migrations/versions/f3a9c120b641_auth_and_master_data.py`.
- Tests: `backend/tests/test_auth_master_data_api.py`, `backend/tests/test_auth_master_data_contracts.py`, dan update `backend/tests/test_database.py`.
- Docs: README, API contract, ERD, decisions, database foundation, audit log ini, dan `docs/18-milestone-3-auth-master-data.md`.

### File milestone

- Model: `backend/app/data_access/models/` (12 entitas), koneksi/session `backend/app/data_access/database.py`.
- Migration: `backend/alembic.ini`, `backend/migrations/`, `backend/migrations/versions/`.
- Seed/database tools: `backend/app/data_access/seed.py`, `backend/scripts/`.
- Readiness: `backend/app/presentation/routes/database_health.py`.
- Integration tests: `backend/tests/conftest.py`, `backend/tests/test_database.py`, dan health tests.
- Runbook: `docs/17-database-foundation.md`, `README.md`, serta update pada dokumen ERD ini.

## Hasil Milestone 4 — Booking & Payment Engine (19 Desember 2026)

### Implementasi

- Branch kerja tetap `feat/booking-payment`, HEAD dasar `eaf22a2`; tidak ada commit, push, atau merge.
- Availability, booking, payment simulation, payment retry session, expiration service/worker dan API dibuat di lapisan presentation/business_logic/data_access. Konfirmasi mengunci payment, booking, dan meja, memvalidasi ulang slot serta payment, lalu menyimpan payment, booking, dan outbox dalam satu transaksi. Simulation hanya aktif pada APP_ENV development/demo/test dan tidak memakai gateway.
- Aturan mengikuti `docs/03-business-rules-and-states.md`: pending tidak memblokir meja; quantity minimum `ceil(capacity/2)` berdasarkan total quantity; harga disimpan sebagai snapshot; booking/payment expire menurut waktu server; konflik konfirmasi membuat kedua status REJECTED.
- Config payment: `PAYMENT_SESSION_DURATION_MINUTES` default 5; `PAYMENT_MAX_ATTEMPTS` opsional (tanpa batas saat unset). Hanya satu payment PENDING per booking ditegakkan oleh partial unique PostgreSQL index. Pembuatan ulang sesi aktif mengembalikan sesi yang sama; payment terminal idempotent.
- Migration additive `b4c7e82d1f03` menambahkan unique transaction reference, status/deadline index, dan partial unique index. Revision `c91d3a6e4b20` menambahkan urutan attempt payment, extension `btree_gist`, dan exclusion constraint database terhadap overlap. Tidak ada tabel baru. Head `c91d3a6e4b20` diterapkan pada `cafeseat_dev`; alembic check bersih.
- Uvicorn berjalan dan diverifikasi lewat HTTP nyata: `/health/live`, `/health/ready`, dan `/docs` masing-masing 200; OpenAPI memuat 25 path.

### Regression dan integration testing

- `python -m pytest -q --tb=short`: **39 passed** pada `cafeseat_test`.
- Coverage baru: validasi kapasitas/minimum/menu/time, harga snapshot, availability overlap dan meja operasional, IDOR/branch scope, retry/idempotency, payment expiry dan tampering, unique constraints, transaksi double-confirmation concurrent, serta worker expiry concurrent/idempotent.
- Dua test concurrency memakai thread dan koneksi PostgreSQL independen; satu mengonfirmasi dua booking pada meja/slot sama, satu menjalankan dua batch worker expiry serentak.
- Fixture test sekarang menjalankan migration penuh ke head pada `cafeseat_test` dan menolak database selain target test. Database development hanya menerima migration yang diminta; pengujian tidak menulis ke sana. PostgreSQL development read-only verification mengonfirmasi 13 tabel, `attempt_number`, unique payment constraints, kedua payment index, extension `btree_gist`, dan exclusion constraint.
- Uvicorn final dijalankan sementara pada port loopback 8871: `/health/live`, `/health/ready`, dan `/docs` semuanya 200; Swagger UI tersedia dan OpenAPI memuat 25 path, termasuk 8 path booking/payment.
- Perubahan belum di-commit. Tidak memulai frontend, booking UI, payment gateway, realtime server, dashboard, cancellation atau operasional meja.

## Hasil Milestone 5 — WebSocket & Realtime Monitoring (19 Desember 2026)

- Node.js 24.12.0/npm 11.6.2 tersedia; Redis server lokal tidak tersedia, dan Docker daemon tidak aktif. Dependency Node dipasang melalui `npm.cmd ci`; paket runtime termasuk Socket.IO, Redis client, dotenv dan Zod. Backend menambahkan `redis>=5,<7` (terpasang redis 6.4.0). Tidak ada secret yang ditampilkan.
- `websocket-server/` berisi server Socket.IO, validasi event, session/branch auth melalui FastAPI, room branch, presence, heartbeat, Redis subscriber dan pengujian client. Tidak ada frontend yang dibuat.
- Backend menambah endpoint sesi/branch realtime, publisher transactional outbox, worker kontinu/`--once`, dan migrasi additive `d6e2a871c4f9` yang menambah jadwal retry persisten. Migration diterapkan pada `cafeseat_dev`; `alembic current` head `d6e2a871c4f9`; `alembic check`: tidak ada operasi baru.
- `python -m pytest backend/tests -q --tb=short`: **45 passed** pada `cafeseat_test`. `npm.cmd test`: **3 passed**, meliputi dua client simultan, branch isolation, reconnect, presence, heartbeat lima detik dan revoke session. `pip check` bersih.
- Redis publish/retry pada Python test menggunakan fake Redis. Test Socket.IO menginjeksikan subscriber/event, jadi tidak membuktikan Redis end-to-end. `npm.cmd audit --omit=dev` gagal mengambil advisori dari registry; audit keamanan dependency terbaru belum terverifikasi dari lingkungan ini.
- Presence dan deduplikasi event Node masih per-process; multi-instance perlu Socket.IO Redis adapter/shared presence. Outbox bersifat at-least-once dan Pub/Sub ephemeral; client wajib resync melalui REST sesudah reconnect. Rincian ada di `docs/20-milestone-5-realtime-websocket.md`.
- Perubahan belum di-stage/commit. `.env` dan `node_modules` diabaikan Git; tidak ada frontend atau Milestone 6.

### Verifikasi Redis nyata (lanjutan)

- Memurai pada `127.0.0.1:6379` memberikan Redis PING/PONG dari Python dan Node. E2E memakai channel Pub/Sub unik dan nama client subscriber unik; tidak menjalankan perintah penghapusan key.
- `node --test tests/realRedis.integration.test.js` dengan opt-in berhasil: **1 passed**. Event berasal dari booking yang benar-benar dibuat lewat `BookingService` dan dikonfirmasi melalui `PaymentService` di `cafeseat_test`; perubahan booking/payment/outbox committed bersama.
- Rollback sebelum commit tidak membuat event terlihat publisher. Koneksi Redis yang sengaja gagal membuat retry persisted tanpa `published_at`; retry kemudian terkirim ke Memurai. Dua Socket.IO client cabang yang sama menerima event, client cabang lain tidak. Duplicate envelope diabaikan.
- Subscriber Node milik test diputus secara spesifik memakai Redis client id, tersambung dan subscribe kembali; event booking committed berikutnya diterima. Test juga memeriksa snapshot availability REST setelah reconnect, presence koneksi/user unik, serta heartbeat 5 detik.
- Suite akhir: backend **45 passed**; Node normal suite **3 passed, 1 skipped** karena real Redis E2E opt-in; skenario opt-in sendiri **1 passed**; `pip check` bersih. `npm audit --omit=dev` tetap tidak dapat menghubungi registry, jadi advisory status belum terverifikasi.
- Test E2E menambahkan baris data dengan namespace unik di `cafeseat_test` dan tidak menghapus data Redis. Tidak ada staging, commit, push, merge atau perubahan branch.
