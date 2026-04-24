class HangarianError(Exception):
    """Base exception for the package."""


class InvalidBitVectorError(HangarianError, ValueError):
    """Raised when a bit vector input has an invalid format or range."""


class EmptyInputError(HangarianError, ValueError):
    """Reserved for callers that want to special-case empty inputs."""


class SolverUnavailableError(HangarianError, RuntimeError):
    """Raised when the configured assignment solver is unavailable."""
