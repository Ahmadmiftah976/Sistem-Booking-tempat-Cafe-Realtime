# CafeSeat — Use Case Diagram & Class Diagram

Dokumen ini melengkapi kebutuhan dokumentasi Software Engineering (Bagian H `SOAL FP PEMLAN.pdf`):
- PRD: [`docs/01-requirements.md`](01-requirements.md)
- ERD: [`docs/05-data-model-and-erd.md`](05-data-model-and-erd.md)
- API Documentation: [`docs/06-api-contract.md`](06-api-contract.md) dan Swagger `/docs`

## 1. Use Case Diagram

Diagram berikut menggambarkan hubungan antara aktor utama (**Guest**, **Customer**, **Staff**, **Branch Admin**, dan **Owner**) dengan fungsi utama aplikasi CafeSeat.

```mermaid
flowchart LR
    Guest([Guest])
    Customer([Customer])
    Staff([Staff])
    Admin([Branch Admin])
    Owner([Owner])

    subgraph CafeSeat["Sistem CafeSeat"]
        UC1["Lihat Daftar Cabang & Menu"]
        UC2["Cek Ketersediaan Meja (Slot Waktu)"]
        UC3["Bandingkan Halaman /csr dan /ssr"]
        UC4["Registrasi & Login Akun"]
        UC5["Buat Booking (Menu >= ceil(kapasitas/2))"]
        UC6["Simulasi Pembayaran & Konfirmasi"]
        UC7["Lihat Detail & Riwayat Booking"]
        UC8["Evaluasi Ulasan (AI Evaluator Simulasi)"]
        UC9["Monitoring Realtime (WebSocket & Heartbeat)"]
        UC10["Check-in / Check-out / Kelola Booking"]
        UC11["CRUD Meja & Menu Cabang"]
        UC12["Lihat Laporan Cabang & Audit Log"]
        UC13["Kelola Organisasi, Cabang & Membership"]
    end

    Guest --> UC1
    Guest --> UC2
    Guest --> UC3
    Guest --> UC4

    Customer --> UC1
    Customer --> UC2
    Customer --> UC4
    Customer --> UC5
    Customer --> UC6
    Customer --> UC7
    Customer --> UC8

    Staff --> UC4
    Staff --> UC9
    Staff --> UC10

    Admin --> UC4
    Admin --> UC9
    Admin --> UC10
    Admin --> UC11
    Admin --> UC12

    Owner --> UC4
    Owner --> UC9
    Owner --> UC10
    Owner --> UC11
    Owner --> UC12
    Owner --> UC13
```

## 2. Class Diagram (Interface, Abstract Class & SOLID)

Diagram berikut memetakan kelas, atribut, method, interface/abstract class, dan penerapan prinsip SOLID pada modul inti backend (`audit_log.py`, `ai_evaluator.py`, `retry_fallback.py`, `audit_repository.py`, dan `booking_errors.py`).

```mermaid
classDiagram
    direction TB

    class LogEntry {
        <<namedtuple / immutable>>
        +str ip_address
        +str endpoint
        +int status_code
    }

    class ILogTracker {
        <<abstract / ABC>>
        +record_log(entry: LogEntry) None*
        +get_frequency_by_status() dict~int, int~*
    }

    class MemoryLogTracker {
        -Counter~int~ _status_counts
        -defaultdict~int, list~ _endpoints_by_status
        -set~str~ _unique_ips
        -deque _history
        -int _total_requests
        +record_log(entry: LogEntry) None
        +get_frequency_by_status() dict~int, int~
        +get_endpoints_by_status() dict~int, list~
        +get_unique_ips() list~str~
        +summary() dict~str, Any~
    }

    class IAuditRepository {
        <<abstract / ABC>>
        +save(entry: LogEntry, action: str, user_id: UUID | None) None*
        +list_recent(limit: int) list~dict~*
    }

    class SqlAlchemyAuditRepository {
        -Session session
        +save(entry: LogEntry, action: str, user_id: UUID | None) None
        +list_recent(limit: int) list~dict~
    }

    class GradingSummary {
        <<Pydantic BaseModel>>
        +Literal~A,B,C,D~ grade
        +float similarity_score
        +str notes
    }

    class IAIEvaluator {
        <<abstract / ABC>>
        +evaluate(review_text: str) GradingSummary*
    }

    class MockAIEvaluator {
        -_POSITIVE tuple~str~
        -_NEGATIVE tuple~str~
        +evaluate(review_text: str) GradingSummary
    }

    class KeywordAIEvaluator {
        +evaluate(review_text: str) GradingSummary
    }

    class ResilientAIEvaluator {
        +IAIEvaluator evaluator
        +int max_retries
        +tuple~float~ delays
        +Callable sleep_fn
        +str service_name
        +Path log_file_path
        +evaluate_with_fallback(review_text: str) dict~str, Any~
    }

    class TransientServiceError {
        +int | None status_code
    }

    class DomainError {
        +int status_code
        +str code
        +str message
    }

    class TableNotFoundError
    class TableCapacityExceededError
    class MinimumMenuNotMetError
    class TableUnavailableError
    class PaymentExpiredError
    class BookingStateError
    class BranchAccessDeniedError
    class DuplicateBookingConflictError

    ILogTracker <|.. MemoryLogTracker : implements (OCP/LSP)
    ILogTracker ..> LogEntry : records
    IAuditRepository <|.. SqlAlchemyAuditRepository : implements (DIP)
    IAuditRepository ..> LogEntry : persists

    IAIEvaluator <|.. MockAIEvaluator : implements (OCP/LSP)
    IAIEvaluator <|.. KeywordAIEvaluator : implements (OCP/LSP)
    IAIEvaluator ..> GradingSummary : returns validated output
    ResilientAIEvaluator o-- IAIEvaluator : depends on abstraction (DIP)
    ResilientAIEvaluator ..> TransientServiceError : retries transient only
    ResilientAIEvaluator ..> GradingSummary : fallback output

    DomainError <|-- TableNotFoundError
    DomainError <|-- TableCapacityExceededError
    DomainError <|-- MinimumMenuNotMetError
    DomainError <|-- TableUnavailableError
    DomainError <|-- PaymentExpiredError
    DomainError <|-- BookingStateError
    DomainError <|-- BranchAccessDeniedError
    DomainError <|-- DuplicateBookingConflictError
```

### Ringkasan Penerapan Prinsip SOLID

- **SRP (Single Responsibility):** `MemoryLogTracker` hanya mengagregasi log di memori; `SqlAlchemyAuditRepository` hanya mengurus persistensi DB; `MockAIEvaluator` hanya mengevaluasi ulasan simulasi; `ResilientAIEvaluator` hanya mengurus retry, backoff, fallback, dan logging JSON.
- **OCP (Open/Closed):** Menambahkan evaluator baru cukup dengan membuat subclass `IAIEvaluator` baru (seperti `KeywordAIEvaluator`) tanpa mengubah `ResilientAIEvaluator`.
- **LSP (Liskov Substitution):** `MockAIEvaluator` dan `KeywordAIEvaluator` dapat saling menggantikan sebagai `IAIEvaluator` dengan kontrak output `GradingSummary` yang sama tanpa `isinstance()`.
- **ISP (Interface Segregation):** `ILogTracker` (pencatatan & agregasi log), `IAuditRepository` (persistensi), dan `IAIEvaluator` (evaluasi ulasan) dipisah sesuai kebutuhan masing-masing.
- **DIP (Dependency Inversion):** `ResilientAIEvaluator` menerima abstraksi `IAIEvaluator` melalui constructor injection, bukan membuat instance konkret di dalam kelasnya.
