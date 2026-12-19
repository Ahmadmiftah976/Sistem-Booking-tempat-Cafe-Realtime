# 11 — Strategi Testing dan Acceptance

## 1. Jenis pengujian

| Jenis | Fokus | Alat |
|---|---|---|
| Unit testing | Minimum menu, kapasitas, overlap, status transition, service dan exception. | Pytest |
| Integration testing | Service, repository, PostgreSQL, API, outbox dan worker. | Pytest + test database |
| API/Black-box | Request valid/invalid, HTTP code, CRUD dan otorisasi. | FastAPI TestClient / HTTP client |
| WebSocket | Connect/disconnect, online count, broadcast, push. | Socket.IO client/browser |
| Frontend | Form, countdown, error state, realtime status, CSR/SSR. | Vitest/Jest atau browser test |
| UAT | Kesesuaian alur pelanggan/staff. | Skenario pengguna |
| Performance | Perbandingan rendering dan load time. | Chrome Lighthouse |

## 2. Skenario aturan bisnis

| ID | Skenario | Hasil yang diharapkan |
|---|---|---|
| T-01 | Meja kapasitas 4, guest_count 4. | Lolos validasi kapasitas. |
| T-02 | Meja kapasitas 4, guest_count 5. | Ditolak dengan `TableCapacityExceededError`. |
| T-03 | Kapasitas 4, total menu quantity 1. | Ditolak; minimum 2. |
| T-04 | Kapasitas 4, total quantity 2. | Lolos minimum menu. |
| T-05 | Kapasitas 3, total quantity 1. | Ditolak; `ceil(3/2) = 2`. |
| T-06 | Booking masih `PENDING_PAYMENT`. | Tidak memblokir availability. |
| T-07 | Payment tepat waktu, slot bebas. | Payment `SUCCESS`, booking `CONFIRMED`. |
| T-08 | Pembayaran setelah deadline. | Payment dan booking `EXPIRED`. |
| T-09 | Slot sudah confirmed oleh booking lain. | Konfirmasi kedua ditolak; tidak ada double booking. |
| T-10 | Dua request konfirmasi bersamaan untuk meja/slot sama. | Tepat satu booking berhasil `CONFIRMED`. |

| T-11 | Menu berasal dari cabang lain. | Request ditolak. |
| T-12 | Staff cabang A mengubah meja cabang B. | `403 Forbidden`. |
| T-13 | Booking `CONFIRMED` check-in. | Booking `CHECKED_IN`; label meja `OCCUPIED`. |
| T-14 | Checkout lalu cleaning selesai. | Meja bisa kembali dihitung `AVAILABLE` bila slot bebas dan meja aktif. |
| T-15 | Dua klien pada room cabang sama; satu booking confirmed. | Kedua klien menerima event perubahan. |

Milestone 4 mengimplementasikan test aturan booking/payment yang berlaku pada API/service. Integration test konkurensi memakai dua PostgreSQL session/thread independen pada `cafeseat_test`, bukan mock; worker expiry diuji dua batch worker bersamaan dan pemanggilan ulang.

## 3. Retry/fallback test

| ID | Skenario | Hasil |
|---|---|---|
| RF-01 | Evaluator berhasil pada percobaan awal. | Tidak ada retry; output tervalidasi. |
| RF-02 | Percobaan awal gagal sementara lalu berhasil. | Retry dengan jeda bertambah; fallback tidak aktif. |
| RF-03 | Gagal pada percobaan awal dan tiga retry. | Fallback diaktifkan; hasil diberi `source=fallback`. |
| RF-04 | Fallback lokal memberikan output valid. | Aplikasi tetap berjalan dan structured log tercatat. |

## 4. Pengujian WebSocket

1. Jalankan minimal dua browser/klien.
2. Pastikan online count bertambah saat klien connect.
3. Putuskan satu klien dan pastikan online count berkurang.
4. Konfirmasi booking dan pastikan klien room cabang sama menerima event.
5. Pastikan klien cabang lain tidak menerima event yang tidak berhak diterimanya.
6. Pastikan heartbeat setiap 5 detik dengan timestamp.
7. Test reconnect dan fetch snapshot availability setelah reconnect.

## 5. Pengujian CSR dan SSR

| Metrik | `/csr` | `/ssr` |
|---|---|---|
| First Contentful Paint (FCP) | Isi hasil Lighthouse aktual | Isi hasil Lighthouse aktual |
| Largest Contentful Paint (LCP) | Isi hasil Lighthouse aktual | Isi hasil Lighthouse aktual |
| Performance Score | Isi hasil Lighthouse aktual | Isi hasil Lighthouse aktual |
| Kondisi | Fast 3G | Fast 3G |

Kedua halaman harus menampilkan data pembanding yang setara. Simpan screenshot Lighthouse. Jangan mengisi nilai hipotetis.

## 6. Kriteria penerimaan umum

- Validasi kapasitas dan minimum menu bekerja di backend.
- Booking pending tidak memblokir meja.
- Pembayaran expired tidak dapat dikonfirmasi.
- Konfirmasi booking/payment atomik dan idempotent.
- Tidak ada overlap untuk booking confirmed/checked-in yang sama meja.
- Event realtime hanya dipublikasikan setelah commit dan hanya ke room yang berhak.
- Otorisasi multi-cabang diuji.
- Semua endpoint utama memiliki response dan error handling yang terdokumentasi.
- Seluruh 10 materi praktikum mempunyai bukti implementasi/test.
- Hasil Lighthouse, CI/CD, UAT dan demo merupakan hasil aktual.

## 7. Pelaporan hasil test

Untuk setiap pengujian dokumentasikan:

- ID/nama test.
- Prasyarat dan data uji.
- Langkah atau command.
- Expected result.
- Actual result.
- Status PASS/FAIL/BLOCKED.
- Bukti log/screenshot bila relevan.

Jangan ubah status menjadi PASS sebelum test benar-benar dijalankan.

### Hasil Milestone 5

Backend regression/integration suite: 45 passed pada `cafeseat_test`. Node suite: 3 passed dan satu real Redis E2E scenario dijalankan terpisah dan passed. Skenario nyata meliputi committed booking/payment/outbox, Python Redis publish, Node subscribe, dua client satu branch, isolasi client branch lain, duplicate suppression, retry setelah koneksi gagal, subscriber reconnect, resync REST, presence, dan heartbeat lima detik. `pip check` bersih. `npm audit --omit=dev` tidak dapat mengambil advisori dari registry, sehingga audit dependency belum terverifikasi. Rincian di `docs/20-milestone-5-realtime-websocket.md`.
