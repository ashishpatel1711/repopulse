class RepoPulseError(Exception):
    """Base exception for all RepoPulse errors."""


class FetchError(RepoPulseError):
    """Raised when fetching a file from a remote source fails."""

    def __init__(self, url: str, message: str, status_code: int | None = None) -> None:
        self.url = url
        self.status_code = status_code
        super().__init__(f"[{status_code or 'NET'}] {url}: {message}")


class RateLimitError(FetchError):
    """Raised when the remote API rate-limits our request."""
