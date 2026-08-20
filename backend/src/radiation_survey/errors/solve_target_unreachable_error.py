"""No value of the free variable reaches the requested target within physical bounds."""


class SolveTargetUnreachableError(Exception):

    def __init__(self, message: str):
        super().__init__(message)
