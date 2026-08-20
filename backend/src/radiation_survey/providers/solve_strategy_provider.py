"""Returns the SolveStrategy for a requested solve-for mode."""

from radiation_survey.errors import ModelNotFoundError
from radiation_survey.solvers.solve_strategy import SolveStrategy


class SolveStrategyProvider:

    def __init__(self, strategies: dict):
        """strategies: mapping of solve_for name -> SolveStrategy instance."""
        self._strategies = strategies

    def provide(self, solve_for: str) -> SolveStrategy:
        if solve_for not in self._strategies:
            raise ModelNotFoundError(
                f"Unknown solve_for '{solve_for}'; valid: {sorted(self._strategies)}"
            )
        return self._strategies[solve_for]
