# 03 — Aturan Bisnis, Status dan Invariants

Dokumen ini adalah sumber utama aturan bisnis CafeSeat. Perubahan implementasi booking, payment, availability, check-in, atau checkout harus mematuhi ketentuan di sini.

## 1. Aturan bisnis

| ID | Aturan | Validasi / konsekuensi |
|---|---|---|
| BR-01 | Booking harus sesuai kapasitas meja. | `guest_count > 0` dan `guest_count <= capacity`. |
| BR-02 | Minimum menu sekurang-kurangnya setengah kapasitas maksimum meja. | `minimum_menu = ceil(capacity / 2)`; jumlah dari total `quantity` seluruh booking items. |
| BR-03 | Booking sah hanya setelah pembayaran berhasil. | `PENDING_PAYMENT` tidak memblokir meja; `CONFIRMED` hanya dibuat backend setelah payment dan validasi berhasil. |
| BR-04 | Pembayaran memiliki batas waktu. | `payments.deadline_at` ditetapkan server; pembayaran setelah deadline menjadi `EXPIRED`. |
| BR-05 | Tidak boleh ada double booking. | Konfirmasi memakai transaksi DB, row lock dan pemeriksaan overlap. |
| BR-06 | Status reservasi dan okupansi dibedakan. | `Reserved` = confirmed belum check-in; `Occupied` = sedang digunakan. |
| BR-07 | Booking berada pada satu cabang dan satu meja. | `booking.branch_id` harus cocok dengan cabang meja dan menu. |
| BR-08 | Menu harus aktif dan tersedia pada cabang. | Menu tidak aktif atau dari cabang lain ditolak. |
| BR-09 | Waktu mulai harus sebelum waktu selesai. | `start_at < end_at`; durasi mengikuti konfigurasi yang disetujui. |
| BR-10 | Check-in hanya untuk booking terkonfirmasi. | `EXPIRED`, `CANCELLED`, `REJECTED`, `COMPLETED` tidak boleh check-in. |
| BR-11 | Pengelolaan cabang hanya oleh pengguna berwenang. | Cek role dan branch membership pada setiap endpoint operasional. |
| BR-12 | Pembayaran adalah simulasi, bukan transaksi uang sungguhan. | Fitur simulasi hanya pada environment demo dan harus diberi label. |

## 2. Minimum menu

Rumus:

```text
minimum_menu = ceil(table.capacity / 2)
selected_quantity = sum(item.quantity for item in booking.items)
valid = selected_quantity >= minimum_menu
```

Contoh:

| Kapasitas meja | Minimum unit menu | Contoh |
|---:|---:|---|
| 2 | 1 | 1 minuman |
| 3 | 2 | 2 minuman atau 1 makanan + 1 minuman |
| 4 | 2 | 2 kopi atau 1 kopi + 1 makanan |
| 5 | 3 | 2 minuman + 1 makanan |
| 6 | 3 | 3 unit menu |
| 8 | 4 | 4 unit menu |

Jumlah dihitung dari quantity, bukan jumlah jenis menu unik. Dua kopi dengan quantity 2 memenuhi dua unit menu. Dasar hitung adalah kapasitas maksimum meja, bukan `guest_count` aktual. Kapasitas ganjil memakai pembulatan ke atas.

## 3. Status booking

| Status | Makna | Mengunci slot? |
|---|---|---|
| `PENDING_PAYMENT` | Booking dibuat, menunggu pembayaran. | **Tidak.** |
| `CONFIRMED` | Payment berhasil dan slot dikonfirmasi. | Ya, untuk rentang waktu terkait. |
| `CHECKED_IN` | Pelanggan sudah check-in dan menggunakan meja. | Ya. |
| `COMPLETED` | Penggunaan meja selesai. | Tidak untuk slot yang sudah berakhir. |
| `EXPIRED` | Sesi pembayaran melewati deadline. | Tidak. |
| `CANCELLED` | Booking dibatalkan sesuai kebijakan. | Tidak setelah pembatalan berlaku. |
| `REJECTED` | Konfirmasi ditolak, misalnya konflik meja/jadwal. | Tidak. |

## 4. Status payment

| Status | Makna |
|---|---|
| `PENDING` | Menunggu aksi simulasi pembayaran. |
| `SUCCESS` | Simulasi sukses dan konfirmasi booking berhasil. |
| `FAILED` | Pengguna memilih simulasi gagal atau proses payment gagal. |
| `EXPIRED` | Deadline pembayaran terlewati. |
| `REJECTED` | Konfirmasi ditolak karena konflik atau aturan bisnis. |

Payment `SUCCESS` hanya boleh dicatat bila konfirmasi booking ikut sukses dalam transaksi yang sama. Tombol frontend tidak boleh mengubah status langsung.

## 5. Status operasional meja dan label availability

Status operasional persisten:

