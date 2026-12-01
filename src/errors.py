"""Exceptions shared across modules."""


class LoginRequired(Exception):
    """The Chrome profile isn't logged in and the login can't be completed."""


class FlowError(Exception):
    """The page didn't look as expected. `snapshot` is the label for the debug snapshot."""

    def __init__(self, message: str, snapshot: str) -> None:
        super().__init__(message)
        self.snapshot = snapshot


class HumanCheckPending(FlowError):
    """The site's human check is showing and wasn't completed. The pack was not spent."""
