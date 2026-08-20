"""McIlwain L and B/B0 for orbit sample points via IRBEM (through spacepy).

The field model matters: the AE8/AP8 maps were built against historical
field models, and evaluating them with a modern epoch shifts the South
Atlantic Anomaly and biases low-Earth dose (AFRL AE9/AP9 Ax8 implementation
report).  IRBEM's convention is followed: Jensen-Cain 1960 for AP8MIN and
GSFC 12/66 (extrapolated to 1970) for AE8MIN, AE8MAX and AP8MAX; the trace
epoch is fixed at 1970-01-01.
"""

import numpy

from radiation_survey.models.magnetic_coordinates import MagneticCoordinates
from radiation_survey.models.orbit_samples import OrbitSamples

_TRACE_EPOCH_ISO = "1970-01-01T00:00:00"
_INTERNAL_FIELD_CODES = {"JC": 2, "GSFC": 3}


class MagneticCoordinateCalculator:

    def __init__(self, internal_field: str):
        if internal_field not in _INTERNAL_FIELD_CODES:
            raise ValueError(
                f"internal_field must be one of {sorted(_INTERNAL_FIELD_CODES)}"
            )
        self._field_code = _INTERNAL_FIELD_CODES[internal_field]
        self.internal_field = internal_field

    def calculate(self, samples: OrbitSamples) -> MagneticCoordinates:
        import spacepy
        import spacepy.coordinates
        import spacepy.irbempy
        import spacepy.time

        # spacepy's get_Lstar spawns a multiprocessing pool when ncpus > 1;
        # the spawned workers race on spacepy's rc-file rewrite at import and
        # deadlock the pool. Batches here are small enough that single-process
        # is also simply faster, and deterministic in containers.
        spacepy.config["ncpus"] = 1

        n = len(samples.latitude_deg)
        positions = numpy.column_stack(
            [samples.altitude_km, samples.latitude_deg, samples.longitude_deg]
        )
        ticks = spacepy.time.Ticktock([_TRACE_EPOCH_ISO] * n, "ISO")
        coords = spacepy.coordinates.Coords(positions, "GDZ", "sph", use_irbem=True)
        coords.ticks = ticks
        result = spacepy.irbempy.get_Lstar(
            ticks, coords, [], extMag="0", options=[0, 0, 0, 0, self._field_code]
        )
        mcilwain_l = numpy.abs(numpy.asarray(result["Lm"]).ravel())
        b_local = numpy.asarray(result["Blocal"]).ravel()
        # AE8/AP8 map lookups require McIlwain's dipole convention
        # B0 = 0.311653 G / L^3 (31165.3 nT), NOT the traced field-line
        # minimum: IRBEM's own fly_in_nasa_aeap1 (AE8_AP8.f) has the
        # Blocal/Bmin line commented out -- "removed to use McIlwain Gmagmo
        # for AP/AE" -- and uses BLOCAL/(31165.3/Lm**3).  Using traced Bmin
        # biased AE8 flux low by ~1.5% at the equator and up to ~10% in the
        # SAA (2026-08-18 audit).
        with numpy.errstate(divide="ignore", invalid="ignore"):
            b0_dipole = numpy.where(
                mcilwain_l > 0.0, 31165.3 / mcilwain_l**3, numpy.nan
            )
            b_over_b0 = b_local / b0_dipole
        return MagneticCoordinates(
            mcilwain_l=mcilwain_l, b_over_b0=b_over_b0, weight=samples.weight
        )
