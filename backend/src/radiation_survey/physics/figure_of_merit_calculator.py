"""Petersen SEU Figure of Merit from the four supported data types.

Equations from Petersen, IEEE TNS 45(6) 1998:
  (1) FOM = sigma_HL / L0.25^2
  (2) L0.25 = L0 + W * (0.2877)^(1/s)   [Weibull; 0.2877 = -ln(0.75)]
  (4) FOM = 4.5e4 * sigma_PL            [limiting proton cross section]
  (3) R = C x FOM  inverted for on-orbit data: FOM = R / C_total(orbit)

Cross sections are per device (cm^2), so rates are events per device-day;
the FOM machinery is normalization-agnostic as long as input and output
stay consistent.
"""

_PROTON_TO_FOM = 4.5e4
_QUANTILE_25 = 0.2877  # -ln(0.75)


class FigureOfMeritCalculator:

    def from_proton_cross_section(self, limiting_cross_section_cm2: float) -> float:
        return _PROTON_TO_FOM * limiting_cross_section_cm2

    def from_weibull(
        self,
        limiting_cross_section_cm2: float,
        onset_let: float,
        width: float,
        shape: float,
    ) -> float:
        """onset_let (L0) and width (W) in MeV cm^2/mg, shape (s) dimensionless."""
        let_at_quarter = onset_let + width * _QUANTILE_25 ** (1.0 / shape)
        return limiting_cross_section_cm2 / let_at_quarter**2

    def from_on_orbit_rate(self, events_per_day: float, total_coefficient: float) -> float:
        if total_coefficient <= 0.0:
            raise ValueError(
                "Reference orbit has zero rate coefficient; choose an orbit "
                "inside the table's domain"
            )
        return events_per_day / total_coefficient
