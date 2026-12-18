# 02 — Proses Bisnis dan Alur Kerja

## 1. Proses saat ini (As-Is)

```mermaid
flowchart TD
    A[Pelanggan datang ke kafe] --> B[Mencari meja kosong]
    B --> C{Ada meja kosong?}
    C -- Ya --> D[Memilih meja dan memesan]
    D --> E[Selesai]
    C -- Tidak --> F[Mencari kafe/cabang lain]
    F --> G[Datang dan memeriksa ulang]
    G --> B
```

Masalah: pelanggan tidak mengetahui availability sebelum datang dan tidak memiliki data terpusat untuk membandingkan cabang alternatif.

## 2. Proses setelah CafeSeat (To-Be)

```mermaid
flowchart TD
    A[Masuk CafeSeat] --> B[Pilih organisasi dan cabang]
    B --> C[Lihat availability berdasarkan slot]
    C --> D[Pilih meja, jadwal dan guest count]
    D --> E{Guest count <= kapasitas?}
    E -- Tidak --> F[Tolak dan minta pilih meja lain]
    E -- Ya --> G[Pilih menu]
    G --> H{Total quantity >= ceil(capacity/2)?}
    H -- Tidak --> I[Minta tambah menu]
    I --> H
    H -- Ya --> J[Buat booking PENDING_PAYMENT]
    J --> K[Buat payment session dan deadline]
    K --> L[Meja tetap tidak dikunci]
    L --> M[Simulasikan pembayaran]
    M --> N{Sebelum deadline?}
    N -- Tidak --> O[Payment dan booking EXPIRED]
    N -- Ya --> P[Backend lock meja dan cek overlap]
    P --> Q{Slot masih tersedia?}
    Q -- Tidak --> R[Konfirmasi ditolak]
    Q -- Ya --> S[Payment SUCCESS dan booking CONFIRMED]
    S --> T[Commit DB + outbox event]
    T --> U[Publish ke room WebSocket cabang]
    U --> V[Klien menerima update realtime]
    V --> W[Staff check-in]
    W --> X[Booking CHECKED_IN / meja OCCUPIED]
    X --> Y[Checkout]
    Y --> Z[Meja CLEANING]
    Z --> AA[Staff selesai membersihkan]
    AA --> AB[Meja kembali ACTIVE dan dapat tersedia]
```

## 3. Alur pelanggan

| Tahap | Aktivitas pengguna | Respons sistem |
|---|---|---|
| 1 | Membuka aplikasi | Menampilkan halaman pencarian kafe. |
| 2 | Memilih organisasi/cabang | Mengambil detail cabang dan status aktif. |
| 3 | Melihat monitoring | Mengambil status meja dan menerima update WebSocket. |
| 4 | Memilih jadwal, meja dan jumlah pengunjung | Memeriksa kapasitas, slot waktu dan booking yang overlap. |
| 5 | Memilih menu | Menghitung total quantity dan minimum menu. |
| 6 | Mengirim booking | Menyimpan booking `PENDING_PAYMENT` dan item snapshot. |
| 7 | Membuat payment session | Membuat payment `PENDING` dengan `deadline_at`. |
| 8 | Menyelesaikan simulasi pembayaran | Backend memvalidasi deadline dan availability kembali. |
| 9 | Melihat detail booking | Menampilkan kode booking, meja, jadwal, menu dan status. |
| 10 | Datang ke kafe | Staff memvalidasi kode dan melakukan check-in. |

## 4. Alur pembayaran berhasil

1. Payment session dibuat dengan status `PENDING` dan `deadline_at` berdasarkan waktu server.
2. Frontend menampilkan countdown dengan mengacu pada deadline server.
3. Pelanggan menekan tombol simulasi berhasil.
4. Backend memulai transaksi database.
5. Backend mengunci baris meja yang dipilih untuk menserialisasi konfirmasi pada meja yang sama.
6. Backend memeriksa deadline dan status operasional meja.
7. Backend mencari booking `CONFIRMED`/`CHECKED_IN` yang overlap.
8. Jika slot bebas, backend mengubah payment menjadi `SUCCESS` dan booking menjadi `CONFIRMED` dalam transaksi yang sama.
9. Backend menulis outbox event dalam transaksi yang sama.
10. Setelah commit, worker menerbitkan event ke Redis (jika digunakan), lalu WebSocket server mengirimkannya ke room cabang.
11. Pelanggan menerima konfirmasi dan kode booking.

## 5. Alur pembayaran gagal/expired/konflik

- Jika pengguna memilih simulasi gagal, payment menjadi `FAILED`; booking belum confirmed dan tetap tidak memblokir meja. Pengguna dapat meminta attempt baru; hanya satu payment berstatus `PENDING` diperbolehkan untuk satu booking pada satu waktu.
- Jika deadline terlewati, payment dan booking menjadi `EXPIRED`.
- Jika pengguna menekan tombol setelah deadline, backend menolak walaupun countdown browser belum sempat berubah.
- Jika pelanggan lain lebih dahulu mengonfirmasi booking pada slot overlap, konfirmasi berikutnya ditolak dengan payment dan booking `REJECTED`.

Pada implementasi Milestone 4, durasi sesi adalah konfigurasi server `PAYMENT_SESSION_DURATION_MINUTES` (default lokal 5 menit), dan batas retry opsional adalah `PAYMENT_MAX_ATTEMPTS` (tidak dibatasi bila tidak diatur). Worker expiry adalah command satu kali yang aman dijalankan ulang; scheduler eksternal menentukan intervalnya.
- Booking gagal tidak boleh mengubah availability meja.

## 6. Operasional staff

1. Staff login dan memilih cabang sesuai membership.
2. Staff mencari kode booking.
3. Sistem memastikan booking milik cabang tersebut dan status `CONFIRMED`.
4. Staff memvalidasi pelanggan dan jadwal.
5. Check-in mengubah booking menjadi `CHECKED_IN`; monitoring menampilkan `OCCUPIED` dan event `TABLE_OCCUPIED` dipublikasikan.
6. Checkout mengubah booking menjadi `COMPLETED`; meja masuk tahap `CLEANING`.
7. Setelah cleaning selesai, staff mengubah status operasional meja menjadi `ACTIVE`.
8. Availability dihitung kembali berdasarkan slot yang diminta dan booking aktif lain.

## 7. Operasional admin cabang dan pemilik

### Admin cabang

- Mengelola meja, kapasitas, status operasional.
- Mengelola menu, harga, foto opsional dan availability menu.
- Melihat booking, riwayat dan laporan cabang.
- Mengelola status meja yang sedang cleaning/maintenance.

### Pemilik

- Mengelola organisasi dan cabang.
- Mengelola membership dan penugasan admin/staff.
- Melihat statistik agregat beberapa cabang.
- Mengelola master data lintas cabang sesuai otorisasinya.

Staff cabang tidak otomatis memiliki hak untuk mengubah data cabang lain.
