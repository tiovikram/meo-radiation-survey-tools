"""Application settings read once from the environment at composition time."""

import dataclasses
import os


@dataclasses.dataclass(frozen=True)
class ApplicationSettings:

    data_uri: str
    local_cache_directory: str
    allowed_origins: tuple[str, ...]

    @staticmethod
    def from_environment() -> "ApplicationSettings":
        data_uri = os.environ.get("RADIATION_SURVEY_DATA_URI", "")
        if not data_uri:
            raise ValueError(
                "RADIATION_SURVEY_DATA_URI is not set. Point it at the data "
                "directory (e.g. file:///abs/path/to/data or s3://bucket/prefix)."
            )
        local_cache_directory = os.environ.get(
            "RADIATION_SURVEY_LOCAL_CACHE", "/tmp/radiation-survey-cache"
        )
        origins = os.environ.get("RADIATION_SURVEY_ALLOWED_ORIGINS", "")
        allowed_origins = tuple(o.strip() for o in origins.split(",") if o.strip())
        return ApplicationSettings(
            data_uri=data_uri,
            local_cache_directory=local_cache_directory,
            allowed_origins=allowed_origins,
        )
