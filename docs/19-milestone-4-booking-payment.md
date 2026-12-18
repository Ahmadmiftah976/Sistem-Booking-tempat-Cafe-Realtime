# Milestone 4 — Booking & Payment Engine

Dokumen ini mencatat implementasi backend booking/payment. UI booking/countdown, dashboard, check-in/out, payment gateway, WebSocket server, dan outbox publisher tidak termasuk milestone ini.

## Desain yang diimplementasikan

- Backend tetap synchronous FastAPI + SQLAlchemy 2.x/PostgreSQL. Route menerjemahkan request dan authorization, service mengorkestrasi aturan/transaksi, repository mengakses ORM.
- Availability hanya menganggap meja aktif dengan status operasional `ACTIVE`; hanya booking `CONFIRMED` dan `CHECKED_IN` yang memblokir slot. Rentang memakai semantik setengah terbuka: `existing.start < requested.end AND existing.end > requested.start`.
- Booking harus dimulai di masa depan, memakai timestamp berzona waktu, memiliki guest count positif yang tidak melebihi kapasitas, dan seluruh menu harus tersedia di cabang booking. Total quantity harus memenuhi `ceil(capacity / 2)`; duplikasi menu dijumlahkan. Harga diambil backend dan disimpan sebagai snapshot `NUMERIC`.
- Booking dan payment awal `PENDING` dibuat atomik. Booking pending tidak memblokir meja. Payment simulation menerima hanya outcome `SUCCESS` atau `FAILED`, tidak menerima amount dari client, dan hanya tersedia untuk APP_ENV development/demo/test.
- Sesi aktif yang diminta ulang mengembalikan payment PENDING yang sama (HTTP 200). Attempt baru dibuat setelah FAILED (HTTP 201), dengan nomor urut `attempt_number` yang stabil. Batas attempt opsional `PAYMENT_MAX_ATTEMPTS`; tidak dibatasi jika unset. Constraint PostgreSQL memastikan attempt number unik dan paling banyak satu payment PENDING untuk booking yang sama.
- Konfirmasi mengunci payment, booking, lalu baris meja dengan `FOR UPDATE`, memeriksa ulang deadline/status/katalog/cabang/kapasitas/minimum/overlap, dan menyimpan payment + booking + outbox dalam transaksi yang sama. Request ulang pada payment terminal tidak mengulangi efek bisnis. Konflik slot membuat keduanya REJECTED.
- Expiry menggunakan `payments.deadline_at` dan waktu UTC server. Endpoint pembacaan serta worker dapat mengeksekusi expiry; worker command memproses satu batch dengan `SKIP LOCKED`, sehingga pemanggilan ulang/worker paralel aman. FAILED yang deadline-nya sudah lewat membuat booking EXPIRED, sementara histori payment tetap FAILED.

## API

Endpoint aktual tercatat di [`06-api-contract.md`](06-api-contract.md) dan di Swagger `/docs`. Ringkasan:

- `GET /api/v1/branches/{branch_id}/availability`
- `POST /api/v1/bookings`, `GET /api/v1/bookings/{booking_id}`, `GET /api/v1/me/bookings`
- `GET /api/v1/branches/{branch_id}/bookings`
- `POST /api/v1/bookings/{booking_id}/payment-sessions`
- `GET /api/v1/payments/{payment_id}`, `POST /api/v1/payments/{payment_id}/simulate`

Detail booking hanya dapat dilihat pelanggan pemilik, owner organisasi, atau STAFF/BRANCH_ADMIN dengan membership cabang. Payment hanya dapat diakses pemilik booking. Pelanggan lain menerima 404 untuk mencegah enumerasi ID.

## Migration dan expiry worker

Migration `b4c7e82d1f03` mengikuti `f3a9c120b641` dan menambahkan unique constraint transaction reference, index payment `(status, deadline_at)`, serta partial unique index satu payment PENDING per booking. Migration `c91d3a6e4b20` menambahkan `payments.attempt_number` dengan backfill, exclusion constraint PostgreSQL pada rentang meja untuk status CONFIRMED/CHECKED_IN, dan extension `btree_gist`. Tidak ada tabel baru; extension tersebut diperlukan database. Kedua migration diterapkan dengan Alembic pada `cafeseat_dev`.

```powershell
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini check
.\.venv\Scripts\python.exe backend/scripts/expire_payments.py --batch-size 100
```

Scheduler eksternal harus memanggil expiry command secara berkala; command tidak daemon dan tidak melakukan loop sendiri.

