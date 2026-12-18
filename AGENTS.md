# AGENTS.md — Aturan Utama Agent Proyek CafeSeat

Dokumen ini adalah instruksi proyek dengan prioritas tertinggi bagi AI agent yang membantu menganalisis, merancang, mengimplementasikan, menguji, atau mendokumentasikan CafeSeat. Baca dokumen ini dan `README.md` terlebih dahulu, lalu baca dokumen terkait tugas sebelum mengubah kode.

## 1. Identitas dan tujuan proyek

CafeSeat adalah aplikasi web **booking dan pemantauan ketersediaan tempat kafe multi-cabang**. Sistem membantu pelanggan mengetahui ketersediaan meja berdasarkan cabang dan slot waktu sebelum datang, memilih meja sesuai kapasitas, memesan menu dengan jumlah minimum, dan menyelesaikan pembayaran simulasi. Pengelola menggunakan dashboard untuk mengatur cabang, meja, menu, booking, dan operasional meja.

Masalah inti yang harus tetap diselesaikan: pelanggan tidak tahu apakah meja tersedia sebelum datang dan tidak tahu apakah cabang alternatif memiliki tempat kosong. Solusi utama adalah data ketersediaan terpusat dan pembaruan realtime lintas klien/cabang.

## 2. Aturan yang tidak boleh dilanggar

1. **Tidak ada payment gateway dan tidak ada uang sungguhan.** Pembayaran hanya simulasi internal. Jangan menambahkan integrasi pembayaran nyata tanpa permintaan eksplisit dan persetujuan perubahan ruang lingkup.
2. **Booking belum sah sebelum pembayaran berhasil.** Booking `PENDING_PAYMENT` tidak mengunci atau memblokir meja.
3. **Meja hanya dianggap terpesan setelah backend berhasil mengonfirmasi pembayaran dan booking.** Konfirmasi harus memvalidasi ulang tenggat dan ketersediaan.
4. **Minimum jumlah unit menu = `ceil(kapasitas_maksimum_meja / 2)`.** Dasar perhitungan adalah kapasitas maksimum meja, bukan jumlah pengunjung aktual. Jumlah yang dihitung adalah total `quantity` semua `booking_items`, bukan jumlah jenis menu unik.
5. `guest_count` harus lebih dari 0 dan tidak boleh melebihi kapasitas meja.
6. Meja dan semua menu dalam satu booking harus berasal dari cabang yang sama dengan `booking.branch_id`.
7. Menu harus aktif/tersedia pada saat booking dibuat.
8. **Tidak boleh ada double booking** untuk meja dan rentang waktu yang overlap. Pemeriksaan wajib dilakukan di backend dan database, bukan hanya frontend.
9. Pembayaran yang melewati `payments.deadline_at` harus ditolak/di-expire. Frontend countdown bukan sumber kebenaran waktu; waktu server adalah sumber kebenaran.
10. Status ketersediaan meja untuk suatu slot harus dihitung dari status operasional meja dan booking yang overlap. Jangan mengandalkan satu status ketersediaan permanen yang mudah menjadi tidak sinkron.
11. Status reservasi harus dibedakan dari okupansi: `Reserved` berarti booking terkonfirmasi tetapi belum check-in; `Occupied` berarti pelanggan sudah check-in/sedang menggunakan meja.
12. Perubahan yang dipublikasikan ke WebSocket harus berasal dari data yang sudah commit. Jangan broadcast event sebelum transaksi database berhasil commit.
13. WebSocket room harus diotorisasi per cabang. Jangan mengizinkan klien bergabung ke room cabang tanpa pemeriksaan hak akses.
14. Validasi dan keputusan bisnis berada di backend. Frontend tidak boleh menjadi sumber harga, kapasitas, deadline, status pembayaran, atau status konfirmasi yang dipercaya.
15. Jangan menyebut fitur telah selesai, pengujian berhasil, aplikasi deployed, atau angka Lighthouse tersedia kecuali ada bukti aktual dari implementasi/pengujian.

