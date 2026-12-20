# 08 — UI, Navigasi dan Wireframe

## 1. Peta halaman

| Area | Halaman | Fungsi |
|---|---|---|
| Publik | Beranda | Pengenalan sistem dan pencarian kafe/cabang. |
| Publik | Daftar Kafe/Cabang | Melihat organisasi, cabang, alamat dan status aktif. |
| Publik | Detail Cabang | Informasi cabang, menu dan monitoring meja. |
| Publik | Login/Register | Autentikasi pelanggan/pengelola. |
| Pelanggan | Pilih Meja & Jadwal | Memilih slot waktu, meja dan jumlah pengunjung. |
| Pelanggan | Pilih Menu | Menambahkan menu dan melihat minimum quantity. |
| Pelanggan | Checkout & Pembayaran | Ringkasan, countdown dan tombol simulasi berhasil/gagal. |
| Pelanggan | Detail Booking | Kode booking, status, jadwal, meja, menu dan check-in instruction. |
| Pelanggan | Riwayat | Daftar booking dan status payment. |
| Staff | Monitoring Cabang | Grid/peta status meja satu cabang. |
| Staff | Validasi Booking | Cari kode booking, check-in dan checkout. |
| Admin | Manajemen Meja | CRUD meja, kapasitas dan status operasional. |
| Admin | Manajemen Menu | CRUD menu, harga dan ketersediaan. |
| Admin/Pemilik | Dashboard & Laporan | Ringkasan booking, okupansi, transaksi simulasi dan filter cabang. |
| Staff | `/staff/monitoring` | Slot-scoped table state with REST refresh and authorized realtime room. |
| Staff | `/staff/bookings` | Branch-scoped booking code lookup and state-guarded check-in/checkout. |
| Branch Admin/Owner | `/admin/tables`, `/admin/menus` | Master data management backed by existing CRUD APIs. |
| Branch Admin/Owner | `/admin/dashboard` | Branch report and database status counts. |
| Owner | `/owner/dashboard` | Organization report restricted by `organizations.owner_id`. |
| Teknis | `/csr` dan `/ssr` | Halaman pembanding rendering. |
| Teknis | Audit Log | Riwayat request dan aktivitas untuk admin berwenang. |

## 2. Wireframe monitoring meja

```text
+------------------------------------------------------------------+
| CafeSeat     [Pilih Cabang v]                  [Notifikasi] [Akun] |
+------------------------------------------------------------------+
| Cabang: CafeSeat Panakkukang     Status WebSocket: CONNECTED      |
| Filter tanggal [18/12/2026]  Mulai [10:00]  Selesai [12:00]        |
| Pengunjung [2]                                                    |
+------------------------------------------------------------------+
| AVAILABLE 8 | RESERVED 3 | OCCUPIED 5 | CLEANING 1                |
+------------------------------------------------------------------+
| Meja A-01 [AVAILABLE] Kapasitas 2  Minimum menu 1                 |
| Meja A-02 [RESERVED ] Kapasitas 4  Minimum menu 2                 |
| Meja A-03 [OCCUPIED ] Kapasitas 6  Minimum menu 3                 |
| Meja B-01 [CLEANING ] Kapasitas 4  Tidak dapat dibooking          |
+------------------------------------------------------------------+
| [Pilih Meja] -> [Pilih Menu] -> [Ringkasan] -> [Pembayaran]       |
+------------------------------------------------------------------+
```

## 3. Wireframe pembayaran

```text
+---------------------------------------------------------------+
| Booking CS-2026-000123                                         |
| Cabang: CafeSeat Panakkukang | Meja A-01 | 2 Pengunjung        |
| Waktu: 18 Desember 2026, 10:00 - 12:00                         |
| Menu: 2 item                                                   |
| Total simulasi: Rp xx.xxx                                      |
+---------------------------------------------------------------+
| Selesaikan pembayaran sebelum: 10:05:00                       |
| Sisa waktu: 04:32                                              |
|                                                               |
| [ Simulasikan Pembayaran Berhasil ]                            |
| [ Simulasikan Pembayaran Gagal ]                               |
|                                                               |
| Catatan: Meja belum dikonfirmasi dan tidak dikunci sebelum     |
| pembayaran berhasil serta validasi akhir dari server.          |
+---------------------------------------------------------------+
```

Angka pada wireframe hanya contoh. Countdown harus menggunakan `deadline_at` dari server.

## 4. Prinsip UI

- Tampilkan kapasitas maksimum meja dan minimum menu sebelum booking.
- Gunakan label konsisten: Available, Reserved, Occupied, Cleaning, Unavailable.
- Jelaskan bahwa PENDING_PAYMENT belum mengunci meja.
- Countdown mengacu pada deadline server; browser hanya menampilkan sisa waktu.
- Tampilkan pesan konflik secara jelas jika slot dikonfirmasi pelanggan lain.
- Dashboard harus memiliki filter cabang dan periode.
- Tampilkan indikator koneksi WebSocket dan fallback refresh ketika disconnect.
- Minta konfirmasi sebelum tindakan administratif yang memengaruhi ketersediaan meja.
- Jangan menampilkan tombol/action yang tidak diizinkan role pengguna.
- Harga, status payment dan status booking yang ditampilkan harus berasal dari response backend.

## 5. Halaman CSR dan SSR

- `/csr`: HTML awal berisi shell; browser fetch data utama melalui REST API; tampilkan loading dan error state.
- `/ssr`: server mengambil data cabang/meja sebelum mengirim HTML; konten utama sudah ada dalam HTML awal.
- Keduanya harus menunjukkan data yang sebanding agar perbandingan Lighthouse adil.