Tanpa worker terjadwal, deadline tetap diperiksa saat payment/booking dibaca atau simulasi dijalankan, tetapi booking tanpa traffic tidak otomatis berubah status setelah deadline. Payment itu tetap tidak mengunci meja karena hanya `CONFIRMED`/`CHECKED_IN` menjadi blocker; konsekuensinya status dan laporan expired tertunda, serta row pending tetap berada di database.

Untuk pengembangan Windows, rekomendasi operasional adalah Windows Task Scheduler dengan trigger berulang setiap 1 menit, program `.venv\\Scripts\\python.exe`, argumen `backend/scripts/expire_payments.py --batch-size 100`, dan `Start in` di root repository. Atur task agar tidak memulai instance baru bila proses sebelumnya masih berjalan. Jangan membuat task otomatis dalam milestone ini.

Untuk deployment, gunakan scheduled job/CronJob atau dedicated worker yang menjalankan command berulang, memonitor exit code dan jumlah item kandidat/expired. Mulai dengan satu scheduler/worker per environment. Database lock `SKIP LOCKED` dan transisi idempotent menjaga keamanan bila worker berimpit atau lebih dari satu, tetapi scheduler duplikat dapat membuat batch saling melewati kandidat yang sedang terkunci; koordinasikan jumlah worker dan pantau batch berikutnya.

`PAYMENT_MAX_ATTEMPTS` saat ini `None` jika tidak dikonfigurasi, sehingga jumlah attempt tidak dibatasi. Rekomendasi review adalah mengatur nilai `3` (total attempt, termasuk yang pertama) pada environment demo untuk membatasi abuse/pertumbuhan data. Ini rekomendasi, bukan perubahan default atau business rule; persetujuan produk masih diperlukan. Payment `SUCCESS` tidak dapat di-retry; attempt `FAILED` dapat di-retry sampai batas (jika ada) dan sebelum deadline attempt terakhir; payment `EXPIRED` menutup booking dan tidak dapat di-retry.

Durasi payment tetap satu setting global `PAYMENT_SESSION_DURATION_MINUTES` (default 5 menit). Belum ditemukan kebutuhan kuat untuk override per cabang. Pertahankan desain global untuk MVP dan putuskan konfigurasi granular hanya jika variasi operasional cabang dibuktikan.

## Pengujian

Semua integration test berjalan hanya terhadap `cafeseat_test`. Fixture memastikan nama database tepat, menerapkan seluruh migration Alembic, lalu membuat dan membersihkan schema test tersebut. Test tidak menulis ke `cafeseat_dev`.

Test Milestone 4 mencakup request/schema tidak valid, minimum quantity dan kapasitas, cabang/katalog, snapshot harga, availability, authorization/IDOR, expiry/retry, idempotensi, amount tampering, DB unique/exclusion constraints, foreign keys/status melalui regresi yang sudah ada, serta dua skenario konkurensi PostgreSQL dengan koneksi independen: konfirmasi slot bertabrakan dan dua worker expiry sekaligus.

### Hasil aktual (19 Desember 2026)

- `pytest -q --tb=short`: **39 passed** pada `cafeseat_test`, termasuk 21 test regression dari Milestone 1–3, 8 unit test aturan, 7 API/integrity test Milestone 4, dan 3 test concurrency/expiry. Dua test concurrency menggunakan koneksi/session PostgreSQL independen; test DB juga membuktikan exclusion constraint menolak overlap secara langsung.
- `alembic upgrade head` pada development berhasil dari `f3a9c120b641` melalui `b4c7e82d1f03` ke `c91d3a6e4b20`. `alembic current` menunjukkan head dan `alembic check` melaporkan tidak ada operasi upgrade tambahan.
- Inspeksi read-only `cafeseat_dev`: 13 tabel aplikasi (tidak bertambah), kedua index payment, unique transaction reference, dan exclusion constraint tersedia.
- Uvicorn dijalankan sementara pada loopback port 8871 setelah migration akhir. Request HTTP nyata: `/health/live` 200 (`status=ok`, `environment=development`), `/health/ready` 200 (`database=ready`), `/docs` 200; OpenAPI memuat 25 path, termasuk 8 endpoint booking/payment.
- Test fixture memverifikasi `current_database() == cafeseat_test`, membangun schema dari seluruh migration Alembic, dan membersihkan hanya database test. Tidak ada operasi tulis test ke development.
- `git diff --check` dan `git diff --cached --check` lulus. Warning yang tersisa hanya peringatan Git bahwa beberapa file LF akan dinormalisasi menjadi CRLF pada checkout berikutnya.
