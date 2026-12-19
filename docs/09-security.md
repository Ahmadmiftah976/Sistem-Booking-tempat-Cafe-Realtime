# 09 — Keamanan Sistem

## 1. Kontrol minimum

1. Validasi semua input di backend menggunakan Pydantic dan business logic.
2. Hash password dengan algoritma password-hashing yang sesuai; jangan simpan plaintext.
3. Terapkan authentication dan authorization berbasis role serta branch scope.
4. Periksa kepemilikan booking dan branch membership pada setiap endpoint operasional.
5. Gunakan SQLAlchemy/parameterized query; jangan merangkai SQL dari input pengguna.
6. Atur CORS hanya untuk origin frontend yang dibutuhkan.
7. Simpan `DATABASE_URL`, `SECRET_TOKEN`, dan konfigurasi sensitif di environment variable.
8. `.env` tidak boleh masuk Git; sediakan `.env.example` tanpa secret asli.
9. Jangan menulis password, token, atau secret ke audit log maupun application log.
10. Tangani error tanpa mengirim stack trace/detail internal kepada client.
11. Terapkan rate limiting, session expiry dan pembatasan request booking.
12. Autentikasi WebSocket dan validasi akses setiap join room cabang.
13. Endpoint simulasi payment hanya aktif di environment demonstrasi dan hanya boleh digunakan pemilik booking/aktor berwenang.
14. Gunakan HTTPS pada deployment.

## 2. Role dan branch scope

Role konseptual:

- `CUSTOMER`
- `STAFF`
- `BRANCH_ADMIN`
- `OWNER`

Semua endpoint operasional harus memeriksa:

- identitas dan status akun;
- role yang dibutuhkan;
- hubungan user ke organisasi/cabang;
- kepemilikan booking untuk tindakan pelanggan;
- apakah resource memang berada dalam cabang yang diminta.

UUID bukan mekanisme otorisasi. Menyembunyikan tombol di frontend juga bukan mekanisme otorisasi.

## 3. Risiko dan mitigasi

| Risiko | Dampak | Mitigasi |
|---|---|---|
| Cross-branch access / IDOR | Pengguna membaca/mengubah booking atau meja cabang lain. | Periksa ownership dan branch membership pada setiap request. |
| Double booking / race condition | Dua pelanggan memperoleh konfirmasi untuk slot yang sama. | Row-level lock, transaksi atomik, cek overlap, idempotency dan test paralel. |
| SQL Injection | Penyerang memanipulasi query. | ORM/parameterized query; hindari SQL string dari input. |
| Password/token bocor | Akun diambil alih atau secret disalahgunakan. | Hash password, environment variable, jangan commit `.env`, redaksi log. |
| XSS | Script berbahaya dijalankan browser pengguna lain. | Escape output, sanitasi komentar bila perlu, CSP dan validasi input. |
| Penyalahgunaan payment simulation | Pengguna mengirim SUCCESS untuk booking orang lain. | Server-side ownership/role validation, idempotency, demo-only endpoint. |
| WebSocket room hijacking | Pengguna subscribe ke cabang yang tidak berhak. | Auth saat handshake, validasi membership dan setiap join room. |
| Spam booking/request | Beban DB/server dan banyak sesi pending. | Rate limit, batas sesi pending per user, idempotency dan expiration worker. |
| Informasi sensitif dalam error/log | Kebocoran data internal. | Error response terkontrol, secret redaction, audit log tanpa token/password. |

## 4. Keamanan simulasi pembayaran

- Endpoint hanya menerima tindakan simulasi, bukan nominal atau status sukses yang dipercaya dari client.
- Backend membaca booking dan payment dari database.
- Backend memeriksa pemilik booking, status, deadline dan slot availability.
- Hasil simulasi hanya valid pada environment demo.
- Jangan menyimpan kartu, rekening, credential gateway, atau data pembayaran nyata.
- Konfirmasi akhir tetap berlangsung melalui service dan transaksi database.

## 5. Audit logging yang aman

Catat event seperti login attempt, booking create, payment simulate, check-in/out, perubahan menu/meja dan error request. Hindari PII berlebihan. Jangan log password, access token, refresh token, `SECRET_TOKEN`, atau seluruh header Authorization.

## 6. WebSocket

WebSocket menggunakan session bearer CafeSeat yang sama, diverifikasi FastAPI saat handshake dan secara berkala selama koneksi. Server tidak mengimplementasikan ulang HMAC. Branch room hanya dapat dimasuki setelah otorisasi API untuk branch aktif. Origin dibatasi oleh `WS_CORS_ORIGINS`; join room dan handshake memiliki rate limit. Log mengandung connection id/branch id dan kategori error, tanpa token. Payload realtime hanya membawa identifier cabang/meja, status availability dan rentang waktu yang diperlukan; bukan booking code, payment id, data pelanggan, maupun credential. Gunakan TLS dan secret environment pada deployment.
