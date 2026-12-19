# 07 — Realtime Monitoring dan WebSocket

## 1. Tujuan

Pelanggan dan pengelola harus melihat perubahan booking/meja pada cabang yang sedang dipantau tanpa me-refresh halaman. Implementasi praktikum juga harus menunjukkan timestamp, jumlah klien aktif, connect/disconnect, server push otomatis setiap 5 detik dan dua klien yang berkomunikasi.

## 2. Teknologi dan topologi

- Client: JavaScript pada browser.
- WebSocket server: Node.js + Socket.IO atau WebSocket.
- Backend sumber perubahan bisnis: Python/FastAPI.
- Message broker: Redis Pub/Sub direkomendasikan untuk meneruskan event antarproses/instance.
- Event source: transactional outbox PostgreSQL.

## 3. Room cabang dan otorisasi

Room menggunakan format:

```text
branch:<branch_id>
```

Aturan:

1. Client mengirim token saat handshake atau proses autentikasi Socket.IO.
2. Server memvalidasi identitas token.
3. Server memeriksa apakah pengguna boleh melihat cabang yang diminta.
4. Baru setelah lolos, client diizinkan join room.
5. Pemilik dapat subscribe ke beberapa cabang setelah server memverifikasi hubungan organisasi dan hak aksesnya.
6. Jangan percaya `branch_id` dari browser tanpa pemeriksaan akses.
7. Klien cabang lain tidak boleh menerima event privat cabang yang tidak menjadi haknya.

## 4. Event yang disarankan

| Event | Pemicu | Payload minimum |
|---|---|---|
| `TABLE_AVAILABILITY_CHANGED` | Booking confirmed, dibatalkan, atau slot berubah. | `branch_id`, `table_id`, `derived_status`, `start_at`, `end_at`, `timestamp`. |
| `BOOKING_CONFIRMED` | Payment sukses dan booking confirmed. | `booking_id`, `table_id`, `branch_id`, `booking_code`, `timestamp`. |
| `BOOKING_EXPIRED` | Deadline pembayaran terlewati. | `booking_id`, `payment_id`, `timestamp`. |
| `TABLE_OCCUPIED` | Staff check-in. | `branch_id`, `table_id`, `booking_id`, `timestamp`. |
| `TABLE_AVAILABLE` | Checkout dan cleaning selesai. | `branch_id`, `table_id`, `timestamp`. |
| `ONLINE_COUNT` | Client connect/disconnect. | `branch_id`/room, `online_count`, `timestamp`. |
| `SERVER_HEARTBEAT` | Server push setiap 5 detik. | `timestamp`, `server_status`, `online_count`. |

## 5. Contoh payload event

```json
{
  "event_id": "b2e1c7c0-0000-0000-0000-000000000001",
  "event": "TABLE_AVAILABILITY_CHANGED",
  "branch_id": "branch-001",
  "table_id": "table-A01",
  "status": "RESERVED",
  "start_at": "2026-12-18T12:00:00+08:00",
  "end_at": "2026-12-18T14:00:00+08:00",
  "timestamp": "2026-12-18T11:00:00+08:00"
}
```

`event_id` digunakan untuk deduplication jika event dipublikasikan ulang. Payload realtime tidak boleh berisi password, token, informasi pembayaran sensitif, atau data pribadi yang tidak diperlukan.

## 6. Transactional outbox

Masalah: backend bisa berhasil commit booking/payment, tetapi proses kirim WebSocket gagal. Database sudah berubah sedangkan browser tidak mendapat event.

Pola outbox:

1. Dalam transaksi yang sama, backend menyimpan perubahan booking/payment dan baris `realtime_outbox`.
2. Commit transaksi.
3. Worker membaca outbox yang `published_at IS NULL`.
4. Worker mem-publish event ke Redis Pub/Sub (jika digunakan).
5. WebSocket server menerima event dan broadcast ke room terkait.
6. Worker menandai event telah dipublikasikan.
7. Jika gagal, worker mencatat retry dan mencoba lagi sesuai kebijakan.

Konsumen harus idempotent/dapat mengabaikan event dengan `event_id` yang sudah diproses. Jangan broadcast sebelum commit.

## 7. Server push dan online count

- Server mengirim heartbeat setiap 5 detik tanpa menunggu pesan dari client.
- Pesan mencakup timestamp, status server dan online count.
- Counter koneksi bertambah ketika client connect dan berkurang ketika disconnect.
- Tentukan dengan jelas apakah online count dihitung per socket connection atau per unique authenticated user; pilih satu definisi dan gunakan konsisten.
- Untuk tugas, halaman monitoring menampilkan online count, riwayat pesan, auto push dan status koneksi.

## 8. Perilaku frontend

- Tampilkan indikator `CONNECTED`, `RECONNECTING`, atau `DISCONNECTED`.
- Saat terputus, lakukan reconnect dengan kebijakan yang wajar.
- Ketika reconnect berhasil, fetch snapshot availability terbaru melalui REST API sebelum mengandalkan event incremental, karena client mungkin melewatkan event saat offline.
- Sediakan fallback refresh/polling terbatas jika koneksi WebSocket terputus.
- Filter event sesuai branch, rentang waktu, dan meja yang sedang ditampilkan.

## 9. Skenario pengujian

1. Buka minimal dua browser/klien.
2. Pastikan online count bertambah ketika keduanya terhubung.
3. Putuskan satu klien dan pastikan online count berkurang.
4. Konfirmasi booking dan pastikan klien pada room cabang yang sama menerima event.
5. Pastikan klien cabang lain tidak menerima event privat.
6. Pastikan server push berjalan setiap 5 detik dan memiliki timestamp.
7. Simulasikan worker publish gagal, lalu pastikan outbox mencoba ulang dan event dapat dipublikasikan setelah pulih.

## 10. Implementasi saat ini

- Server Socket.IO Node.js berjalan pada port 3001; room menggunakan `branch:<uuid>`. Client mengirim bearer token pada handshake dan setiap join diotorisasi melalui endpoint FastAPI.
- Backend worker membaca `realtime_outbox` memakai `FOR UPDATE SKIP LOCKED`, memvalidasi envelope, mengirim melalui Redis channel `cafeseat:realtime:events`, dan menyimpan retry/backoff bila publish gagal.
- Pengiriman outbox bersifat at-least-once. Node melakukan deduplikasi event id terbatas di memori; Redis Pub/Sub tidak menyimpan pesan untuk subscriber offline.
- Heartbeat dikirim setiap 5 detik kepada room yang memiliki koneksi. Presence menghitung socket aktif dan unique authenticated users, tetapi hanya dalam satu proses.
- Saat reconnect, Socket.IO menyambung ulang client; authorization room diperiksa lagi pada join dan secara berkala. Client harus refresh snapshot availability via REST.
- Endpoint realtime sesi/branch ada di `docs/06-api-contract.md`; test nyata dan batasan Redis lokal dicatat di `docs/20-milestone-5-realtime-websocket.md`.
