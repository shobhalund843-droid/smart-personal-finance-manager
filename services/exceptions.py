"""Domain exceptions for the service layer."""


class ServiceError(Exception):
    """Base error for service-layer failures."""


class AuthError(ServiceError):
    """Raised on authentication or token validation failure."""


class ValidationError(ServiceError):
    """Raised when input data violates business or format rules."""


class NotFoundError(ServiceError):
    """Raised when a resource does not exist or is not owned by the caller."""
