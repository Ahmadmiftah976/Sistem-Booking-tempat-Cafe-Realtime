# 06 — Kontrak REST API

## 1. Konvensi

| Elemen | Konvensi |
|---|---|
| Base URL lokal | `http://localhost:8000` |
| Prefix | `/api/v1` |
| Format | JSON |
| Autentikasi | Bearer access token untuk endpoint terlindungi. |
| ID | UUID |
| Timestamp | ISO 8601 dengan zona waktu jelas. |
| Validasi | Pydantic request/response schemas. |
| Error | JSON konsisten dengan `code`, `message`, `details`. |
| Dokumentasi | Swagger `/docs`, OpenAPI `/openapi.json`. |

Backend harus memuat data dan menyimpan perubahan melalui repository/database. Jangan percaya harga, kapasitas, branch ID, status atau payment outcome yang dikirim frontend tanpa validasi server.

## 2. Endpoint publik

| Method | Endpoint | Fungsi |
|---|---|---|
| GET | `/api/v1/organizations` | Daftar organisasi/kafe. |
| GET | `/api/v1/organizations/{id}` | Detail organisasi. |
| GET | `/api/v1/branches` | Daftar cabang; filter organisasi/lokasi bila tersedia. |
| GET | `/api/v1/branches/{branch_id}` | Detail cabang. |
| GET | `/api/v1/branches/{branch_id}/tables` | Daftar meja dan kapasitas. |
| GET | `/api/v1/branches/{branch_id}/availability` | Availability berdasarkan `start_at`, `end_at`, `guest_count`. |
| GET | `/api/v1/branches/{branch_id}/menus` | Daftar menu cabang. |

## 3. Endpoint pelanggan dan booking

| Method | Endpoint | Fungsi |
|---|---|---|
| POST | `/api/v1/auth/register` | Registrasi. |
| POST | `/api/v1/auth/login` | Login. |
| POST | `/api/v1/auth/logout` | Revoke bearer session aktif. |
| GET | `/api/v1/me` | Profil pengguna aktif. |
| GET | `/api/v1/me/permissions` | Scope branch membership dan organisasi milik pengguna aktif. |
| PATCH | `/api/v1/me` | Memperbarui nama profil sendiri. |
| POST | `/api/v1/bookings` | Membuat booking `PENDING_PAYMENT` dan item menu. |
| GET | `/api/v1/bookings/{booking_id}` | Detail booking milik pengguna/role berwenang. |
| GET | `/api/v1/me/bookings` | Riwayat booking pelanggan. |
| POST | `/api/v1/bookings/{booking_id}/payment-sessions` | Membuat payment session dan deadline. |
| GET | `/api/v1/payments/{payment_id}` | Status payment. |
| POST | `/api/v1/payments/{payment_id}/simulate` | Simulasi hasil payment; demo only. |
| POST | `/api/v1/bookings/{booking_id}/cancel` | Membatalkan booking sesuai kebijakan. |
| POST | `/api/v1/bookings/{booking_id}/reviews` | Ulasan setelah booking selesai. |

## 4. Endpoint staff, admin dan pemilik

