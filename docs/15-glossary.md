# 15 — Glosarium CafeSeat

| Istilah | Arti |
|---|---|
| Organization | Pemilik/perusahaan yang mengelola satu atau beberapa cabang kafe. |
| Branch | Lokasi operasional kafe tertentu. |
| CafeTable | Satu meja fisik yang memiliki kapasitas maksimum dan status operasional. |
| Capacity | Jumlah maksimum orang yang dapat menempati sebuah meja. |
| Guest count | Jumlah orang yang akan datang pada satu booking. |
| Menu quantity | Total unit menu yang dipesan; jumlah item dihitung dengan menjumlahkan kuantitas semua baris booking item. |
| Minimum menu | `ceil(capacity / 2)` unit menu berdasarkan kapasitas maksimum meja. |
| Availability | Ketersediaan meja untuk cabang, meja dan rentang waktu tertentu. |
| Booking | Permintaan/reservasi penggunaan meja pada slot waktu tertentu. |
| `PENDING_PAYMENT` | Booking dibuat, tetapi pembayaran belum selesai dan meja tidak dikunci. |
| `CONFIRMED` | Pembayaran simulasi berhasil dan slot meja telah dikonfirmasi. |
| `CHECKED_IN` | Pelanggan sudah datang dan mulai menggunakan meja. |
| `COMPLETED` | Penggunaan meja telah selesai. |
| `EXPIRED` | Sesi booking/payment melewati batas waktu. |
| `REJECTED` | Konfirmasi booking ditolak, misalnya akibat konflik slot. |
| Payment session | Sesi pembayaran simulasi yang memiliki `deadline_at`. |
| `deadline_at` | Tenggat pembayaran yang ditentukan server pada payment. |
| Reserved | Label UI untuk booking confirmed yang belum check-in. |
| Occupied | Label UI untuk meja yang sedang digunakan setelah check-in. |
| Cleaning | Kondisi meja yang sedang dibersihkan dan belum siap digunakan. |
| Maintenance | Kondisi meja yang tidak dapat dipesan karena perbaikan/nonaktif. |
| Overlap | Kondisi dua interval waktu saling beririsan. |
| Row-level lock | Penguncian baris database agar proses yang bersaing pada resource yang sama diserialisasi. |
| Idempotency | Jaminan request yang sama diproses berulang tidak menggandakan efek. |
| Transactional outbox | Pola menyimpan perubahan bisnis dan event untuk dipublikasikan dalam transaksi database yang sama. |
| WebSocket room | Kanal broadcast yang mengelompokkan klien, dalam CafeSeat berdasarkan cabang. |
| CSR | Client-Side Rendering; data utama diambil browser setelah HTML awal diterima. |
| SSR | Server-Side Rendering; server menyiapkan HTML beserta data sebelum mengirim ke browser. |
| FCP | First Contentful Paint, waktu hingga konten pertama terlihat. |
| LCP | Largest Contentful Paint, waktu hingga elemen konten utama terbesar dirender. |
| AI Evaluator | Evaluator simulasi untuk mengklasifikasikan/evaluasi ulasan; bukan pengambil keputusan booking. |
| Retry | Percobaan ulang atas kegagalan yang dapat pulih. |
| Fallback | Layanan/hasil cadangan ketika layanan utama gagal setelah retry. |
