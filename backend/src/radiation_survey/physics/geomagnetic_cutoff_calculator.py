"""Geomagnetic attenuation of solar protons via the Stormer cutoff.

Vertical-incidence Stormer cutoff rigidity for a dipole in terms of
McIlwain L (Smart and Smart & Shea convention):

    R_c [GV] = 15.96 / L^2

A proton of kinetic energy T [MeV] has rigidity

    R [GV] = sqrt(T * (T + 2 * m_p c^2)) / 1000        (m_p c^2 = 938.272 MeV)

The orbit-averaged exposure factor at energy E is the dwell-weighted
fraction of the orbit where R(E) exceeds the local cutoff.  This is the
plain Stormer treatment (no magnetotail suppression or storm-time
relaxation), which is the standard first-order approach; it is exact at the
two ends (GEO/high L: full exposure, deep LEO low inclination: full
shielding).
"""

import numpy

from radiation_survey.models.magnetic_coordinates import MagneticCoordinates

_PROTON_REST_MASS_MEV = 938.272
_STORMER_CONSTANT_GV = 15.96


class GeomagneticCutoffCalculator:

    def exposure_factors(
        self, coordinates: MagneticCoordinates, energy_grid_mev: numpy.ndarray
    ) -> numpy.ndarray:
        """Fraction of dwell time exposed, per energy in ``energy_grid_mev``."""
        l_values = numpy.asarray(coordinates.mcilwain_l, dtype=numpy.float64)
        weights = numpy.asarray(coordinates.weight, dtype=numpy.float64)
        valid = numpy.isfinite(l_values) & (l_values > 0.0)
        l_values, weights = l_values[valid], weights[valid]
        if len(l_values) == 0:
            return numpy.ones_like(energy_grid_mev)
        weights = weights / weights.sum()

        cutoff_gv = _STORMER_CONSTANT_GV / l_values**2
        energy = numpy.asarray(energy_grid_mev, dtype=numpy.float64)
        rigidity_gv = numpy.sqrt(energy * (energy + 2.0 * _PROTON_REST_MASS_MEV)) / 1000.0
        exposed = rigidity_gv[:, None] > cutoff_gv[None, :]
        return exposed @ weights