| Method | Endpoint | Fungsi |
|---|---|---|
| POST | `/api/v1/bookings/{id}/check-in` | Check-in oleh staff cabang. |
| POST | `/api/v1/bookings/{id}/check-out` | Checkout oleh staff cabang. |
| PATCH | `/api/v1/tables/{id}/operational-status` | Mengubah `ACTIVE`/`CLEANING`/`MAINTENANCE`. |
| POST | `/api/v1/branches` | Membuat cabang oleh pemilik. |
| PUT | `/api/v1/branches/{id}` | Memperbarui cabang. |
| DELETE | `/api/v1/branches/{id}` | Menonaktifkan/menghapus cabang sesuai aturan. |
| POST/GET | `/api/v1/branches/{id}/tables` | Membuat/melihat meja. |
| PUT/DELETE | `/api/v1/tables/{id}` | Memperbarui/menghapus meja. |
| POST/GET | `/api/v1/branches/{id}/menus` | Membuat/melihat menu. |
| PUT/DELETE | `/api/v1/menus/{id}` | Memperbarui/menghapus menu. |
| GET | `/api/v1/reports/branches/{id}` | Laporan satu cabang; menerima `local_date` atau timezone-aware `start_at`/`end_at`. Response period `local_date` adalah tanggal ISO atau null. |
| GET | `/api/v1/reports/organizations/{id}` | Laporan agregat cabang aktif milik organisasi; menerima filter periode yang sama. Response period `local_date` adalah tanggal ISO atau null. |
| POST | `/api/v1/bookings/{id}/check-in` | Staff/admin cabang atau owner mengubah CONFIRMED menjadi CHECKED_IN. |
| POST | `/api/v1/bookings/{id}/check-out` | Staff/admin cabang atau owner mengubah CHECKED_IN menjadi COMPLETED dan meja menjadi CLEANING. |
| POST | `/api/v1/tables/{id}/cleaning-complete` | Staff/admin cabang atau owner mengubah CLEANING menjadi ACTIVE. |
| POST | `/api/v1/realtime/ticket` | Mengeluarkan tiket Socket.IO 60 detik, sekali pakai, untuk branch terotorisasi. |
| POST | `/api/v1/realtime/ticket/consume` | Internal WebSocket server saja; memerlukan `X-Realtime-Consumer-Secret` dan menukar tiket satu kali. |
| GET | `/api/v1/audit-logs` | Audit log untuk admin berwenang. |
| POST | `/api/v1/reviews/{id}/evaluate` | Evaluasi ulasan dengan AI Evaluator simulasi. |

Endpoint tambahan boleh ditambahkan untuk memenuhi kebutuhan teknis, tetapi perubahan harus didokumentasikan dan dites.

### Endpoint tersedia setelah Milestone 4

| Method | Path | Akses dan perilaku |
|---|---|---|
| GET | `/health/live` | Liveness process API. |
| GET | `/health/ready` | Readiness PostgreSQL melalui `SELECT 1`; 503 jika database tidak tersedia. |
| GET | `/api/v1/branches/{branch_id}/availability` | Publik; membutuhkan `start_at`, `end_at` berzona waktu dan `guest_count`. Hanya meja aktif/operasional tanpa booking confirmed/checked-in yang overlap. |
| POST | `/api/v1/bookings` | Bearer token; membuat booking pending, item snapshot harga, dan sesi simulasi payment. |
| GET | `/api/v1/bookings/{booking_id}` | Pemilik booking, owner organization, atau staff/admin branch yang terdaftar. |
| GET | `/api/v1/me/bookings` | Booking milik pengguna terautentikasi. |
| GET | `/api/v1/branches/{branch_id}/bookings` | Owner organization atau membership STAFF/BRANCH_ADMIN cabang tersebut. |
| POST | `/api/v1/bookings/{booking_id}/payment-sessions` | Pemilik booking. Mengembalikan sesi PENDING yang sama bila masih aktif; membuat attempt baru setelah FAILED. |
| GET | `/api/v1/payments/{payment_id}` | Pemilik booking; juga memicu pemeriksaan expiry untuk payment yang diambil. |
| POST | `/api/v1/payments/{payment_id}/simulate` | Pemilik booking, hanya jika `APP_ENV` development/demo/test. Request hanya menerima `outcome` SUCCESS atau FAILED; nominal tidak diterima dari klien. Pengulangan untuk payment terminal mengembalikan hasil terminal yang sama. |

Respons detail booking memuat `id`, `booking_code`, `customer_id`, `branch_id`, `table_id`, `guest_count`, rentang waktu ISO 8601, status, minimum dan total quantity menu, total uang `Decimal`, item harga snapshot, payment terakhir, dan `created_at`. Payment response memuat `id`, `booking_id`, `amount`, `attempt_number`, `method`, `status`, `deadline_at`, `paid_at`, dan `transaction_reference`; tidak memuat credential.

