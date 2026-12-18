# 01 — Project Requirements Document (PRD)

## 1. Tujuan produk

Menyediakan web app multi-cabang agar pelanggan dapat memeriksa availability meja berdasarkan slot waktu, memesan meja dan menu, lalu memperoleh konfirmasi setelah pembayaran simulasi yang berhasil. Pengelola mengoperasikan cabang dan meja melalui dashboard.

## 2. Aktor dan hak akses inti

| Role | Hak akses inti |
|---|---|
| Pengunjung | Melihat organisasi, cabang, menu dan availability publik. |
| Pelanggan | Registrasi/login, booking, memilih menu, simulasi pembayaran, riwayat, ulasan. |
| Staff | Monitoring cabang, mencari kode booking, validasi dan check-in, checkout, cleaning. |
| Admin Cabang | CRUD meja/menu, mengelola status operasional, melihat booking dan laporan cabang. |
| Pemilik | Mengelola organisasi/cabang/membership, dashboard dan laporan agregat lintas cabang. |
| Scheduler/Worker | Memproses expiry payment dan outbox; bukan role interaktif pengguna. |

Role harus diotorisasi bersama scope cabang. Staff cabang A tidak boleh mengelola data cabang B hanya dengan mengganti ID pada URL.

## 3. Functional Requirements

| ID | Modul | Kebutuhan |
|---|---|---|
| FR-01 | Authentication | Registrasi, login, logout dan update profil. |
| FR-02 | Role & Access | Membedakan pelanggan, staff, admin cabang dan pemilik. |
| FR-03 | Multi-location | Pemilik mengelola organisasi dan beberapa cabang. |
| FR-04 | Cabang | Pengunjung melihat daftar dan detail cabang. |
| FR-05 | Meja | Admin CRUD meja, kode meja, kapasitas dan status operasional. |
| FR-06 | Menu | Admin CRUD menu, harga, foto opsional dan ketersediaan. |
| FR-07 | Availability | Pelanggan melihat meja tersedia berdasarkan cabang dan slot waktu. |
| FR-08 | Guest Validation | `guest_count` tidak boleh melebihi kapasitas meja. |
| FR-09 | Minimum Menu | Total quantity menu minimal `ceil(capacity / 2)`. |
| FR-10 | Booking | Pelanggan membuat booking `PENDING_PAYMENT` dan melihat detail. |
| FR-11 | Payment Session | Sistem membuat payment session dengan `payments.deadline_at`. |
| FR-12 | Simulated Payment | Pelanggan mensimulasikan berhasil/gagal tanpa gateway. |
| FR-13 | Booking Confirmation | Backend mengonfirmasi booking hanya jika payment tepat waktu dan slot masih tersedia. |
| FR-14 | Expiration | Sesi yang melewati deadline menjadi `EXPIRED`. |
| FR-15 | Realtime | Perubahan meja/booking disampaikan melalui WebSocket. |
| FR-16 | Check-in | Staff memvalidasi kode booking dan melakukan check-in. |
| FR-17 | Checkout | Staff melakukan checkout dan meja masuk `CLEANING`. |
| FR-18 | Audit Log | Sistem mencatat request dan aktivitas penting. |
| FR-19 | AI Evaluator | Evaluator simulasi menilai ulasan dengan output terstruktur dan tervalidasi. |
| FR-20 | Retry & Fallback | Retry untuk kegagalan transient dan fallback jika layanan tetap gagal. |
| FR-21 | Dashboard | Ringkasan booking, availability, okupansi dan transaksi simulasi. |
| FR-22 | Laporan | Laporan berdasarkan cabang dan periode. |
| FR-23 | CSR & SSR | Halaman pembanding CSR dan SSR. |
| FR-24 | API Docs | REST API didokumentasikan melalui Swagger/OpenAPI. |

## 4. Non-Functional Requirements

| ID | Area | Kebutuhan |
|---|---|---|
| NFR-01 | Performance | Halaman pencarian/monitoring memuat data secara wajar; ukur CSR/SSR dengan Lighthouse. |
| NFR-02 | Realtime | Event booking confirmed dikirim tanpa refresh; server push berkala setiap 5 detik. |
| NFR-03 | Consistency | Konfirmasi booking atomik; tidak ada booking confirmed yang overlap untuk meja yang sama. |
| NFR-04 | Security | Password di-hash, akses role-based, secret di environment variable dan input divalidasi backend. |
| NFR-05 | Reliability | Kegagalan evaluator tidak menghentikan booking; tersedia retry/fallback. |
| NFR-06 | Maintainability | Backend Python memakai layered architecture dan lima prinsip SOLID. |
| NFR-07 | Scalability | Data memiliki `branch_id`; WebSocket memakai room cabang; Redis Pub/Sub mendukung multi-instance bila digunakan. |
| NFR-08 | Auditability | Aktivitas penting dan request tercatat dan dapat ditinjau. |
| NFR-09 | Usability | Pengguna memahami kapasitas, minimum menu, deadline dan hasil pembayaran. |
| NFR-10 | Compatibility | Web responsif dan diuji pada browser modern. |

## 5. Kebutuhan data utama

- Identitas organisasi dan cabang.
- Akun dan role per cabang.
- Meja, kapasitas, status operasional.
- Menu, harga dan availability per cabang.
- Booking, pelanggan, meja, cabang, jadwal dan guest count.
- Booking items, quantity dan snapshot harga.
- Payment session, status, deadline dan waktu sukses.
- Audit log, event realtime, ulasan dan hasil evaluasi.

## 6. Batasan produk

Tidak ada payment gateway atau uang sungguhan. Tidak ada aplikasi mobile native, akuntansi penuh, manajemen stok bahan baku, atau rekomendasi rute sebagai fitur inti.

## 7. Acceptance criteria tingkat produk

1. Pelanggan dapat melihat availability berdasarkan cabang dan rentang waktu.
2. Sistem menolak guest count di atas kapasitas.
3. Sistem menolak total quantity menu kurang dari `ceil(capacity/2)`.
4. Booking pending tidak memblokir meja.
5. Pembayaran yang melewati deadline tidak bisa dikonfirmasi.
6. Dua konfirmasi simultan pada meja dan slot yang overlap hanya menghasilkan satu booking confirmed.
7. Klien pada room cabang yang sama menerima event status terbaru.
8. Role dan branch scope diterapkan pada seluruh operasi privat.
9. Semua 10 materi praktikum memiliki implementasi dan bukti pengujian.
10. Hasil CSR/SSR dan Lighthouse diisi setelah pengujian aktual, bukan estimasi.
