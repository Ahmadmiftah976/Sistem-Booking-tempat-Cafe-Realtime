# 05 — Model Data, ERD dan Database

## 1. Database

Gunakan **PostgreSQL** sebagai relational database dan SQLAlchemy sebagai ORM. PostgreSQL dipilih karena mendukung ACID transactions, foreign key, constraints, indexes, row-level locking dan tipe data yang sesuai untuk sistem dengan permintaan booking bersamaan. Gunakan Alembic untuk migration.

Gunakan UUID sebagai primary key. Gunakan `NUMERIC/DECIMAL` untuk harga/uang, bukan float. API harus mengirim waktu ISO 8601 dengan zona waktu yang jelas; simpan dan bandingkan waktu dengan strategi timezone yang konsisten.

## 2. Entitas

| Tabel | Fungsi |
|---|---|
| `organizations` | Identitas pemilik/perusahaan kafe. |
| `auth_sessions` | Bearer session digest, expiry dan revocation. |
| `branches` | Lokasi cabang, alamat, timezone dan status aktif. |
| `users` | Akun pelanggan dan pengelola. |
| `branch_memberships` | Relasi user, cabang dan role. |
| `cafe_tables` | Kode meja, kapasitas dan status operasional. |
| `menu_items` | Menu, harga dan ketersediaan per cabang. |
| `bookings` | Pelanggan, cabang, meja, jadwal, guest count dan status. |
| `booking_items` | Item menu, quantity dan snapshot harga. |
| `payments` | Sesi/percobaan pembayaran, jumlah, status dan deadline. |
| `audit_logs` | Riwayat aktivitas dan request. |
| `customer_reviews` | Rating, komentar dan hasil evaluasi ulasan. |
| `realtime_outbox` | Event yang menunggu dipublikasikan ke WebSocket. |

## 3. ERD konseptual

```mermaid
erDiagram
    ORGANIZATIONS ||--o{ BRANCHES : owns
    USERS ||--o{ ORGANIZATIONS : owns
    USERS ||--o{ AUTH_SESSIONS : authenticates
    USERS ||--o{ BRANCH_MEMBERSHIPS : has
    BRANCHES ||--o{ BRANCH_MEMBERSHIPS : assigns
    BRANCHES ||--o{ CAFE_TABLES : has
    BRANCHES ||--o{ MENU_ITEMS : offers
    BRANCHES ||--o{ BOOKINGS : receives
    USERS ||--o{ BOOKINGS : creates
    CAFE_TABLES ||--o{ BOOKINGS : selected_for
    BOOKINGS ||--|{ BOOKING_ITEMS : contains
    MENU_ITEMS ||--o{ BOOKING_ITEMS : selected_as
    BOOKINGS ||--o{ PAYMENTS : attempts
    USERS ||--o{ CUSTOMER_REVIEWS : writes
    BOOKINGS ||--o| CUSTOMER_REVIEWS : receives
    USERS ||--o{ AUDIT_LOGS : performs
    BRANCHES ||--o{ REALTIME_OUTBOX : emits

    ORGANIZATIONS {
      uuid id PK
      uuid owner_id FK
      string name
      boolean is_active
      datetime created_at
    }
    BRANCHES {
      uuid id PK
      uuid organization_id FK
      string name
      string address
      string timezone
      boolean is_active
    }
    USERS {
      uuid id PK
      string name
      string email UK
      string password_hash
      datetime created_at
    }
    BRANCH_MEMBERSHIPS {
      uuid id PK
      uuid user_id FK
      uuid branch_id FK
      string role
    }
    CAFE_TABLES {
      uuid id PK
      uuid branch_id FK
      string table_code
      int capacity
      string operational_status
      boolean is_active
    }
    AUTH_SESSIONS {
      uuid id PK
      uuid user_id FK
      string token_digest UK
      datetime expires_at
      datetime revoked_at
      datetime created_at
    }
    MENU_ITEMS {
      uuid id PK
      uuid branch_id FK
      string name
      string description
      decimal price
      boolean is_available
    }
    BOOKINGS {
      uuid id PK
      string booking_code UK
      uuid customer_id FK
      uuid branch_id FK
      uuid table_id FK
      int guest_count
      datetime start_at
      datetime end_at
      string status
    }
    BOOKING_ITEMS {
      uuid id PK
      uuid booking_id FK
      uuid menu_item_id FK
      int quantity
      decimal unit_price
    }
    PAYMENTS {
      uuid id PK
      uuid booking_id FK
      decimal amount
      string method
      string status
      datetime paid_at
      datetime deadline_at
      string transaction_reference
    }
    AUDIT_LOGS {
      uuid id PK
      uuid user_id FK
      string ip_address
      string endpoint
      int status_code
      string action
      datetime created_at
    }
    CUSTOMER_REVIEWS {
      uuid id PK
      uuid user_id FK
      uuid booking_id FK
      int rating
      string comment
      string evaluation_grade
      float similarity_score
      string notes
    }
    REALTIME_OUTBOX {
      uuid id PK
      uuid branch_id FK
      string event_type
      json payload
      datetime created_at
      datetime published_at
      int retry_count
    }
```