## 3. Teknologi dan batas arsitektur

- Backend: Python + FastAPI + Pydantic.
- Database relasional: PostgreSQL.
- ORM dan akses data: SQLAlchemy; migration: Alembic.
- Frontend: JavaScript, disarankan Next.js.
- Server realtime: Node.js + Socket.IO/WebSocket.
- Message broker: Redis Pub/Sub direkomendasikan untuk meneruskan event backend ke server WebSocket.
- Background worker: Python worker/scheduler untuk expiration pembayaran dan publikasi transactional outbox.
- Dokumentasi API: Swagger/OpenAPI pada `/docs`.
- Pengujian Python: Pytest. Pengujian JavaScript: Vitest/Jest atau alat browser test yang sesuai.
- Version control: Git dan GitHub; CI: GitHub Actions.

Pisahkan backend menjadi tiga lapisan:

- `presentation`: routes, request/response schemas, auth/authorization, exception handlers.
- `business_logic`: services, aturan bisnis, domain exceptions, orchestration transaksi.
- `data_access`: SQLAlchemy models/session, repositories, query dan persistensi.

Jangan menaruh aturan bisnis utama di route handler, komponen UI, atau repository.

## 4. Prinsip implementasi

- Terapkan seluruh lima prinsip SOLID menggunakan interface/abstract class, polymorphism, dan dependency injection.
- Service harus bergantung pada abstraksi repository/service, bukan membuat implementasi konkret secara langsung.
- Gunakan custom domain exceptions untuk kondisi bisnis yang dapat dipahami.
- Gunakan Pydantic untuk validasi struktur/tipe/rentang request; gunakan service untuk validasi lintas entitas dan aturan bisnis.
- Gunakan transaksi database untuk operasi booking dan konfirmasi payment.
- Saat konfirmasi booking, kunci baris `cafe_tables` yang relevan (`SELECT ... FOR UPDATE` atau mekanisme setara), periksa overlap, lalu simpan payment, booking, dan outbox event secara atomik.
- Gunakan idempotency untuk operasi yang dapat terkirim ulang, khususnya simulasi konfirmasi pembayaran.
- Simpan harga snapshot pada `booking_items.unit_price`; jangan menghitung riwayat dari harga menu terkini.
- Gunakan `Decimal`/`NUMERIC` untuk nilai uang, bukan floating point.
- Gunakan UUID untuk primary key sesuai rancangan.
- Gunakan ISO 8601 dengan zona waktu yang jelas untuk API. Simpan waktu database dengan strategi zona waktu yang konsisten.

## 5. Audit, AI Evaluator, dan retry/fallback

- Audit log wajib mempertahankan demonstrasi `namedtuple` immutable `LogEntry(ip_address, endpoint, status_code)`, `ILogTracker`, `MemoryLogTracker`, `Counter`, `defaultdict(list)`, dan `set`.
- `MemoryLogTracker` tidak menggantikan persistensi; audit juga disimpan ke tabel `audit_logs` melalui repository.
- Jangan pernah mencatat password, access token, secret, atau kredensial di log.
- AI Evaluator adalah **simulasi untuk evaluasi ulasan pelanggan**, bukan penentu validitas booking/pembayaran dan bukan AI produksi.
- Output evaluator harus berupa `GradingSummary`: `grade` salah satu A/B/C/D, `similarity_score` 0.0–1.0, dan `notes` string. Gunakan `IAIEvaluator` dan `MockAIEvaluator`; validasi output dengan Pydantic.
- Retry hanya untuk kegagalan transient (contoh timeout/HTTP 503), maksimal tiga retry setelah percobaan awal, dengan exponential backoff contoh 1, 2, 4 detik. Jangan retry kesalahan validasi permanen.
- Setelah retry habis, gunakan fallback lokal dan beri penanda `source="fallback"`.
- Structured log JSON retry minimal: timestamp, service_name, attempt_number, attempt_status, error_info, fallback_activated.

## 6. Ketentuan WebSocket

