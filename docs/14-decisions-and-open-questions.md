# 14 — Keputusan Desain dan Hal yang Belum Diputuskan

Dokumen ini membedakan keputusan yang sudah ditetapkan dengan konfigurasi contoh dan hal yang masih membutuhkan persetujuan. Agent tidak boleh menganggap hal yang belum diputuskan sebagai aturan final.

## 1. Keputusan yang sudah ditetapkan

| Topik | Keputusan |
|---|---|
| Tujuan | Booking dan monitoring ketersediaan tempat kafe multi-cabang. |
| Platform | Aplikasi web responsif. |
| Bahasa wajib | Python dan JavaScript. |
| Backend | FastAPI + Pydantic. |
| Frontend | JavaScript; Next.js direkomendasikan. |
| Database | PostgreSQL relasional. |
| ORM/migration | SQLAlchemy + Alembic. |
| Realtime | Node.js + Socket.IO/WebSocket. |
| Pembayaran | Simulasi internal; tidak ada payment gateway atau uang sungguhan. |
| Status booking pending | Tidak mengunci meja dan tidak masuk query availability blocker. |
| Konfirmasi | Setelah simulasi berhasil, backend memvalidasi deadline dan availability ulang secara atomik. |
| Minimum menu | `ceil(capacity / 2)`, berdasarkan kapasitas maksimum meja dan total item quantity. |
| Anti-double-booking | Transaksi DB, row lock meja, overlap check, PostgreSQL exclusion constraint untuk status confirmed/checked-in, dan idempotency payment. |
| Realtime | Room per cabang dan event setelah commit. |
| Audit log | namedtuple, ABC, Counter, defaultdict, set dan persistensi DB. |
| AI Evaluator | Mock/simulasi untuk ulasan pelanggan. |
| Retry/fallback | Exponential backoff maksimal tiga retry, fallback lokal. |
| Authentication (Milestone 3) | Opaque bearer token acak; server menyimpan HMAC-SHA256 digest saja dalam `auth_sessions`; expiry dari `ACCESS_TOKEN_EXPIRE_MINUTES`; logout mencabut sesi. `SECRET_TOKEN` minimal 32 karakter dan dipakai sebagai HMAC key. Password memakai scrypt dari standard library Python. |
| Organization owner | Tepat satu `users.owner_id` per organization. OWNER yang sudah diprovisikan dapat membuat organization tambahan; akun CUSTOMER hasil registrasi publik tidak dapat membuat organization atau mendapat role. Owner pertama dibuat melalui `backend/scripts/provision_first_owner.py` pada database development melalui akses lokal tepercaya. Authorization OWNER memeriksa field `owner_id`, bukan branch membership. Nilai role OWNER lama pada `branch_memberships` dipertahankan sebagai data migrasi, tetapi tidak memberikan akses OWNER. Owner existing saat migration dipetakan dari membership role OWNER pertama berdasarkan UUID branch. |
| Deactivation | Organization dan table menggunakan flag `is_active`; branch tetap memakai flag yang sudah ada; menu dideaktivasi melalui `is_available=false`. Riwayat tidak dihapus. |
| CSR/SSR | Halaman `/csr` dan `/ssr`; uji Lighthouse Fast 3G. |

## 2. Konfigurasi contoh (belum tentu nilai final)

| Config | Contoh | Catatan |
|---|---:|---|
| `PAYMENT_SESSION_DURATION_MINUTES` | 5 | Durasi payment session. |
| `DEFAULT_BOOKING_MINUTES` | 120 | Durasi kunjungan default. |
| `MIN_MENU_RATIO` | 0.5 | Proporsi minimum menu. |
| `WEBSOCKET_PUSH_SECONDS` | 5 | Wajib 5 detik untuk bukti materi WebSocket. |
| `MAX_RETRY` | 3 | Jumlah retry setelah percobaan awal. |
| `RETRY_BASE_DELAY_SECONDS` | 1 | Jeda awal; contoh 1, 2, 4 detik. |

## 3. Hal yang perlu diputuskan sebelum implementasi final

