"""Geographic sample points representing a circular orbit's dwell distribution."""

import dataclasses

import numpy


@dataclasses.dataclass(frozen=True)
class OrbitSamples:

    altitude_km: numpy.ndarray
    latitude_deg: numpy.ndarray
    longitude_deg: numpy.ndarray
    weight: numpy.ndarray
