# 10 — Pemetaan Sepuluh Materi Praktikum

Seluruh materi berikut adalah persyaratan proyek akhir. Setiap materi harus benar-benar diimplementasikan, diintegrasikan dan dibuktikan, bukan hanya disebut dalam dokumentasi.

## Materi 1 — Python Immutable Data Structure & Audit Log

Tujuan: mencatat, mengelompokkan dan menganalisis aktivitas aplikasi.

Implementasi wajib:

- `LogEntry` memakai `namedtuple` immutable dengan field `ip_address`, `endpoint`, `status_code` (integer).
- `ILogTracker` memakai `abc.ABC` dan abstract method `record_log(entry)` serta `get_frequency_by_status()`.
- `MemoryLogTracker` mengimplementasikan interface.
- `Counter` menghitung frequency status code, minimal 200, 404 dan 500.
- `defaultdict(list)` mengelompokkan endpoint berdasarkan status code.
- `set` menyimpan IP unik.
- Audit terintegrasi dengan aktivitas penting.
- Hasil ditampilkan: total request, jumlah per status, daftar endpoint/status, IP unik dan riwayat aktivitas.
- Persistensi permanen menggunakan repository tabel `audit_logs`; tracker memory hanya demonstrasi struktur data.

Jangan mencatat password, token atau secret.

## Materi 2 — Lima Prinsip SOLID

| Prinsip | Penerapan CafeSeat |
|---|---|
| SRP | `BookingService`, `AvailabilityService`, `PaymentService`, `Repository`, `ReportGenerator` punya tanggung jawab terpisah. |
| OCP | `IPaymentService` dan implementasi simulasi dapat diperluas tanpa mengubah logika utama. |
| LSP | Semua implementasi payment mematuhi kontrak hasil dan exception sehingga bisa dipakai oleh pemanggil yang sama. |
| ISP | Pisahkan `ILogTracker`, `IReportGenerator`, `IDataExporter`, `IPaymentService`, `IAIEvaluator`. |
| DIP | Service menerima repository dan interface melalui constructor injection. |

Bukti minimum: minimal satu interface, minimal dua implementasi konkret, tambah implementasi tanpa mengubah logika utama, test pemanggil yang sama, dan dependency injection.

## Materi 3 — Git Version Control & Environment Configuration

Git workflow yang diminta:

```bash
git init
git branch -M main
git add .
git commit -m "chore: initial CafeSeat project"

git checkout -b feat/audit-log
# implement audit log
git add .
git commit -m "feat: add audit log"

git checkout main
git merge --no-ff feat/audit-log -m "merge: audit log"
git tag v1.0.0
```

Branch fitur lain yang disarankan: `feat/authentication`, `feat/database`, `feat/booking`, `feat/payment-simulation`, `feat/websocket`, `feat/ai-evaluator`, `feat/csr-ssr`.

`.gitignore` minimal mengabaikan `.venv/`, `__pycache__/`, `*.pyc`, `.env`, `node_modules/`, `dist/`, `build/`, `logs/*.log` dan file lokal yang tidak perlu di-commit.

`.env.example` dapat memuat nama variabel berikut tanpa secret asli:

```dotenv
DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/cafeseat
SECRET_TOKEN=replace-with-local-secret
ACCESS_TOKEN_EXPIRE_MINUTES=30
PAYMENT_SESSION_DURATION_MINUTES=5
WEBSOCKET_URL=ws://localhost:3001
REDIS_URL=redis://localhost:6379/0
```

Gunakan `python-dotenv`. Jangan tampilkan isi rahasia. Bukti: screenshot repo, commit, branch, merge, tag, `.gitignore` dan `.env.example`.

## Materi 4 — Layered Architecture & Error Handling

Pisahkan:

- `presentation`: menerima input, request/response, auth, menangkap domain error.
- `business_logic`: aturan bisnis dan service.
- `data_access`: CRUD dan persistensi ORM.

Custom exception yang disarankan:

- `TableNotFoundError`
- `TableCapacityExceededError`
- `MinimumMenuNotMetError`
- `TableUnavailableError`
- `PaymentExpiredError`
- `BookingStateError`
- `BranchAccessDeniedError`
- `DuplicateBookingConflictError`

Tangkap domain error di presentation, tampilkan pesan informatif, bedakan validasi/bisnis/sistem, dan hindari unhandled exception.

## Materi 5 — Database Design & Integration

