# Fondasi Database CafeSeat

Dokumen ini mencatat setup database aktual untuk milestone database. Struktur tabel mengikuti ERD di `docs/05-data-model-and-erd.md`; aturan booking tetap berada di service backend.

## Konfigurasi

- Backend memakai synchronous SQLAlchemy 2.x dan driver `psycopg` sinkron, sesuai dependency dan pola FastAPI saat ini.
- `DATABASE_URL` dibaca dari `.env` melalui `pydantic-settings`; tipe `SecretStr` mencegah URL/kredensial muncul dalam representasi settings.
- `DATABASE_TEST_URL` bersifat opsional. Jika diatur, database yang dituju harus bernama tepat `cafeseat_test`. Jika tidak diatur, URL test hanya diturunkan dari `DATABASE_URL` yang menunjuk tepat ke `cafeseat_dev`.
- Engine menggunakan `pool_pre_ping`; dependency `get_session` membuka dan menutup SQLAlchemy session per request.
- `GET /health/ready` menjalankan `SELECT 1`, mengembalikan 200 bila database siap, dan 503 bila koneksi gagal. Response tidak memuat DSN atau detail driver.

## Model dan integritas

Schema awal berisi 12 tabel (`organizations`, `branches`, `users`, `branch_memberships`, `cafe_tables`, `menu_items`, `bookings`, `booking_items`, `payments`, `audit_logs`, `customer_reviews`, dan `realtime_outbox`). Milestone 3 menambahkan `auth_sessions`, menjadi 13 tabel.

Semua tabel menggunakan UUID primary key dan `created_at` timezone-aware. Uang disimpan sebagai `NUMERIC(12,2)`. Schema mencakup primary/foreign keys, uniqueness, checks untuk status dan rentang/nilai, serta index yang mendukung query availability, cabang-menu, dan pending outbox. `Booking.review` adalah relasi satu-ke-satu melalui unique `booking_id`; `Booking.payments` adalah satu-ke-banyak.

Untuk memperkuat isolasi cabang, booking memiliki foreign key gabungan `(table_id, branch_id)` ke cafe table. Karena model ERD `booking_items` tidak membawa `branch_id`, kecocokan cabang menu harus dijamin oleh service booking yang belum termasuk milestone ini.

## Migration

Alembic ada pada `backend/alembic.ini`; `env.py` mengambil URL dari settings, bukan dari file config plaintext.

```powershell
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini current
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini check
```

Revision awal membangun 12 tabel. Revision berikutnya menyelaraskan index menu gabungan dengan rancangan query. Revision `f3a9c120b641` menambah session dan ownership/deactivation fields untuk authentication dan master data. Revision `b4c7e82d1f03` menambahkan unique transaction reference, partial unique satu payment pending per booking, dan index status/deadline. Revision `c91d3a6e4b20` menambahkan `payments.attempt_number` (dengan backfill), mengaktifkan `btree_gist`, dan menambahkan exclusion constraint anti-overlap untuk booking confirmed/checked-in. Migration diuji melalui database test dari riwayat Alembic penuh dan diterapkan pada `cafeseat_dev`; tidak ada tabel yang dibuat manual.

## Database development dan seed

`DATABASE_URL` harus menuju database development `cafeseat_dev` sebelum migration atau seeder dijalankan.

```powershell
.\.venv\Scripts\python.exe backend/scripts/seed_demo_data.py
```

Seeder memakai UUID stabil dan pemeriksaan record sebelum insert. Ia menghasilkan dua organization, tiga branch, lima user, lima membership, sembilan meja dan sembilan menu. Seed user menyimpan hash PBKDF2 untuk secret acak yang tidak disimpan; tidak ada password demo dan akun tersebut tidak dapat login.

## Integration tests

Buat database terpisah sekali:

```powershell
.\.venv\Scripts\python.exe backend/scripts/create_test_database.py
```

Script memeriksa lalu membuat `cafeseat_test` hanya jika belum ada; ia tidak pernah menghapus database. Integration fixture menolak target selain `cafeseat_test`, memverifikasi `current_database()`, lalu membuat dan membersihkan tabel hanya di database test. Jalankan seluruh suite dengan:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Tes mencakup koneksi, pembuatan model/relasi, foreign key cabang, unique dan check constraint, CRUD, composite foreign key meja-cabang, seed idempotent, readiness API, booking/payment, serta transaksi concurrency nyata pada PostgreSQL. Tidak ada test yang menggunakan database development untuk operasi tulis.
