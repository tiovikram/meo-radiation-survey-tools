"""Petersen (1998) orbit-dependent SEE rate coefficients.

Loads the digitized Figure 11-14 table and interpolates: linear in
inclination, linear in log-altitude, per component.  The proton component
is identically zero above 10000 km -- the paper carries no proton data
there, and interpolating across the gap would invent physics the source
does not contain (the reference tool documents the same artifact).
"""

import json

import numpy


class PetersenRateCoefficientTable:

    def __init__(self, table_bytes: bytes):
        document = json.loads(table_bytes)
        self._altitudes_km = numpy.array(document["altitudes_km"], dtype=float)
        self._inclinations_deg = numpy.array(document["inclinations_deg"], dtype=float)
        self._proton = numpy.array(document["proton_coefficient"], dtype=float)
        self._heavy_ion = numpy.array(document["heavy_ion_coefficient"], dtype=float)
        self.provenance = document["provenance"]

    def _interpolate(self, grid: numpy.ndarray, altitude_km: float, inclination_deg: float) -> float:
        altitude = float(numpy.clip(altitude_km, self._altitudes_km[0], self._altitudes_km[-1]))
        inclination = float(
            numpy.clip(inclination_deg, self._inclinations_deg[0], self._inclinations_deg[-1])
        )
        log_altitudes = numpy.log(self._altitudes_km)
        row_upper = int(numpy.searchsorted(log_altitudes, numpy.log(altitude)))
        row_upper = max(1, min(row_upper, len(log_altitudes) - 1))
        row_lower = row_upper - 1
        altitude_fraction = (numpy.log(altitude) - log_altitudes[row_lower]) / (
            log_altitudes[row_upper] - log_altitudes[row_lower]
        )
        column_upper = int(numpy.searchsorted(self._inclinations_deg, inclination))
        column_upper = max(1, min(column_upper, len(self._inclinations_deg) - 1))
        column_lower = column_upper - 1
        inclination_fraction = (inclination - self._inclinations_deg[column_lower]) / (
            self._inclinations_deg[column_upper] - self._inclinations_deg[column_lower]
        )
        low = (
            grid[row_lower, column_lower] * (1 - inclination_fraction)
            + grid[row_lower, column_upper] * inclination_fraction
        )
        high = (
            grid[row_upper, column_lower] * (1 - inclination_fraction)
            + grid[row_upper, column_upper] * inclination_fraction
        )
        return float(low * (1 - altitude_fraction) + high * altitude_fraction)

    def proton(self, altitude_km: float, inclination_deg: float) -> float:
        return self._interpolate(self._proton, altitude_km, inclination_deg)

    def heavy_ion(self, altitude_km: float, inclination_deg: float) -> float:
        return self._interpolate(self._heavy_ion, altitude_km, inclination_deg)

    def total(self, altitude_km: float, inclination_deg: float) -> float:
        return self.proton(altitude_km, inclination_deg) + self.heavy_ion(
            altitude_km, inclination_deg
        )
