"""A differential particle spectrum on an energy grid."""

import dataclasses

import numpy


@dataclasses.dataclass(frozen=True)
class ParticleSpectrum:

    energy_mev: numpy.ndarray
    differential_flux: numpy.ndarray
    """Orbit-averaged differential flux [cm^-2 s^-1 MeV^-1] or, for
    mission-cumulative solar protons, differential fluence [cm^-2 MeV^-1]."""
