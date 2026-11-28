"""Public errors contain only controlled messages, never remote response bodies."""


class KixError(Exception):
    """A sanitized configuration, transport, authentication or API failure."""


class KixHTTPError(KixError):
    """Controlled message plus status for distinguishing denied access from session loss."""

    def __init__(self, message: str, status_code: int):
        super().__init__(message)
        self.status_code = status_code
