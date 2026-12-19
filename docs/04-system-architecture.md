# 04 — Arsitektur Sistem

## 1. Stack yang direkomendasikan

| Komponen | Teknologi | Tanggung jawab |
|---|---|---|
| Frontend | JavaScript / Next.js | Halaman pelanggan, dashboard, CSR/SSR, countdown, REST client dan WebSocket client. |
| Backend API | Python / FastAPI | Authentication, Pydantic validation, business rules, CRUD dan laporan. |
| Business Logic | Python services/classes | Booking, availability, payment simulation, check-in/out, evaluator dan retry/fallback. |
| Data Access | SQLAlchemy | Repository, query, transaction dan persistensi. |
| Database | PostgreSQL | Data permanen, relasi, constraint dan transaksi atomik. |
| WebSocket server | Node.js / Socket.IO | Room cabang, koneksi klien, broadcast event dan server push. |
| Message broker | Redis Pub/Sub (direkomendasikan) | Menghubungkan event backend dengan WebSocket server dan mendukung multi-instance. |
| Worker | Python worker/scheduler | Expiration pembayaran dan publikasi transactional outbox. |

## 2. Diagram arsitektur

```mermaid
flowchart TB
    subgraph Clients[Browser / Client]
      CUSTOMER[Pelanggan]
      STAFF[Staff / Admin]
      OWNER[Pemilik]
    end
    FE[Frontend JavaScript / Next.js]
    API[Backend API Python / FastAPI]
    subgraph Backend[Backend Layered Architecture]
      PRES[Presentation: routes, schemas, auth]
      BL[Business Logic: services and domain rules]
      DAL[Data Access: SQLAlchemy repositories]
    end
    DB[(PostgreSQL)]
    OUTBOX[(Transactional Outbox)]
    WORKER[Python Worker]
    REDIS[(Redis Pub/Sub)]
    WS[Node.js Socket.IO Server]
    CUSTOMER --> FE
    STAFF --> FE
    OWNER --> FE
    FE <-->|HTTPS / REST| API
    API --> PRES --> BL --> DAL --> DB
    BL --> OUTBOX
    WORKER --> OUTBOX
    WORKER --> REDIS
    REDIS --> WS
    FE <-->|WebSocket| WS
```

## 3. Pembagian tanggung jawab

### Frontend

- Menampilkan organisasi, cabang, meja, kapasitas, menu dan availability.
- Menyediakan form booking dan validasi UX awal.
- Menampilkan countdown berdasarkan `deadline_at` server.
- Mengirim pilihan simulasi payment ke backend; tidak mengubah status sendiri.
- Menampilkan detail dan riwayat booking.
- Menyediakan dashboard sesuai role.
- Bergabung ke room WebSocket cabang setelah autentikasi/otorisasi.
- Menangani loading, error, disconnect dan reconnect.

### Backend API / Presentation

- Menerima REST request dan mengembalikan response.
- Memvalidasi tipe, format, batas field dengan Pydantic.
- Mengautentikasi pengguna dan memeriksa izin role serta cabang.
- Memetakan hasil service menjadi HTTP status/JSON.
- Menangkap domain exception dan mengubahnya menjadi error response.

### Business Logic

- Menjalankan BR-01 s.d. BR-12.
- Menghitung minimum menu.
- Memeriksa availability dan konflik slot.
- Membuat booking dan payment session.
- Mengendalikan transisi payment/booking.
- Mengonfirmasi pembayaran secara atomik.
- Memproses check-in, checkout dan cleaning.
- Memanggil evaluator melalui interface.
- Mengatur retry/fallback untuk layanan pendukung.

### Data Access

- Menyimpan dan mengambil entity melalui SQLAlchemy.
- Menjalankan query ketersediaan.
- Menjalankan transaksi database dan locking.
- Mengelola migration melalui Alembic.
- Memisahkan query/persistensi dari aturan bisnis.

### WebSocket server

- Menangani koneksi dan disconnect client.
- Menghitung koneksi aktif.
- Memvalidasi token dan akses room cabang.
- Mengirim event ke room yang berhak.
- Mengirim server heartbeat setiap 5 detik.

### Worker

- Menandai payment session yang melewati deadline sebagai expired jika booking masih pending.
- Membaca event outbox yang belum dipublikasikan.
- Publish event ke Redis atau kanal internal yang dipilih.
- Menandai event published dan mengelola retry publikasi.

## 4. Alur komunikasi booking

1. Frontend mengirim request booking ke FastAPI melalui HTTPS/REST.
2. Presentation memvalidasi request dengan Pydantic.
3. `BookingService` memvalidasi kapasitas, minimum menu, cabang, menu aktif dan data jadwal.
4. Repository menyimpan booking dan item menu dalam transaksi PostgreSQL.
5. `PaymentService`/endpoint payment session membuat payment session dengan `deadline_at`.
6. Saat user mensimulasikan pembayaran, backend melakukan validasi deadline dan availability final dalam transaksi atomik.
7. Jika berhasil, booking/payment/outbox event disimpan dalam transaksi yang sama.
8. Worker membaca outbox yang belum dipublikasi dan mengirim event melalui Redis Pub/Sub jika Redis digunakan.
9. Node.js WebSocket server menyiarkan event ke klien pada room cabang terkait.

## 5. Layered architecture

```text
backend/
├── presentation/
│   ├── routes/
│   └── handlers.py
├── business_logic/
│   ├── booking_service.py
│   ├── availability_service.py
│   ├── payment_service.py
│   ├── review_service.py
│   └── exceptions.py
├── data_access/
│   ├── repositories/
│   └── database.py
├── models/
├── schemas/
├── api/
├── audit_log/
├── ai_evaluator/
├── retry_fallback/
├── workers/
├── tests/
├── main.py
└── requirements.txt
```

Boleh menambah folder dan memecah modul sesuai kompleksitas, selama tanggung jawab tetap terpisah.

## 6. Domain exceptions yang disarankan

- `TableNotFoundError`
- `TableCapacityExceededError`
- `MinimumMenuNotMetError`
- `TableUnavailableError`
- `PaymentExpiredError`
- `BookingStateError`
- `BranchAccessDeniedError`
- `DuplicateBookingConflictError`
- `MenuUnavailableError`
- `InvalidBookingTimeError`

Presentation menangkap domain exception dan memberikan response informatif. Jangan membiarkan unhandled exception menghentikan aplikasi atau membocorkan stack trace.

## 7. Realtime architecture notes

Availability event disimpan dalam transactional outbox bersama perubahan booking. Outbox worker publish event setelah commit. Ini menghindari situasi database sudah berubah tetapi pesan realtime hilang karena proses publikasi gagal. Konsumen harus siap menerima event duplikat; gunakan `event_id` untuk deduplication.

Redis Pub/Sub direkomendasikan bila backend dan WebSocket berjalan sebagai proses/instance berbeda. Untuk satu instance lokal, adapter sederhana dapat dipakai selama tidak mengubah kontrak event dan dapat ditingkatkan kemudian.

### Implementasi Milestone 5

Implementasi aktual memisahkan FastAPI, PostgreSQL transactional outbox, Redis Pub/Sub dan Node.js Socket.IO. Backend menulis event pada transaksi domain; worker mem-publish event committed secara at-least-once. Socket.IO memvalidasi sesi ke FastAPI dan mengotorisasi setiap branch join. Presence berada di memori satu instance. Rincian dan keterbatasan deployment ada di [`docs/20-milestone-5-realtime-websocket.md`](20-milestone-5-realtime-websocket.md).
