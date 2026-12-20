"""Domain errors translated to stable HTTP errors at the presentation boundary."""


class DomainError(Exception):
    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


class TableNotFoundError(DomainError):
    def __init__(self, message: str = "Table not found") -> None:
        super().__init__(404, "TABLE_NOT_FOUND", message)


class TableCapacityExceededError(DomainError):
    def __init__(self, message: str = "Guest count exceeds table capacity") -> None:
        super().__init__(422, "TABLE_CAPACITY_EXCEEDED", message)


class MinimumMenuNotMetError(DomainError):
    def __init__(self, message: str = "Minimum menu quantity not met") -> None:
        super().__init__(422, "MINIMUM_MENU_NOT_MET", message)


class TableUnavailableError(DomainError):
    def __init__(self, message: str = "Table is unavailable for the selected slot") -> None:
        super().__init__(409, "TABLE_UNAVAILABLE", message)


class PaymentExpiredError(DomainError):
    def __init__(self, message: str = "Payment session has expired") -> None:
        super().__init__(409, "PAYMENT_EXPIRED", message)


class BookingStateError(DomainError):
    def __init__(self, message: str = "Invalid booking state transition") -> None:
        super().__init__(409, "BOOKING_STATE_ERROR", message)


class BranchAccessDeniedError(DomainError):
    def __init__(self, message: str = "Branch access denied") -> None:
        super().__init__(403, "BRANCH_ACCESS_DENIED", message)


class DuplicateBookingConflictError(DomainError):
    def __init__(self, message: str = "Table already booked for this time window") -> None:
        super().__init__(409, "DUPLICATE_BOOKING_CONFLICT", message)
