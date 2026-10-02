class DomainError(Exception):
    """Base class for errors raised by validators and services; mapped to HTTP in app.main."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class NotFoundError(DomainError):
    pass


class ConflictError(DomainError):
    pass


class DomainValidationError(DomainError):
    pass


class InvalidConfigurationError(DomainError):
    """Stored configuration is unusable (a server-side problem, not bad client input)."""


class EcuConnectionError(DomainError):
    pass


class EcuCommunicationError(DomainError):
    pass