## 4. Atribut dan constraint penting

| Tabel | Atribut inti | Constraint |
|---|---|---|
| `organizations` | `id`, `name`, `created_at` | PK `id`. |
| `branches` | `id`, `organization_id`, `name`, `address`, `timezone`, `is_active` | FK ke organizations. |
| `users` | `id`, `name`, `email`, `password_hash`, `created_at` | `email` UNIQUE. |
| `branch_memberships` | `id`, `user_id`, `branch_id`, `role` | FK ke users/branches; UNIQUE(`user_id`,`branch_id`) untuk satu membership/role utama per cabang. Jika multi-role diperlukan, desain constraint perlu disesuaikan. |
| `cafe_tables` | `id`, `branch_id`, `table_code`, `capacity`, `operational_status` | FK branch; UNIQUE(`branch_id`,`table_code`); `capacity > 0`. |
| `menu_items` | `id`, `branch_id`, `name`, `description`, `price`, `is_available` | FK branch; `price >= 0`. |
| `bookings` | `id`, `booking_code`, `customer_id`, `branch_id`, `table_id`, `guest_count`, `start_at`, `end_at`, `status` | FK user/branch/table; booking_code UNIQUE; guest_count > 0; start_at < end_at. |
| `booking_items` | `id`, `booking_id`, `menu_item_id`, `quantity`, `unit_price` | FK booking/menu; quantity > 0; unit_price >= 0. |
| `payments` | `id`, `booking_id`, `amount`, `method`, `status`, `paid_at`, `deadline_at`, `transaction_reference` | FK booking; amount >= 0; `deadline_at` adalah sumber kebenaran tenggat. |
| `audit_logs` | `id`, `user_id`, `ip_address`, `endpoint`, `status_code`, `action`, `created_at` | FK user nullable untuk request anonim; status_code integer. |
| `customer_reviews` | `id`, `user_id`, `booking_id`, `rating`, `comment`, `evaluation_grade`, `similarity_score`, `notes` | FK user/booking; rating 1–5; similarity 0–1; paling banyak satu review per booking. |
| `realtime_outbox` | `id`, `branch_id`, `event_type`, `payload`, `created_at`, `published_at`, `retry_count` | FK branch; event ID unik; published_at nullable. |

## 5. Relasi

- Organization 1:N Branch.
- User 1:N Organization sebagai owner (scope OWNER).
- User 1:N AuthSession; sesi berisi HMAC token digest, expiry dan waktu revokasi.
- Branch 1:N CafeTable.
- Branch 1:N MenuItem.
- User N:M Branch melalui BranchMembership.
- User 1:N Booking.
- CafeTable 1:N Booking pada slot yang berbeda.
- Booking 1:N BookingItem.
- MenuItem 1:N BookingItem.
- Booking 1:N Payment untuk riwayat percobaan/sesi; hanya satu alur pembayaran yang boleh mengonfirmasi booking.
- Booking 1:0..1 CustomerReview.
- Branch 1:N RealtimeOutbox.

## 6. Integritas data dan query

- Pastikan branch_id pada meja dan menu sama dengan branch_id booking.
- Pastikan item menu yang dipilih milik cabang booking dan tersedia.
- Simpan `unit_price` sebagai snapshot supaya perubahan harga tidak mengubah historis transaksi.
- Gunakan indeks pada `bookings(table_id, start_at, end_at, status)`, `bookings(branch_id, start_at)`, `menu_items(branch_id, is_available)` dan `realtime_outbox(published_at, created_at)`.
- Gunakan transaksi untuk membuat booking/items dan mengonfirmasi payment/booking.
- Pertimbangkan exclusion constraint PostgreSQL untuk range waktu terkonfirmasi sebagai proteksi tambahan jika model range sudah dirancang dan diuji.

