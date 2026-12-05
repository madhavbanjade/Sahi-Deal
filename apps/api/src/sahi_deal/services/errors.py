"""Domain exceptions raised by services.

Services never import FastAPI. The exception handlers in `main.py` map each class to an HTTP
status code and a `{"detail": ...}` body; the intended status is noted on each class.
"""


class DomainError(Exception):
    """Base class for errors a service reports to its caller. `detail` is safe to show users."""

    default_detail = "Request failed"

    def __init__(self, detail: str | None = None) -> None:
        self.detail = detail if detail is not None else self.default_detail
        super().__init__(self.detail)


class NotAuthenticatedError(DomainError):
    """The request needs a signed-in user (401)."""

    default_detail = "Not authenticated"


class InvalidCredentialsError(NotAuthenticatedError):
    """Email or password is wrong (401). Never says which one."""

    default_detail = "Invalid email or password"


class ForbiddenError(DomainError):
    """Signed in, but not allowed to act on this resource (403)."""

    default_detail = "You are not allowed to do that"


class NotFoundError(DomainError):
    """The requested resource does not exist (404)."""

    default_detail = "Not found"


class ConflictError(DomainError):
    """The change conflicts with existing data, such as a uniqueness constraint (409)."""

    default_detail = "Conflict with existing data"


class EmailTakenError(ConflictError):
    """An account with this email already exists (409)."""

    default_detail = "Email is already registered"
