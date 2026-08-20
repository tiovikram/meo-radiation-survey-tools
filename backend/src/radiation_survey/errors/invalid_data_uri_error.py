"""RADIATION_SURVEY_DATA_URI could not be understood by any data store implementation."""


class InvalidDataUriError(Exception):

    def __init__(self, message: str):
        super().__init__(message)
