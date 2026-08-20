"""Orbit-averaged atomic oxygen density via NRLMSIS (pymsis).

Density is averaged over the circular orbit's dwell distribution and over
local time / season: the orbit's (latitude, longitude) quadrature is
evaluated at a spread of universal times and days of year, which sweeps
local solar time and the seasonal thermosphere.  Solar conditions follow
the reference tool's two scenarios (F10.7 / Ap): solar mean 145/15 and
solar max 250/45, held constant (F10.7 = F10.7a).

NRLMSISE-00 (pymsis version=0) is used -- the classic reference model for
AO work -- rather than MSIS2.x.
"""

import numpy

from radiation_survey.models.orbit_samples import OrbitSamples

SCENARIOS = {
    "solar_mean": {"f107": 145.0, "ap": 15.0},
    "solar_max": {"f107": 250.0, "ap": 45.0},
}
_DAYS_OF_YEAR = (80, 172, 264, 355)  # equinoxes and solstices
_UT_HOURS = (0.0, 6.0, 12.0, 18.0)
_MSIS_VERSION = 0  # NRLMSISE-00

EARTH_MU_KM3_S2 = 398600.4418
EARTH_RADIUS_KM = 6371.0


def orbital_velocity_cm_s(altitude_km: float) -> float:
    v_km_s = numpy.sqrt(EARTH_MU_KM3_S2 / (EARTH_RADIUS_KM + altitude_km))
    return float(v_km_s * 1.0e5)


class AtomicOxygenCalculator:

    def average_density_cm3(self, samples: OrbitSamples, scenario: str) -> float:
        """Dwell/local-time/season averaged O density [atoms/cm^3]."""
        import pymsis

        conditions = SCENARIOS[scenario]
        altitude_km = float(samples.altitude_km[0])
        densities = []
        for day_of_year in _DAYS_OF_YEAR:
            for ut_hour in _UT_HOURS:
                date = numpy.datetime64("2003-01-01") + numpy.timedelta64(
                    day_of_year - 1, "D"
                ) + numpy.timedelta64(int(ut_hour * 3600), "s")
                output = pymsis.calculate(
                    date,
                    samples.longitude_deg,
                    samples.latitude_deg,
                    [altitude_km],
                    f107s=[conditions["f107"]],
                    f107as=[conditions["f107"]],
                    aps=[[conditions["ap"]] * 7],
                    version=_MSIS_VERSION,
                )
                oxygen_m3 = numpy.squeeze(output)[..., pymsis.Variable.O]
                # output grid is (lon, lat); dwell weights are uniform over
                # the quadrature nodes, so a plain mean is the dwell average
                densities.append(float(numpy.nanmean(oxygen_m3)))
        return float(numpy.mean(densities)) * 1.0e-6  # m^-3 -> cm^-3
