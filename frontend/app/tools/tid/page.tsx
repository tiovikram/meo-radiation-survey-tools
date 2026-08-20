"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Heatmap from "@/components/heatmap/Heatmap";
import type {
  SolveFor,
  TidGridRequest,
  TidGridResponse,
  TidPointResponse,
} from "@/types/tid";

const SOLVE_LABELS: Record<SolveFor, string> = {
  shielding: "Shielding thickness",
  tid: "Total Ionizing Dose",
  lifetime: "Lifetime",
};

const DEFAULT_SCALE_MAX: Record<SolveFor, number> = {
  shielding: 16,
  tid: 100,
  lifetime: 30,
};

export default function TidToolPage() {
  const [solveFor, setSolveFor] = useState<SolveFor>("shielding");
  const [targetTid, setTargetTid] = useState(100);
  const [shielding, setShielding] = useState(4);
  const [lifetime, setLifetime] = useState(10);
  const [scaleMax, setScaleMax] = useState(16);
  const [data, setData] = useState<TidGridResponse | null>(null);
  const [point, setPoint] = useState<TidPointResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const requestSeq = useRef(0);

  const runSolve = useCallback(async () => {
    const seq = ++requestSeq.current;
    setLoading(true);
    setError(null);
    const body: TidGridRequest = {
      solve_for: solveFor,
      model: "ax8_esp",
      target_tid_krad: targetTid,
      shielding_mm: shielding,
      lifetime_years: lifetime,
    };
    try {
      const response = await fetch("/api/tid/grid", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!response.ok) {
        const detail = await response.json().catch(() => ({}));
        throw new Error(detail.detail ?? `Backend returned ${response.status}`);
      }
      const payload: TidGridResponse = await response.json();
      if (seq === requestSeq.current) setData(payload);
    } catch (err) {
      if (seq === requestSeq.current)
        setError(err instanceof Error ? err.message : String(err));
    } finally {
      if (seq === requestSeq.current) setLoading(false);
    }
  }, [solveFor, targetTid, shielding, lifetime]);

  useEffect(() => {
    void runSolve();
  }, [runSolve]);

  useEffect(() => {
    setScaleMax(DEFAULT_SCALE_MAX[solveFor]);
  }, [solveFor]);

  const inspectCell = useCallback(
    async (altitudeKm: number, inclinationDeg: number) => {
      const response = await fetch("/api/tid/point", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          model: "ax8_esp",
          altitude_km: altitudeKm,
          inclination_deg: inclinationDeg,
          shielding_mm: shielding,
          lifetime_years: lifetime,
        }),
      });
      if (response.ok) setPoint(await response.json());
    },
    [shielding, lifetime],
  );

  const leo = data?.panels.find((p) => p.name === "leo");
  const meoGeo = data?.panels.find((p) => p.name === "meo_geo");

  return (
    <div className="page">
      <aside className="sidebar">
        <h1>🛰️ TID Visualizer</h1>
        <p className="subtitle">
          Ax8-ESP · AE8MAX/AP8MIN + ESP(95%) · SHIELDOSE-2
        </p>

        <div className="field-group">
          <h2>Which variable are you looking for</h2>
          {(Object.keys(SOLVE_LABELS) as SolveFor[]).map((mode) => (
            <label key={mode} className="radio-row">
              <input
                type="radio"
                name="solveFor"
                checked={solveFor === mode}
                onChange={() => setSolveFor(mode)}
              />
              {SOLVE_LABELS[mode]}
            </label>
          ))}
        </div>

        <div className="field-group">
          <h2>Parameters</h2>
          {solveFor !== "tid" && (
            <label className="num-field">
              Target TID limit (kRad)
              <input
                type="number"
                min={1}
                max={10000}
                value={targetTid}
                onChange={(e) => setTargetTid(Number(e.target.value))}
              />
            </label>
          )}
          {solveFor !== "shielding" && (
            <label className="num-field">
              Shielding (mm Al)
              <input
                type="number"
                min={0.1}
                max={60}
                step={0.5}
                value={shielding}
                onChange={(e) => setShielding(Number(e.target.value))}
              />
            </label>
          )}
          {solveFor !== "lifetime" && (
            <label className="num-field">
              Mission lifetime (years)
              <input
                type="number"
                min={1}
                max={99}
                value={lifetime}
                onChange={(e) => setLifetime(Number(e.target.value))}
              />
            </label>
          )}
          <label className="num-field">
            Plot color scale max — {scaleMax}
            <input
              type="range"
              min={1}
              max={solveFor === "tid" ? 999 : 99}
              value={scaleMax}
              onChange={(e) => setScaleMax(Number(e.target.value))}
            />
          </label>
        </div>

        <p className="status-line">
          {loading ? "Computing…" : data ? `Unit: ${data.unit}` : ""}
        </p>
      </aside>

      <main className="content">
        <div className="note">
          This tool is a visual guide to how total ionizing dose requirements
          change between LEO and GEO. Values are capped for readability
          (shielding &gt;99 mm, TID &gt;999 kRad, lifetime &gt;99 years). Only
          circular orbits are shown.
        </div>

        {error && <div className="error-box">{error}</div>}

        {data && leo && meoGeo && (
          <>
            <section className="panel-card">
              <h2>Global Overview</h2>
              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "1fr 1fr",
                  gap: 12,
                  minWidth: 900,
                }}
              >
                <Heatmap
                  panel={leo}
                  unit={data.unit}
                  scaleMax={scaleMax}
                  showValues={false}
                  onCellClick={inspectCell}
                />
                <Heatmap
                  panel={meoGeo}
                  unit={data.unit}
                  scaleMax={scaleMax}
                  showValues={false}
                  onCellClick={inspectCell}
                />
              </div>
            </section>

            <section className="panel-card">
              <h2>LEO Detail</h2>
              <Heatmap
                panel={leo}
                unit={data.unit}
                scaleMax={scaleMax}
                showValues
                onCellClick={inspectCell}
              />
            </section>

            <section className="panel-card">
              <h2>MEO – GEO Detail</h2>
              <Heatmap
                panel={meoGeo}
                unit={data.unit}
                scaleMax={scaleMax}
                showValues
                onCellClick={inspectCell}
              />
            </section>
          </>
        )}

        {point && (
          <section className="panel-card">
            <h2>
              Dose breakdown — {point.altitude_km} km / {point.inclination_deg}
              ° · {point.shielding_mm} mm Al · {point.lifetime_years} yr
            </h2>
            <table className="breakdown">
              <tbody>
                <tr>
                  <th>Trapped electrons</th>
                  <td className="num">{point.electron_krad.toPrecision(3)} kRad</td>
                </tr>
                <tr>
                  <th>Bremsstrahlung</th>
                  <td className="num">
                    {point.bremsstrahlung_krad.toPrecision(3)} kRad
                  </td>
                </tr>
                <tr>
                  <th>Trapped protons</th>
                  <td className="num">
                    {point.trapped_proton_krad.toPrecision(3)} kRad
                  </td>
                </tr>
                <tr>
                  <th>Solar protons (ESP 95%)</th>
                  <td className="num">
                    {point.solar_proton_krad.toPrecision(3)} kRad
                  </td>
                </tr>
                <tr>
                  <th>Total</th>
                  <td className="num">
                    <strong>{point.total_krad.toPrecision(3)} kRad</strong>
                  </td>
                </tr>
              </tbody>
            </table>
          </section>
        )}
      </main>
    </div>
  );
}
