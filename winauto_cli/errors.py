class WinAutoCliError(Exception):
    """Base exception for CLI failures."""


class ElementResolutionError(WinAutoCliError):
    """Raised when an element cannot be resolved."""


class ActionExecutionError(WinAutoCliError):
    """Raised when an action fails on a resolved element."""


class AssertionExecutionError(WinAutoCliError):
    """Raised when an assertion fails."""
