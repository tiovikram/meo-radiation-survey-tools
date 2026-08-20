"""A required model data file is absent from the data store."""


class DataFileMissingError(Exception):

    def __init__(self, message: str):
        super().__init__(message)