## 7. Catatan deadline

Sumber deadline adalah `payments.deadline_at`. Beberapa deskripsi proses menyebut deadline pada alur booking, tetapi untuk menghindari duplikasi sumber waktu, jangan membuat dua field deadline yang bisa berbeda. Jika implementasi memilih menyimpan `payment_deadline_at` terdenormalisasi pada `bookings`, field tersebut hanya boleh menjadi cache dan tidak menjadi sumber kebenaran; pilihan default rancangan ini adalah menggunakan `payments.deadline_at`.

## 8. Query availability konseptual

```sql
SELECT 1
FROM bookings
WHERE table_id = :table_id
  AND status IN ('CONFIRMED', 'CHECKED_IN')
  AND start_at < :requested_end
  AND end_at > :requested_start
LIMIT 1;
```

Jika query menemukan baris, meja tidak tersedia untuk slot yang diminta. `PENDING_PAYMENT` tidak dimasukkan.

## 9. Implementasi SQLAlchemy CafeSeat

Implementasi milestone database berada di `backend/app/data_access/models/` dan mencakup seluruh 12 entitas awal dalam ERD. Milestone 3 menambah tabel `auth_sessions` (total 13), `organizations.owner_id`, `organizations.is_active`, dan `cafe_tables.is_active`; perubahan dilakukan lewat migration `f3a9c120b641`. Organization dimiliki satu user, sehingga akses OWNER dapat diverifikasi tanpa mengandalkan membership cabang. Migration mengisi owner existing dari membership OWNER; migration berhenti dengan error bila organisasi lama tidak punya owner yang dapat dipetakan.

Constraint database mencakup email dan booking code unik; satu membership per pasangan user/cabang; satu review per booking; kode meja unik per cabang; quantity, capacity, guest count, rating, harga, payment amount, rentang waktu, status terpilih, similarity score, dan retry count dibatasi dengan CHECK constraint. Index booking mengikuti query availability; menu memakai index gabungan `(branch_id, is_available)` dan outbox memakai `(published_at, created_at)`.

Booking memiliki composite foreign key `(table_id, branch_id)` ke meja agar booking tidak dapat memasangkan meja dengan cabang berbeda. ERD `booking_items` tidak mempunyai `branch_id`, sehingga database dapat memastikan menu terdaftar tetapi pemeriksaan bahwa menu dan booking berada di cabang sama harus dilakukan service saat membuat booking; kolom tambahan tidak ditambahkan diam-diam.

Relasi SQLAlchemy mencakup Organization–Branch, Branch–membership/table/menu/booking/outbox, User–membership/booking/audit/review, Booking–items/payments, MenuItem–booking items, dan Booking–CustomerReview satu-ke-satu. Definisi model tidak menjalankan aturan bisnis booking.

### Implementasi Booking & Payment Engine (Milestone 4)

Milestone 4 tidak menambahkan tabel baru. Migration `b4c7e82d1f03` menambahkan UNIQUE pada `payments.transaction_reference`, index `(status, deadline_at)` untuk worker, serta PostgreSQL partial unique index pada `payments.booking_id` untuk menjaga maksimal satu row berstatus `PENDING` per booking. Migration `c91d3a6e4b20` menambahkan `payments.attempt_number` unik per booking (di-backfill untuk histori yang ada), mengaktifkan extension PostgreSQL `btree_gist`, dan menambahkan exclusion constraint agar rentang booking pada meja yang sama tidak overlap ketika status `CONFIRMED` atau `CHECKED_IN`. Histori attempt tetap satu-ke-banyak; attempt baru dibuat setelah attempt sebelumnya FAILED. Booking dan payment sesi awal dibuat dalam satu transaksi.

Service melakukan verifikasi menu/cabang, kapasitas, availability, minimum quantity, dan harga snapshot. Konfirmasi mengunci payment, booking, lalu meja dengan `SELECT FOR UPDATE`, memeriksa overlap `CONFIRMED`/`CHECKED_IN`, dan menyimpan perubahan status dan `realtime_outbox` secara atomik. Exclusion constraint adalah pertahanan database terakhir jika ada penulis lain yang melewati service; kedua lapisan menggunakan rentang setengah terbuka `[start_at, end_at)`.
