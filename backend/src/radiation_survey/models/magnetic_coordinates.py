"""McIlwain L and B/B0 for a set of orbit sample points."""

import dataclasses

import numpy


@dataclasses.dataclass(frozen=True)
class MagneticCoordinates:

    mcilwain_l: numpy.ndarray
    b_over_b0: numpy.ndarray
    weight: numpy.ndarray
