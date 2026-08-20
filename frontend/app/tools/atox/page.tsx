"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Heatmap from "@/components/heatmap/Heatmap";
import type { GridPanel } from "@/types/tid";

type AtoxVariable = "density" | "flux" | "erosion";

interface AtoxResponse {
  variable: AtoxVariable;
  unit: string;
  panels: GridPanel[];
  provenance: Record<string, unknown>;
}

const VARIABLE_LABELS: Record<AtoxVariable, string> = {
  density: "AO Density (atoms/cm³)",
  flux: "AO Flux (particles/cm²/s)",
  erosion: "Erosion Rate (µm/year)",
};

const SCALE_DEFAULTS: Record<AtoxVariable, [number, number]> = {
  density: [1e4, 1e10],
  flux: [1e9, 1e15],
  erosion: [1e-2, 1e5],
};

export default function AtoxToolPage() {
  const [variable, setVariable] = useState<AtoxVariable>("density");
  const [erosionYield, setErosionYield] = useState("3.0e-24");
  const [data, setData] = useState<AtoxResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const requestSeq = useRef(0);

  const run = useCallback(async () => {
    const seq = ++requestSeq.current;
    setError(null);
    try {
      const response = await fetch("/api/atox/grid", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          variable,
          erosion_yield_cm3_per_atom: Number(erosionYield),
        }),
      });
      if (!response.ok) throw new Error(`Backend returned ${response.status}`);
      const payload: AtoxResponse = await response.json();
      if (seq === requestSeq.current) setData(payload);
    } catch (err) {
      if (seq === requestSeq.current) setError(String(err));
    }
  }, [variable, erosionYield]);

  useEffect(() => {
    void run();
  }, [run]);

  const [scaleMin, scaleMax] = SCALE_DEFAULTS[variable];

  return (
    <div className="page">
      <aside className="sidebar">
        <h1>🛡️ ATOX Visualizer</h1>
        <p className="subtitle">
          NRLMSISE-00 · orbit/local-time/season averaged · solar mean
          (F10.7 145 / Ap 15) and solar max (250 / 45)
        </p>

        <div className="field-group">
          <h2>Which variable are you looking for</h2>
          {(Object.keys(VARIABLE_LABELS) as AtoxVariable[]).map((v) => (
            <label key={v} className="radio-row">
              <input
                type="radio"
                name="variable"
                checked={variable === v}
                onChange={() => setVariable(v)}
              />
              {VARIABLE_LABELS[v]}
            </label>
          ))}
        </div>

        {variable === "erosion" && (
          <div className="field-group">
            <h2>Erosion yield</h2>
            <label className="num-field">
              Yield (cm³/atom) — MISSE data recommended
              <input
                type="text"
                inputMode="decimal"
                value={erosionYield}
                onChange={(e) => setErosionYield(e.target.value)}
              />
              <span style={{ fontSize: "0.75rem" }}>
                Default 3.0e-24 (Kapton-H).
              </span>
            </label>
          </div>
        )}
      </aside>

      <main className="content">
        <div className="note">
          Visual guide to how atomic oxygen densities and erosion rates change
          with orbit in solar mean and solar peak scenarios. Not a substitute
          for detailed analysis.
        </div>

        {error && <div className="error-box">{error}</div>}

        {data &&
          data.panels.map((panel) => (
            <section key={panel.name} className="panel-card">
              <h2>
                {panel.name === "solar_mean"
                  ? "Solar Mean Conditions"
                  : "Solar Max Conditions"}
              </h2>
              <Heatmap
                panel={panel}
                unit={data.unit}
                scale="log"
                palette="blues"
                scaleMin={scaleMin}
                scaleMax={scaleMax}
                showValues
              />
            </section>
          ))}
      </main>
    </div>
  );
}