- `ACTIVE`: meja dapat digunakan jika slot bebas.
- `CLEANING`: meja belum siap digunakan.
- `MAINTENANCE`: meja sedang diperbaiki/tidak bisa dipesan.

Label monitoring adalah status turunan berdasarkan status operasional dan slot yang diminta:

| Label UI | Aturan |
|---|---|
| `Available` | Meja `ACTIVE` dan tidak ada booking confirmed/checked-in yang overlap pada slot. |
| `Reserved` | Ada booking `CONFIRMED` pada slot tersebut, belum check-in. |
| `Occupied` | Ada booking `CHECKED_IN`/meja sedang dipakai. |
| `Cleaning` | Status operasional meja `CLEANING`. |
| `Unavailable` | Meja `MAINTENANCE` atau nonaktif. |

Jangan menyimpan satu label availability permanen sebagai pengganti perhitungan slot. Satu meja dapat Available pada pukul 10.00 tetapi Reserved pada pukul 13.00.

## 6. Konflik waktu / overlap

Dua rentang waktu overlap jika:

```text
existing_start < requested_end
AND existing_end > requested_start
```

Booking yang memblokir availability adalah booking dengan status `CONFIRMED` atau `CHECKED_IN`, dan hanya jika rentang waktunya overlap. `PENDING_PAYMENT` tidak termasuk.

Query konseptual:

```sql
SELECT 1
FROM bookings
WHERE table_id = :table_id
  AND status IN ('CONFIRMED', 'CHECKED_IN')
  AND start_at < :requested_end
  AND end_at > :requested_start
LIMIT 1;
```

Jika query menemukan baris, meja tidak tersedia pada slot tersebut.

## 7. Pencegahan double booking

Konfirmasi payment dan booking harus dilaksanakan dalam satu transaksi database:

```sql
BEGIN;

SELECT *
FROM cafe_tables
WHERE id = :table_id
FOR UPDATE;

-- Validasi deadline server dan status operasional.
-- Cari booking CONFIRMED/CHECKED_IN yang overlap.
-- Jika tidak ada konflik:
--   payments.status = 'SUCCESS'
--   bookings.status = 'CONFIRMED'
-- Jika konflik:
--   payments.status = 'REJECTED'
--   bookings.status = 'REJECTED'
-- Simpan realtime_outbox event dalam transaksi yang sama.

COMMIT;
```

Row lock menserialisasi proses konfirmasi untuk meja yang sama. Pemeriksaan frontend hanya untuk UX, bukan perlindungan utama. Gunakan idempotency key agar request ulang tidak menggandakan efek. Exclusion constraint PostgreSQL pada rentang waktu dapat dipertimbangkan sebagai lapisan tambahan bila sudah didesain dan diuji.

## 8. State transition yang diizinkan

```mermaid
stateDiagram-v2
    [*] --> PENDING_PAYMENT
    PENDING_PAYMENT --> CONFIRMED: payment success + deadline valid + slot free
    PENDING_PAYMENT --> EXPIRED: payment deadline passed
    PENDING_PAYMENT --> REJECTED: slot conflict / validation failure at confirmation
    PENDING_PAYMENT --> CANCELLED: cancellation policy allows
    CONFIRMED --> CHECKED_IN: staff check-in
    CONFIRMED --> CANCELLED: cancellation policy allows
    CHECKED_IN --> COMPLETED: staff checkout
    EXPIRED --> [*]
    REJECTED --> [*]
    CANCELLED --> [*]
    COMPLETED --> [*]
```

Catatan:

- Pembatalan confirmed mengikuti kebijakan yang belum ditetapkan; jangan mengasumsikan refund karena tidak ada uang sungguhan.
- `FAILED` adalah status payment; implementasi Milestone 4 membiarkan booking tetap `PENDING_PAYMENT` sampai deadline. Attempt baru boleh dibuat setelah FAILED; hanya satu attempt PENDING per booking pada satu waktu.
- Payment success dan booking confirmed harus konsisten. Jangan meninggalkan payment success untuk booking yang ditolak tanpa keputusan kompensasi/void yang eksplisit.

## 9. Konfigurasi contoh

| Konfigurasi | Nilai contoh | Fungsi |
|---|---:|---|
| `PAYMENT_SESSION_DURATION_MINUTES` | 5 | Durasi sesi pembayaran simulasi; configurable melalui environment. |
| `DEFAULT_BOOKING_MINUTES` | 120 | Durasi kunjungan default; dapat disesuaikan. |
| `MIN_MENU_RATIO` | 0.5 | Proporsi minimum menu terhadap kapasitas. |
| `WEBSOCKET_PUSH_SECONDS` | 5 | Interval server push. |
| `MAX_RETRY` | 3 | Retry setelah percobaan awal. |
| `RETRY_BASE_DELAY_SECONDS` | 1 | Basis jeda exponential backoff. |

Angka di atas adalah default contoh rancangan, bukan nilai produksi yang telah divalidasi.
