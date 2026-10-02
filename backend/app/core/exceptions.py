# =====================================================
# Domain errors are raised by validators and services.
# They are mapped to HTTP responses in app.main.
# =====================================================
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


class EcuNotConnectedError(ConflictError):
    pass


class EcuCommunicationError(DomainError):
    pass


# =====================================================
# UART link errors come from the transport layer and are translated by EcuService.
# They must not subclass DomainError, so they never reach the HTTP handler untranslated.
# =====================================================
class UartError(Exception):
    pass


class UartConnectError(UartError):
    pass


class UartNotConnectedError(UartError):
    pass


class UartWriteError(UartError):
    pass