Status bisnis: booking dibuat `PENDING_PAYMENT`; payment `PENDING`. Jika simulasi FAILED, booking tetap pending dan meja tetap tersedia. Jika deadline lewat, keduanya menjadi EXPIRED. Simulasi sukses mengunci baris meja, memeriksa ulang cabang/katalog/kapasitas/deadline/overlap, lalu mengubah payment menjadi SUCCESS dan booking menjadi CONFIRMED dalam satu transaksi serta menyimpan event outbox. Slot konflik menghasilkan payment dan booking REJECTED. HTTP 409 digunakan untuk konflik/expiry.

Worker expiry dijalankan satu kali per pemanggilan (dijadwalkan eksternal): `python backend/scripts/expire_payments.py --batch-size 100`. Pemanggilan berulang aman.

### Endpoints Phase 3C

`GET /api/v1/me/permissions` hanya mengembalikan role membership STAFF/BRANCH_ADMIN milik caller, branch yang dimiliki organisasi caller, dan organisasi yang dimiliki caller. Branch report membatasi STAFF; BRANCH_ADMIN dan OWNER dapat melihatnya. Organization report menggunakan `organizations.owner_id` dan hanya mengagregasi branch aktif organisasi tersebut.

Branch report menerima `start_at` dan `end_at` ISO 8601 berzona waktu (opsional), menghitung booking/payment attempts berdasarkan `booking.start_at` dalam periode, dan mengembalikan snapshot status meja saat response dibuat. Nilai payment adalah simulasi. Organization report menjumlahkan hasil per branch yang dimiliki owner. Check-in, checkout, cleaning completion, dan perubahan table/menu menulis event transactional outbox dalam transaksi data yang sama.

Socket.IO ticket dibuat BFF-to-FastAPI dari HttpOnly session. Ticket berumur 60 detik, branch-scoped dan one-use. FastAPI hanya mengembalikan token session ke Socket.IO server yang memegang `WS_TICKET_CONSUMER_SECRET` yang cocok dengan `REALTIME_TICKET_CONSUMER_SECRET`; browser tidak menerima bearer session. Ticket store process-local, sehingga API perlu satu worker untuk deployment lokal saat ini; desain multi-worker perlu shared one-use store sebelum horizontal scaling.

### Endpoint yang belum tersedia

- Authentication dan CRUD master data telah tersedia melalui route Milestone 3.
- Cancellation, review, dan AI review evaluation belum termasuk Phase 3C.

`/api/v1/auth/register`, `/api/v1/auth/login`, `/api/v1/auth/logout`, `/api/v1/me` (GET/PATCH), `/api/v1/organizations` (GET/POST) dan `/api/v1/organizations/{organization_id}` (GET/PATCH/DELETE), `/api/v1/branches` (GET/POST) dan `/api/v1/branches/{branch_id}` (GET/PUT/DELETE), membership branch (GET/PUT/DELETE), tabel branch (GET/POST) dan `/api/v1/tables/{table_id}` (GET/PUT/DELETE/status PATCH), menu branch (GET/POST) dan `/api/v1/menus/{menu_id}` (GET/PUT/DELETE). Organization, branch, table, dan menu delete adalah deactivation/soft delete.

## 5. Contoh request membuat booking

```http
POST /api/v1/bookings
Authorization: Bearer <access_token>
Content-Type: application/json
```

```json
{
  "branch_id": "0d4a0000-0000-0000-0000-000000000001",
  "table_id": "1b350000-0000-0000-0000-000000000001",
  "guest_count": 2,
  "start_at": "2026-12-18T10:00:00+08:00",
  "end_at": "2026-12-18T12:00:00+08:00",
  "items": [
    {"menu_item_id": "a1100000-0000-0000-0000-000000000001", "quantity": 1},
    {"menu_item_id": "b2200000-0000-0000-0000-000000000001", "quantity": 1}
  ]
}
```

