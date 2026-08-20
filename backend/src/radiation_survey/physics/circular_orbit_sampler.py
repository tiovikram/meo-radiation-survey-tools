"""Geographic dwell distribution of a circular orbit.

Over a multi-year mission, J2 nodal regression and Earth rotation fully mix
longitude, so the geographic distribution of a circular orbit at inclination
i is uniform in longitude with latitude dwell density

    p(lambda) proportional to  cos(lambda) / sqrt(sin^2 i - sin^2 lambda)

which is exact for a circular orbit (time spent per unit latitude of a
great-circle ground track).  Sampling is deterministic product quadrature
rather than Monte Carlo: latitude nodes are the quantile midpoints of p
(inverse-CDF lambda = asin(sin i * sin(u * pi/2)) at equally spaced u),
crossed with equally spaced longitudes.  Every node carries equal dwell
weight, the South Atlantic Anomaly is sampled in exact proportion to dwell
time, and results are reproducible bit-for-bit with zero sampling variance
-- which matters because the dose solve is nonlinear, so Monte Carlo noise
does not average out across a grid.
"""

import numpy

from radiation_survey.models.orbit_cell import OrbitCell
from radiation_survey.models.orbit_samples import OrbitSamples


class CircularOrbitSampler:

    def __init__(self, latitude_nodes: int, longitude_nodes: int):
        self._latitude_nodes = latitude_nodes
        self._longitude_nodes = longitude_nodes

    def sample(self, cell: OrbitCell) -> OrbitSamples:
        inclination_rad = numpy.radians(max(cell.inclination_deg, 0.01))
        # Quantile midpoints of the dwell CDF: u in (-1, 1)
        u = (numpy.arange(self._latitude_nodes) + 0.5) / self._latitude_nodes * 2.0 - 1.0
        latitudes_rad = numpy.arcsin(
            numpy.sin(inclination_rad) * numpy.sin(u * numpy.pi / 2.0)
        )
        # Longitude midpoints, offset to avoid meridian alignment artifacts.
        longitudes_deg = (
            (numpy.arange(self._longitude_nodes) + 0.5) / self._longitude_nodes * 360.0
        )
        lat_grid, lon_grid = numpy.meshgrid(
            numpy.degrees(latitudes_rad), longitudes_deg, indexing="ij"
        )
        n = lat_grid.size
        return OrbitSamples(
            altitude_km=numpy.full(n, cell.altitude_km),
            latitude_deg=lat_grid.ravel(),
            longitude_deg=lon_grid.ravel(),
            weight=numpy.full(n, 1.0 / n),
        )
