"""One cell of the altitude x inclination survey grid."""

import dataclasses


@dataclasses.dataclass(frozen=True)
class OrbitCell:

    altitude_km: float
    inclination_deg: float
