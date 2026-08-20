export type SolveFor = "shielding" | "tid" | "lifetime";

export interface GridPanel {
  name: string;
  altitudes_km: number[];
  inclinations_deg: number[];
  values: number[][];
}

export interface TidGridResponse {
  solve_for: SolveFor;
  unit: string;
  display_cap: number;
  panels: GridPanel[];
  provenance: Record<string, unknown>;
}

export interface TidGridRequest {
  solve_for: SolveFor;
  model: string;
  target_tid_krad: number;
  shielding_mm: number;
  lifetime_years: number;
}

export interface TidPointResponse {
  altitude_km: number;
  inclination_deg: number;
  shielding_mm: number;
  lifetime_years: number;
  electron_krad: number;
  bremsstrahlung_krad: number;
  trapped_proton_krad: number;
  solar_proton_krad: number;
  total_krad: number;
  provenance: Record<string, unknown>;
}
