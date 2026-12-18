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
| Anti-double-booking | Transaksi DB, lock meja, overlap check dan idempotency. |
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
| `PAYMENT_SESSION_MINUTES` | 5 | Durasi payment session. |
| `DEFAULT_BOOKING_MINUTES` | 120 | Durasi kunjungan default. |
| `MIN_MENU_RATIO` | 0.5 | Proporsi minimum menu. |
| `WEBSOCKET_PUSH_SECONDS` | 5 | Wajib 5 detik untuk bukti materi WebSocket. |
| `MAX_RETRY` | 3 | Jumlah retry setelah percobaan awal. |
| `RETRY_BASE_DELAY_SECONDS` | 1 | Jeda awal; contoh 1, 2, 4 detik. |

## 3. Hal yang perlu diputuskan sebelum implementasi final

1. **Durasi payment session:** rancangan menggunakan contoh 5 menit. Konfirmasi apakah tetap 5 menit atau configurable per organisasi/cabang.
2. **Durasi booking:** contoh default 120 menit. Tentukan apakah tiap cabang dapat memiliki durasi berbeda.
3. **Jam operasional cabang:** belum ditetapkan skemanya. Putuskan apakah booking di luar jam operasional ditolak dan bagaimana hari libur ditangani.
4. **Kebijakan pembatalan:** kapan pelanggan boleh membatalkan booking confirmed; tidak ada refund karena pembayaran simulasi, tetapi aturan pembatalan tetap perlu jelas.
5. **Payment retry:** tabel `payments` mendukung riwayat satu booking memiliki banyak payment attempt. Putuskan apakah attempt baru diizinkan setelah `FAILED`, berapa maksimum attempt, dan apakah deadline baru atau deadline booking yang sama digunakan. MVP dapat membatasi satu sesi aktif pada satu waktu.
6. **Simulasi gagal:** putuskan apakah `FAILED` membiarkan booking tetap pending sampai deadline atau langsung membatalkan booking. Jangan pilih tanpa persetujuan; opsi default rancangan adalah payment failed tidak mengonfirmasi booking dan pending tidak memblokir meja.
7. **Konflik saat simulasi sukses:** rekomendasi status payment `REJECTED`, booking `REJECTED`; konfirmasi kedua tidak berhasil. Pastikan representasi enum konsisten dengan kode.
8. **Status meja cleaning:** putuskan apakah cleaning memblokir semua slot hingga staff menyelesaikan cleaning atau hanya status saat ini.
9. **No-show:** belum ada kebijakan jika pelanggan confirmed tidak datang. Tentukan grace period dan siapa yang dapat menandai no-show.
10. **Membership dan multi-role:** desain awal mengasumsikan user punya satu membership/role per cabang (`UNIQUE(user_id, branch_id)`). Jika satu user bisa memiliki beberapa role pada satu cabang, ubah model.
11. **Zona waktu:** cabang punya `timezone`. Putuskan strategi penyimpanan waktu (disarankan UTC pada DB dan konversi ke timezone cabang pada UI).
12. **AI Evaluator:** aturan/rubrik penilaian ulasan simulasi belum ditentukan; output harus tetap sesuai `GradingSummary`.
13. **Redis:** direkomendasikan untuk integrasi proses/instance; untuk demo satu instance dapat diputuskan setelah menilai kompleksitas.
14. **Lokasi cabang:** alamat dan filter lokasi diperlukan; geocoding/map/rekomendasi rute bukan bagian inti saat ini.
15. **Review policy:** tentukan apakah hanya booking `COMPLETED` yang boleh memberi ulasan (ini adalah rekomendasi desain).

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
