"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Heatmap from "@/components/heatmap/Heatmap";
import type { SeeDataType, SeeGridRequest, SeeGridResponse } from "@/types/see";

const DATA_TYPE_LABELS: Record<SeeDataType, string> = {
  proton_xs: "Limiting proton cross-section",
  weibull: "Heavy ion Weibull parameters",
  on_orbit: "On-orbit event rates",
  manual_fom: "Manual FOM entry",
};

export default function SeeToolPage() {
  const [dataType, setDataType] = useState<SeeDataType>("proton_xs");
  const [protonXs, setProtonXs] = useState("2.9e-11");
  const [weibullXs, setWeibullXs] = useState("1e-6");
  const [weibullL0, setWeibullL0] = useState(1.0);
  const [weibullW, setWeibullW] = useState(10);
  const [weibullS, setWeibullS] = useState(1.5);
  const [onOrbitRate, setOnOrbitRate] = useState("1e-4");
  const [onOrbitAlt, setOnOrbitAlt] = useState(500);
  const [onOrbitInc, setOnOrbitInc] = useState(51.6);
  const [manualFom, setManualFom] = useState("1e-6");
  const [shielding, setShielding] = useState(3);
  const [scaleMinExp, setScaleMinExp] = useState(-4);
  const [scaleMaxExp, setScaleMaxExp] = useState(-1);
  const [data, setData] = useState<SeeGridResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const requestSeq = useRef(0);

  const runSolve = useCallback(async () => {
    const seq = ++requestSeq.current;
    setLoading(true);
    setError(null);
    const body: SeeGridRequest = {
      data_type: dataType,
      shielding_mm: shielding,
      limiting_proton_xs_cm2: Number(protonXs),
      weibull_limiting_xs_cm2: Number(weibullXs),
      weibull_onset_let: weibullL0,
      weibull_width: weibullW,
      weibull_shape: weibullS,
      on_orbit_events_per_day: Number(onOrbitRate),
      on_orbit_altitude_km: onOrbitAlt,
      on_orbit_inclination_deg: onOrbitInc,
      manual_fom: Number(manualFom),
    };
    try {
      const response = await fetch("/api/see/grid", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!response.ok) {
        const detail = await response.json().catch(() => ({}));
        throw new Error(
          typeof detail.detail === "string"
            ? detail.detail
            : `Backend returned ${response.status}`,
        );
      }
      const payload: SeeGridResponse = await response.json();
      if (seq === requestSeq.current) setData(payload);
    } catch (err) {
      if (seq === requestSeq.current)
        setError(err instanceof Error ? err.message : String(err));
    } finally {
      if (seq === requestSeq.current) setLoading(false);
    }
  }, [
    dataType, shielding, protonXs, weibullXs, weibullL0, weibullW, weibullS,
    onOrbitRate, onOrbitAlt, onOrbitInc, manualFom,
  ]);

  useEffect(() => {
    void runSolve();
  }, [runSolve]);

  const leo = data?.panels.find((p) => p.name === "leo");
  const meoGeo = data?.panels.find((p) => p.name === "meo_geo");
  const scaleMin = Math.pow(10, scaleMinExp);
  const scaleMax = Math.pow(10, scaleMaxExp);

  return (
    <div className="page">
      <aside className="sidebar">
        <h1>⚡ SEE Visualizer</h1>
        <p className="subtitle">
          Petersen (1998) Figure of Merit · rate = (C_p + C_HI) × FOM
        </p>

        <div className="field-group">
          <h2>1. Select data type</h2>
          {(Object.keys(DATA_TYPE_LABELS) as SeeDataType[]).map((mode) => (
            <label key={mode} className="radio-row">
              <input
                type="radio"
                name="dataType"
                checked={dataType === mode}
                onChange={() => setDataType(mode)}
              />
              {DATA_TYPE_LABELS[mode]}
            </label>
          ))}
        </div>

        <div className="field-group">
          <h2>2. Parameters</h2>
          {dataType === "proton_xs" && (
            <label className="num-field">
              Limiting XS (events/p/cm²)
              <input
                type="text"
                inputMode="decimal"
                value={protonXs}
                onChange={(e) => setProtonXs(e.target.value)}
              />
            </label>
          )}
          {dataType === "weibull" && (
            <>
              <label className="num-field">
                Limiting XS (cm²)
                <input type="text" inputMode="decimal" value={weibullXs}
                  onChange={(e) => setWeibullXs(e.target.value)} />
              </label>
              <label className="num-field">
                Onset LET L₀ (MeV·cm²/mg)
                <input type="number" step={0.1} min={0.1} value={weibullL0}
                  onChange={(e) => setWeibullL0(Number(e.target.value))} />
              </label>
              <label className="num-field">
                Width W (MeV·cm²/mg)
                <input type="number" step={0.5} min={0.1} value={weibullW}
                  onChange={(e) => setWeibullW(Number(e.target.value))} />
              </label>
              <label className="num-field">
                Shape s
                <input type="number" step={0.1} min={0.1} value={weibullS}
                  onChange={(e) => setWeibullS(Number(e.target.value))} />
              </label>
            </>
          )}
          {dataType === "on_orbit" && (
            <>
              <label className="num-field">
                Observed rate (events/day)
                <input type="text" inputMode="decimal" value={onOrbitRate}
                  onChange={(e) => setOnOrbitRate(e.target.value)} />
              </label>
              <label className="num-field">
                Reference orbit altitude (km)
                <input type="number" min={200} max={35800} value={onOrbitAlt}
                  onChange={(e) => setOnOrbitAlt(Number(e.target.value))} />
              </label>
              <label className="num-field">
                Reference orbit inclination (°)
                <input type="number" min={0} max={90} value={onOrbitInc}
                  onChange={(e) => setOnOrbitInc(Number(e.target.value))} />
              </label>
            </>
          )}
          {dataType === "manual_fom" && (
            <label className="num-field">
              Figure of Merit
              <input type="text" inputMode="decimal" value={manualFom}
                onChange={(e) => setManualFom(e.target.value)} />
            </label>
          )}
        </div>

        <div className="field-group">
          <h2>3. Mission config</h2>
          <label className="num-field">
            Device shielding (mm Al) — {shielding.toFixed(1)}
            <input type="range" min={2.5} max={20} step={0.5} value={shielding}
              onChange={(e) => setShielding(Number(e.target.value))} />
            <span style={{ fontSize: "0.75rem" }}>
              Min 2.5 mm required (coefficients derived behind 100 mils Al).
            </span>
          </label>
        </div>

        <div className="field-group">
          <h2>4. Plot scale</h2>
          <label className="num-field">
            Min (events/day) — 1e{scaleMinExp}
            <input type="range" min={-8} max={scaleMaxExp - 1} step={1}
              value={scaleMinExp}
              onChange={(e) => setScaleMinExp(Number(e.target.value))} />
          </label>
          <label className="num-field">
            Max (events/day) — 1e{scaleMaxExp}
            <input type="range" min={scaleMinExp + 1} max={2} step={1}
              value={scaleMaxExp}
              onChange={(e) => setScaleMaxExp(Number(e.target.value))} />
          </label>
        </div>

        <p className="status-line">
          {loading
            ? "Computing…"
            : data
              ? `FOM = ${data.figure_of_merit.toExponential(3)}`
              : ""}
        </p>
      </aside>

      <main className="content">
        <div className="note">
          Visual guide to how single event effect rates change between LEO and
          GEO, via Petersen&apos;s 1998 Figure of Merit. Order-of-magnitude
          results only — not a substitute for detailed analysis. The FOM
          targets soft error rates and should not be used for destructive SEE.
          Proton coefficients above ~7000 km are missing in the 1998 paper
          (documented artifact).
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
                <Heatmap panel={leo} unit={data.unit} scale="log"
                  scaleMin={scaleMin} scaleMax={scaleMax} showValues={false} />
                <Heatmap panel={meoGeo} unit={data.unit} scale="log"
                  scaleMin={scaleMin} scaleMax={scaleMax} showValues={false} />
              </div>
            </section>

            <section className="panel-card">
              <h2>LEO Detail</h2>
              <Heatmap panel={leo} unit={data.unit} scale="log"
                scaleMin={scaleMin} scaleMax={scaleMax} showValues />
            </section>

            <section className="panel-card">
              <h2>MEO – GEO Detail</h2>
              <Heatmap panel={meoGeo} unit={data.unit} scale="log"
                scaleMin={scaleMin} scaleMax={scaleMax} showValues />
            </section>
          </>
        )}
      </main>
    </div>
  );
}