- Gunakan room berdasarkan cabang: `branch:<branch_id>`.
- Room join harus diverifikasi berdasarkan token dan membership/role.
- Kirim event perubahan status meja/booking secara realtime setelah commit database.
- Pertahankan online count saat client connect/disconnect.
- Server wajib melakukan server push berkala setiap 5 detik dan menyertakan timestamp/heartbeat.
- Uji dengan minimal dua browser/klien, termasuk memastikan klien cabang lain tidak menerima event yang tidak berhak diterimanya.
- Transactional outbox dan Redis Pub/Sub direkomendasikan agar event tidak hilang saat proses publikasi gagal atau server berjalan lebih dari satu instance.

## 7. Rendering web

- Sediakan halaman `/csr`: HTML awal, data utama diambil browser melalui REST API, tampilkan loading dan error state.
- Sediakan halaman `/ssr`: server mengambil data sebelum mengirim HTML sehingga data utama sudah ada pada respons awal.
- Kedua halaman harus menampilkan data yang sebanding.
- Jalankan Lighthouse dengan throttling Fast 3G untuk `/csr` dan `/ssr`, catat FCP, LCP, dan Performance Score. Jangan mengarang nilai.

## 8. Keamanan wajib

- Hash password; jangan menyimpan password plaintext.
- Otorisasi role dan cakupan cabang pada setiap endpoint operasional.
- Cegah IDOR: cek kepemilikan booking dan branch membership pada server.
- Gunakan ORM/parameterized query untuk mengurangi SQL injection.
- Atur CORS sesuai domain frontend.
- Simpan secret di environment variable; `.env` tidak boleh di-commit.
- Jangan bocorkan stack trace, token, atau detail sensitif dalam response/log.
- Terapkan rate limiting, batas sesi pending yang wajar, expiry, dan autentikasi WebSocket.
- Endpoint simulasi pembayaran hanya tersedia untuk lingkungan demo dan pemilik booking/role berwenang.

## 9. Cara kerja agent

1. Baca dokumen yang relevan di `docs/` sebelum melakukan perubahan.
2. Perlakukan `docs/03-business-rules-and-states.md` sebagai sumber utama aturan bisnis.
3. Perlakukan `docs/05-data-model-and-erd.md` sebagai rujukan struktur data; jika skema aktual sudah ada, jangan mengubah schema tanpa migration dan pembaruan dokumentasi.
4. Perlakukan `docs/06-api-contract.md` sebagai kontrak API; jika perubahan diperlukan, perbarui dokumentasi, skema, test, dan klien bersama-sama.
5. Jangan menghapus kebutuhan dari soal proyek akhir. Pemetaan 10 materi praktikum ada di `docs/10-practical-materials.md`.
6. Sebelum implementasi, identifikasi file yang akan diubah dan dependensi lintas modul.
7. Implementasikan perubahan sekecil mungkin, dengan typing, komentar pada logika non-obvious, exception yang eksplisit, dan test yang relevan.
8. Jalankan test/lint yang tersedia. Laporkan perintah dan hasil aktual; nyatakan dengan jelas jika tidak dijalankan.
9. Jangan mengganti keputusan desain atau memperluas ruang lingkup secara diam-diam. Catat proposal di `docs/14-decisions-and-open-questions.md`.
10. Jangan menganggap contoh UUID, tanggal, URL, harga, atau data pada dokumen sebagai data produksi.

## 10. Prioritas ketika ada konflik

Urutan prioritas:

1. Ketentuan eksplisit tugas akhir pada PDF `SOAL FP PEMLAN.pdf`.
2. Aturan bisnis dan keputusan desain yang dinyatakan tegas pada dokumen CafeSeat ini.
3. Kontrak teknis pada dokumen API, data model, arsitektur, dan testing.
4. Praktik implementasi umum.

Jika dua sumber pada prioritas yang sama bertentangan, jangan menebak. Laporkan konflik dan ajukan pilihan sebagai keputusan yang perlu disetujui. Jangan menafsirkan contoh sebagai aturan baru jika tidak dinyatakan demikian.
