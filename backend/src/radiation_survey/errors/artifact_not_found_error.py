"""Requested precomputed grid artifact does not exist in the data store."""


class ArtifactNotFoundError(Exception):

    def __init__(self, message: str):
        super().__init__(message)
