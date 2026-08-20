"""A data file failed checksum or size verification."""


class DataIntegrityError(Exception):

    def __init__(self, message: str):
        super().__init__(message)
