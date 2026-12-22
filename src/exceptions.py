"""Errors the app can explain to a user without crashing."""


class AppError(Exception):
    """Base error with a message that is safe to show in the interface."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class InvalidRepositoryURLError(AppError):
    """The text in the sidebar is not a usable GitHub repository URL."""


class RepositoryNotFoundError(AppError):
    """GitHub could not find that repository, or it is private."""


class GitHubRateLimitError(AppError):
    """GitHub temporarily refused more requests from this IP address or token."""


class GitHubAPIError(AppError):
    """GitHub answered, but the app could not use that answer."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code
