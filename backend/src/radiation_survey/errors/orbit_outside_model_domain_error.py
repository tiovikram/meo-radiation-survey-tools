"""Requested orbit lies outside the validity domain of the selected model."""


class OrbitOutsideModelDomainError(Exception):

    def __init__(self, message: str):
        super().__init__(message)
