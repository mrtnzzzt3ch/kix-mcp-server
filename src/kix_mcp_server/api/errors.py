"""Public errors contain only controlled messages, never remote response bodies."""


class KixError(Exception):
    """A sanitized configuration, transport, authentication or API failure."""
