import type { GridPanel } from "@/types/tid";

export type SeeDataType = "proton_xs" | "weibull" | "on_orbit" | "manual_fom";

export interface SeeGridRequest {
  data_type: SeeDataType;
  shielding_mm: number;
  limiting_proton_xs_cm2: number;
  weibull_limiting_xs_cm2: number;
  weibull_onset_let: number;
  weibull_width: number;
  weibull_shape: number;
  on_orbit_events_per_day: number;
  on_orbit_altitude_km: number;
  on_orbit_inclination_deg: number;
  manual_fom: number;
}

export interface SeeGridResponse {
  data_type: SeeDataType;
  figure_of_merit: number;
  unit: string;
  panels: GridPanel[];
  provenance: Record<string, unknown>;
}
