# 13 — Roadmap Implementasi

Urutan ini menyarankan pembangunan fondasi sebelum fitur yang memiliki dependensi transaksi dan realtime.

| Tahap | Pekerjaan | Output/exit criteria |
|---|---|---|
| 1. Analisis | Finalisasi PRD, aktor, business rules, batasan dan skenario. | PRD dan daftar business rules disepakati. |
| 2. Desain | Use Case, Activity/Sequence, Class Diagram, ERD, wireframe dan arsitektur. | Paket desain yang konsisten. |
| 3. Fondasi | Git, environment, FastAPI, frontend Next.js, PostgreSQL, migration dan layered architecture. | Semua service dapat dijalankan dan backend terhubung DB. |
| 4. Master data | Authentication, organisasi, cabang, membership, meja, menu dan CRUD. | Data multi-cabang dapat dikelola dengan hak akses. |
| 5. Availability & booking | Search availability, pilih jadwal, kapasitas, minimum menu, booking pending. | Selesai di Milestone 4; PostgreSQL API tests lulus. |
| 6. Pembayaran | Payment session, countdown UI, expiration worker, konfirmasi atomik dan konflik. | Engine backend selesai di Milestone 4; UI countdown belum dibuat. |
| 7. Realtime | Socket.IO, room cabang, outbox, Redis opsional dan monitoring. | Update terlihat pada klien lain setelah commit. |
| 8. Operasional | Check-in, checkout, cleaning, dashboard dan laporan. | Alur booking hingga meja siap digunakan kembali. |
| 9. Materi tambahan | Audit log, SOLID evidence, AI Evaluator, retry/fallback dan CSR/SSR. | Sepuluh materi praktikum terintegrasi. |
| 10. Quality assurance | Unit, integration, black-box, concurrency, WebSocket, Lighthouse dan UAT. | Laporan hasil pengujian aktual. |
| 11. Finalisasi | CI/CD, README, deployment/demo, dokumentasi dan oral defense. | Aplikasi siap didemonstrasikan dan dipertanggungjawabkan. |

## Prinsip urutan

- Jangan membangun realtime sebelum status domain dan event bisnis didefinisikan.
- Jangan membangun konfirmasi payment sebelum aturan availability dan overlap diuji.
- Jangan menganggap countdown browser sebagai pengendali expiration; worker/backend harus memvalidasi deadline.
- Implementasikan business rules terlebih dahulu di service supaya route dan UI tidak menduplikasi logika.
- Setiap tahap harus disertai test yang relevan dan pembaruan dokumentasi.

## Minimum vertical slice yang direkomendasikan

Sebelum membuat seluruh dashboard, buktikan satu alur kecil end-to-end:

1. Seed satu organisasi, satu cabang, satu meja dan dua menu.
2. Pelanggan membaca availability.
3. Pelanggan membuat booking dengan guest count dan minimum menu valid.
4. Sistem membuat payment session.
5. Pelanggan mensimulasikan pembayaran tepat waktu.
6. Backend mengonfirmasi booking dalam transaksi dan menulis outbox.
7. Browser kedua menerima event perubahan melalui WebSocket.
8. Staff check-in lalu checkout dan cleaning.

Setelah slice ini stabil, perluas ke multi-cabang, dashboard, laporan dan materi praktikum tambahan.

### Status aktual

Milestone 5 menambahkan transport realtime Node/Socket.IO, authorization via FastAPI, outbox publisher dan Redis Pub/Sub. Milestone ini tidak menambahkan frontend monitoring. Untuk completion end-to-end, Redis lokal/deployment perlu tersedia dan diuji; lihat `docs/20-milestone-5-realtime-websocket.md`.