- PostgreSQL + SQLAlchemy.
- ERD dengan PK/FK, relasi dan constraint.
- Model ORM dan migration Alembic.
- Konfigurasi database dari environment variable.
- CRUD nyata pada database relasional.
- Integrasi dengan fitur utama, REST API, layered architecture, dashboard/laporan dan audit log.
- Test create/read/update/delete, foreign key, missing/invalid data dan integritas transaksi.
- List/dictionary memory tidak boleh menggantikan database proyek akhir.

## Materi 6 — REST API & Validasi Pydantic dengan FastAPI

- Endpoint POST dengan request schema Pydantic.
- `guest_count` integer positif; waktu valid; `items` tidak kosong; quantity positif.
- Schema validation dilakukan oleh Pydantic; aturan lintas entitas/kapasitas/menu dilakukan oleh business logic.
- Data valid disimpan ke database; POST create mengembalikan 201.
- GET mengambil data dari database dan mengembalikan 200.
- Implementasikan PUT/PATCH/DELETE sesuai CRUD.
- Swagger dapat diakses pada `/docs`.
- Uji valid request, field kosong, tipe salah, batas nilai dan duplikasi bila relevan.

## Materi 7 — AI Evaluator dengan Pydantic dan Abstract Interface

Fitur: evaluasi simulasi terhadap ulasan pelanggan. Evaluator **tidak** memutuskan sah/tidaknya booking atau payment.

Schema:

```python
class GradingSummary(BaseModel):
    grade: Literal["A", "B", "C", "D"]
    similarity_score: float = Field(ge=0.0, le=1.0)
    notes: str
```

Implementasikan:

- `IAIEvaluator(ABC)` dengan kontrak `evaluate(review_text)`.
- `MockAIEvaluator` yang menghasilkan output simulasi.
- Validasi hasil dengan Pydantic.
- Service memanggil evaluator melalui interface/dependency injection.
- Test output valid, invalid dan pergantian implementasi.
- Tandai hasil sebagai simulasi, bukan penilaian AI produksi.

## Materi 8 — Retry, Exponential Backoff & Fallback

Gunakan pada layanan evaluator atau layanan pendukung yang dapat gagal sementara.

- Maksimal tiga retry setelah percobaan awal.
- Jeda contoh: retry 1 = 1 detik, retry 2 = 2 detik, retry 3 = 4 detik.
- Retry hanya untuk transient failure (timeout, HTTP 503); jangan retry validasi permanen.
- Setelah retry habis, gunakan fallback lokal dan tandai `source="fallback"`.
- Structured JSON log minimal memuat `timestamp`, `service_name`, `attempt_number`, `attempt_status`, `error_info`, `fallback_activated`.
- Uji berhasil awal, gagal sementara lalu berhasil, gagal sampai retry habis, fallback menghasilkan output.

## Materi 9 — WebSocket & Real-Time Monitoring

Gunakan JavaScript + Node.js dengan WebSocket/Socket.IO.

Wajib menunjukkan:

- Timestamp pesan.
- Jumlah klien aktif.
- Update online count saat connect/disconnect.
- Server push otomatis tiap 5 detik.
- Halaman monitoring menampilkan online count, riwayat pesan, data otomatis dan status koneksi.
- Minimal dua browser/klien yang terhubung bersamaan.
- Integrasi event perubahan meja/booking dari backend.

## Materi 10 — CSR, SSR & Lighthouse

- `/csr`: server mengirim HTML awal; browser fetch data utama via API; tampilkan loading/error state.
- `/ssr`: server menyiapkan HTML beserta data utama sebelum dikirim.
- Kedua halaman menampilkan informasi yang sebanding.
- Uji keduanya menggunakan Chrome Lighthouse pada Fast 3G.
- Catat FCP, LCP dan Performance Score.
- Simpan screenshot Lighthouse dan analisis perbedaan.
- Angka hasil harus berasal dari test aktual, bukan perkiraan.

## Catatan integrasi

Sepuluh materi bukan fitur yang berdiri sendiri. Audit log harus terkait request/aktivitas; database dipakai oleh API dan dashboard; retry/fallback dapat melindungi evaluator; WebSocket menyampaikan perubahan hasil proses booking; CSR/SSR menampilkan data sistem yang sama.

Materi WebSocket pada milestone ini dibuktikan dengan Socket.IO server dan pengujian dua cabang/client, bukan UI monitoring. Kehadiran beberapa instance memerlukan adapter Socket.IO dan shared presence; belum diklaim tersedia.
