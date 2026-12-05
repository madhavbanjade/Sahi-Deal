"""Errors the db layer raises in place of driver exceptions.

Repositories translate the IntegrityErrors callers need to react to into these, so services can
handle them without importing SQLAlchemy or asyncpg. The db layer never imports `services`.
"""


class UniqueViolationError(Exception):
    """An insert or update broke a unique constraint; `constraint` is its name."""

    def __init__(self, constraint: str) -> None:
        self.constraint = constraint
        super().__init__(f"unique constraint violated: {constraint}")