Backend mengambil harga menu dari database. Jika kapasitas meja 4, minimum menu 2 unit; contoh request di atas memenuhi minimum.

## 6. Contoh response pembuatan booking

```http
HTTP/1.1 201 Created
```

```json
{
  "booking_id": "8ca10000-0000-0000-0000-000000000001",
  "booking_code": "CS-2026-000123",
  "status": "PENDING_PAYMENT",
  "minimum_menu": 2,
  "total_menu_quantity": 2,
  "payment": {
    "payment_id": "f9190000-0000-0000-0000-000000000001",
    "status": "PENDING",
    "deadline_at": "2026-12-18T10:05:00+08:00"
  },
  "table_locked": false
}
```

Contoh di atas menunjukkan hasil rancangan. ID, booking code, dan waktu harus dibuat oleh aplikasi saat berjalan.

## 7. Contoh response validasi gagal

```http
HTTP/1.1 422 Unprocessable Entity
```

```json
{
  "code": "MINIMUM_MENU_NOT_MET",
  "message": "Jumlah menu belum memenuhi minimum untuk meja ini.",
  "details": {
    "table_capacity": 4,
    "minimum_menu": 2,
    "selected_menu_quantity": 1
  }
}
```

## 8. Status HTTP

| Status | Penggunaan |
|---|---|
| 200 | GET atau tindakan berhasil. |
| 201 | Booking, cabang, meja, menu atau payment session berhasil dibuat. |
| 204 | Penghapusan berhasil tanpa response body. |
| 400 | Format permintaan tidak sesuai kontrak endpoint. |
| 401 | Token tidak ada/tidak valid. |
| 403 | Pengguna tidak memiliki izin. |
| 404 | Data tidak ditemukan. |
| 409 | Konflik availability, state booking, atau idempotency. |
| 422 | Field atau aturan bisnis tidak valid. |
| 429 | Rate limit terlampaui. |
| 500 | Kesalahan internal tak terduga. |

## 9. Validasi wajib

- `guest_count` integer positif.
- `start_at` dan `end_at` timestamp valid; `start_at < end_at`.
- `items` tidak kosong.
- `quantity` tiap item integer positif.
- Booking branch harus cocok dengan branch meja dan seluruh menu.
- Minimum menu dan kapasitas diperiksa oleh business logic setelah schema validation.
- Harga dihitung di backend dari database dan disimpan sebagai snapshot.
- Simulated payment hanya untuk pemilik booking/aktor demo yang berwenang.
- Endpoint simulasi menerapkan idempotensi berbasis state pada resource payment: setelah payment terminal, request ulang mengembalikan hasil terminal tanpa mengulang efek bisnis.

## 10. Catatan kontrak

Daftar endpoint adalah desain awal. OpenAPI `/openapi.json` dan README harus diperbarui sesuai implementasi aktual. Jangan mengklaim kontrak final sebelum skema Pydantic, route, response dan pengujian sinkron.

## 11. Endpoint otorisasi realtime

- `GET /api/v1/realtime/session`: memvalidasi bearer session existing dan mengembalikan `user_id`, tanpa mengembalikan token.
- `POST /api/v1/realtime/authorize-branch`: body `{ "branch_id": "<uuid>" }`; memvalidasi branch aktif dan mengembalikan `user_id`, `branch_id`, serta scope `PUBLIC`, `STAFF`, `BRANCH_ADMIN`, atau `OWNER`.
- Keduanya membutuhkan `Authorization: Bearer ...`. Endpoint kedua memberi scope publik bagi pengguna terautentikasi tanpa membership; event yang dipublikasikan tetap berisi data availability terbatas.

Lihat event envelope dan alur client di [`docs/20-milestone-5-realtime-websocket.md`](20-milestone-5-realtime-websocket.md).
