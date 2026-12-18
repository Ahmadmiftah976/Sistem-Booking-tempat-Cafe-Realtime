# 00 — Konteks Proyek CafeSeat

## Identitas

- **Nama:** CafeSeat
- **Judul:** Sistem Booking dan Pemantauan Ketersediaan Tempat Kafe Multi-Cabang
- **Jenis:** Aplikasi web terintegrasi
- **Versi rancangan:** 1.0 — konseptual
- **Acuan waktu rancangan:** 18 Desember 2026
- **Tujuan dokumen:** Memberi konteks domain dan batas ruang lingkup bagi AI agent dan tim pengembang.

## Ringkasan

CafeSeat membantu pelanggan mengetahui ketersediaan tempat di kafe sebelum datang. Platform ini menghubungkan organisasi kafe dan beberapa cabangnya. Pelanggan dapat memilih cabang, tanggal/jam kunjungan, meja, jumlah pengunjung, dan menu, kemudian menyelesaikan pembayaran simulasi agar booking dikonfirmasi. Pengelola dapat mengatur cabang, meja, menu, check-in, checkout, cleaning, dashboard dan laporan.

## Masalah yang diselesaikan

Pelanggan sering datang ke kafe tanpa mengetahui apakah masih ada meja. Ketika kafe penuh, pelanggan harus mencari kafe lain tanpa informasi ketersediaan cabang alternatif. Informasi yang tidak terpusat dan terlambat diperbarui juga berisiko membuat beberapa pengguna mengira meja yang sama masih tersedia.

Masalah utama adalah **ketidakpastian ketersediaan tempat secara lintas cabang dan waktu**.

## Tujuan pengembangan

1. Menyediakan informasi ketersediaan meja sebelum pelanggan datang.
2. Mengelola beberapa cabang dalam satu platform dengan data operasional terisolasi sesuai cabang.
3. Memfasilitasi booking berdasarkan slot waktu dan kapasitas meja.
4. Mewajibkan minimum jumlah menu sesuai setengah kapasitas maksimum meja.
5. Menggunakan pembayaran simulasi berbatas waktu; booking sah hanya setelah pembayaran berhasil dan ketersediaan dikonfirmasi ulang.
6. Mencegah double booking melalui validasi backend dan transaksi database.
7. Menyertakan seluruh 10 materi praktikum yang ditentukan dalam tugas akhir.

## Nilai pembeda

- Multi-location: satu organisasi dapat memiliki beberapa cabang.
- Monitoring status meja secara realtime menggunakan WebSocket.
- Kapasitas setiap meja dapat berbeda.
- Minimum menu dihitung dari kapasitas meja, bukan jumlah pengunjung aktual.
- Sesi pembayaran memiliki tenggat dan tidak mengunci meja selama belum sukses.
- Status Reserved dibedakan dari Occupied.
- Transaksi atomik untuk menangani dua pelanggan yang mencoba booking slot meja sama.

## Target pengguna

| Pengguna | Kebutuhan |
|---|---|
| Pengunjung | Menjelajahi organisasi, cabang, menu dan ketersediaan publik. |
| Pelanggan | Membuat booking, memilih menu, simulasi pembayaran, riwayat dan ulasan. |
| Staff kafe | Monitoring, validasi booking, check-in, checkout dan cleaning. |
| Admin cabang | CRUD meja/menu, status operasional, booking dan laporan cabang. |
| Pemilik | Mengelola organisasi/cabang/membership serta memantau statistik lintas cabang. |
| Scheduler/Worker | Expire payment session, mempublikasikan outbox dan menjalankan pekerjaan terjadwal. |

## Ruang lingkup

### Termasuk

- Autentikasi dan role.
- Organisasi kafe dan cabang multi-location.
- Data meja, kapasitas, status operasional dan menu per cabang.
- Pencarian availability berdasarkan cabang dan slot waktu.
- Booking dan booking items.
- Payment session simulasi, countdown, expiration, dan konfirmasi.
- Realtime monitoring dan jumlah pengguna online.
- Check-in, checkout, cleaning dan riwayat.
- Dashboard dan laporan per cabang maupun agregat organisasi.
- Audit log.
- AI Evaluator simulasi untuk ulasan pelanggan.
- Retry/fallback.
- CSR, SSR dan pengukuran Lighthouse.

### Di luar ruang lingkup

- Payment gateway dan pemrosesan uang sungguhan.
- Aplikasi mobile native; fokus aplikasi web responsif.
- Sistem akuntansi penuh.
- Pengelolaan stok bahan baku restoran.
- Optimasi rute atau rekomendasi kafe berbasis peta, kecuali disetujui sebagai perluasan.

## Batasan proyek akademik

Aplikasi wajib menggunakan Python dan JavaScript, database relasional, CRUD, validasi/error handling, dokumentasi teknis, pengujian, Git, serta seluruh 10 materi praktikum pada soal. Aplikasi harus dapat dijalankan dan didemonstrasikan; mahasiswa harus memahami kode untuk Oral Code Defense.

## Sumber acuan

1. `SOAL FP PEMLAN.pdf` — instruksi dan ketentuan proyek akhir.
2. `Rancangan_Sistem_CafeSeat.docx` — rancangan analisis dan desain CafeSeat.
3. File Markdown dalam paket ini — pemecahan modular rancangan untuk konteks AI agent.
