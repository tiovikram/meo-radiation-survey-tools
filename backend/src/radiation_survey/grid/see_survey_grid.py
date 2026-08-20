"""SEE tool grids, matching the reference tool's panels.

Coarser than the TID grids: the Petersen figures resolve four inclinations,
and the reference tool prints the same four rows.
"""

from radiation_survey.grid.survey_grid import SurveyGrid

SEE_INCLINATIONS_DEG = (0.0, 30.0, 60.0, 90.0)

SEE_LEO_GRID = SurveyGrid(
    "leo",
    (200.0, 300.0, 400.0, 500.0, 600.0, 700.0, 800.0, 900.0, 1000.0, 2000.0),
    SEE_INCLINATIONS_DEG,
)
SEE_MEO_GEO_GRID = SurveyGrid(
    "meo_geo",
    (3000.0, 4000.0, 5000.0, 6000.0, 7000.0, 8000.0, 9000.0, 10000.0,
     20000.0, 30000.0, 35800.0),
    SEE_INCLINATIONS_DEG,
)