1. **Durasi payment session:** Milestone 4 memakai `PAYMENT_SESSION_DURATION_MINUTES` global (default 5 menit). Rekomendasi saat ini mempertahankan durasi global untuk MVP karena belum ada kebutuhan berbeda per cabang; evaluasi ulang jika operasi cabang memerlukan SLA berbeda. Keputusan jangka panjang belum final.
2. **Durasi booking:** contoh default 120 menit. Tentukan apakah tiap cabang dapat memiliki durasi berbeda.
3. **Jam operasional cabang:** belum ditetapkan skemanya. Putuskan apakah booking di luar jam operasional ditolak dan bagaimana hari libur ditangani.
4. **Kebijakan pembatalan:** kapan pelanggan boleh membatalkan booking confirmed; tidak ada refund karena pembayaran simulasi, tetapi aturan pembatalan tetap perlu jelas.
5. **Payment retry:** implementasi mengizinkan attempt baru setelah `FAILED`, memakai deadline baru, dan menjamin satu sesi PENDING per booking. `PAYMENT_MAX_ATTEMPTS` opsional mengatur batas; bila unset tidak ada batas. Risiko unlimited attempts adalah pertumbuhan data dan abuse request walaupun tidak ada uang sungguhan. Rekomendasi awal untuk demo adalah **3 attempt total per booking** (initial + dua retry); ini belum business rule yang disetujui dan belum menjadi default kode.
6. **Simulasi gagal:** implementasi menetapkan payment `FAILED`; booking tetap `PENDING_PAYMENT` sampai deadline, tanpa memblokir meja.
7. **Konflik saat simulasi sukses:** implementasi menetapkan payment dan booking `REJECTED`; konfirmasi kedua tidak berhasil.
8. **Status meja cleaning:** putuskan apakah cleaning memblokir semua slot hingga staff menyelesaikan cleaning atau hanya status saat ini.
9. **No-show:** belum ada kebijakan jika pelanggan confirmed tidak datang. Tentukan grace period dan siapa yang dapat menandai no-show.
10. **Membership dan multi-role:** desain awal mengasumsikan user punya satu membership/role per cabang (`UNIQUE(user_id, branch_id)`). Jika satu user bisa memiliki beberapa role pada satu cabang, ubah model.
11. **Zona waktu:** cabang punya `timezone`. Putuskan strategi penyimpanan waktu (disarankan UTC pada DB dan konversi ke timezone cabang pada UI).
12. **AI Evaluator:** aturan/rubrik penilaian ulasan simulasi belum ditentukan; output harus tetap sesuai `GradingSummary`.
13. **Redis:** direkomendasikan untuk integrasi proses/instance; untuk demo satu instance dapat diputuskan setelah menilai kompleksitas.
14. **Lokasi cabang:** alamat dan filter lokasi diperlukan; geocoding/map/rekomendasi rute bukan bagian inti saat ini.
15. **Review policy:** tentukan apakah hanya booking `COMPLETED` yang boleh memberi ulasan (ini adalah rekomendasi desain).

### Keputusan dan pertanyaan realtime (Milestone 5)

16. Event realtime menggunakan schema versi 1 dan satu channel Redis global `cafeseat:realtime:events`; Node memilah event ke room branch berdasarkan `branch_id`. Pengiriman outbox at-least-once; client harus deduplikasi/resync dan database tetap sumber kebenaran.
17. Presence in-memory cukup untuk satu proses WebSocket lokal. Belum diputuskan adapter Socket.IO dan shared presence Redis untuk deployment multi-instance; tanpa itu, room broadcast/presence lintas instance tidak dijamin.
18. Authorization sesi dan branch direvalidasi melalui FastAPI tiap 30 detik (configurable); keputusan interval produksi perlu ditimbang terhadap beban API dan toleransi pencabutan.
19. Redis Pub/Sub tidak durable. Redis lokal belum tersedia pada verifikasi milestone; uji real Redis dan kebijakan operasional Redis perlu diselesaikan sebelum mengklaim E2E.
20. Payload event saat ini publik terbatas dan meminta client refresh REST availability. Jika kebutuhan operasional admin memerlukan detail tambahan, definisikan audience/scope event dan minimisasi data sebelum menambah field.

## 4. Catatan konsistensi data

- Gunakan `payments.deadline_at` sebagai sumber kebenaran deadline.
- Jika ada cache deadline di `bookings`, jangan jadikan cache sebagai sumber utama.
- Pastikan booking, meja dan menu satu cabang.
- Simpan snapshot harga di booking item.
- Pastikan status payment `SUCCESS` tidak mungkin tersimpan tanpa booking `CONFIRMED` dalam transaksi yang sama.
- Pastikan outbox event hanya menyampaikan perubahan yang sudah commit.

## 5. Cara agent mengelola perubahan keputusan

Jika pengguna meminta perubahan:

1. Jelaskan efek terhadap business rules, schema, API, UI, WebSocket dan test.
2. Update bagian terkait di dokumen ini dan dokumen sumber lainnya.
3. Tambahkan migration jika schema berubah.
4. Tambahkan atau ubah test.
5. Jangan mempertahankan deskripsi lama yang bertentangan.
