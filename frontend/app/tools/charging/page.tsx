"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Heatmap from "@/components/heatmap/Heatmap";
import type { GridPanel } from "@/types/tid";

type ChargingMode = "min_shielding" | "current";

interface ChargingResponse {
  mode: ChargingMode;
  unit: string;
  threshold_a_cm2: number;
  panels: GridPanel[];
  provenance: Record<string, unknown>;
}

export default function ChargingToolPage() {
  const [mode, setMode] = useState<ChargingMode>("min_shielding");
  const [thresholdExp, setThresholdExp] = useState(-13);
  const [shielding, setShielding] = useState(1.0);
  const [scaleMax, setScaleMax] = useState(3);
  const [data, setData] = useState<ChargingResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const requestSeq = useRef(0);

  const run = useCallback(async () => {
    const seq = ++requestSeq.current;
    setError(null);
    try {
      const response = await fetch("/api/charging/grid", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          mode,
          target_current_a_cm2: Math.pow(10, thresholdExp),
          shielding_mm: shielding,
        }),
      });
      if (!response.ok) throw new Error(`Backend returned ${response.status}`);
      const payload: ChargingResponse = await response.json();
      if (seq === requestSeq.current) setData(payload);
    } catch (err) {
      if (seq === requestSeq.current) setError(String(err));
    }
  }, [mode, thresholdExp, shielding]);

  useEffect(() => {
    void run();
  }, [run]);

  const threshold = Math.pow(10, thresholdExp);

  return (
    <div className="page">
      <aside className="sidebar">
        <h1>⚡ Internal Charging Visualizer</h1>
        <p className="subtitle">
          AE8MAX electrons · J = q·Φ(&gt;E_pen)/4, Katz-Penfold range in Al
        </p>

        <div className="field-group">
          <h2>Which variable are you looking for</h2>
          <label className="radio-row">
            <input
              type="radio"
              name="mode"
              checked={mode === "min_shielding"}
              onChange={() => setMode("min_shielding")}
            />
            Minimum required shielding
          </label>
          <label className="radio-row">
            <input
              type="radio"
              name="mode"
              checked={mode === "current"}
              onChange={() => setMode("current")}
            />
            Charging current
          </label>
        </div>

        <div className="field-group">
          <h2>Parameters</h2>
          <label className="num-field">
            Target current — 1e{thresholdExp} A/cm²
            <input
              type="range"
              min={-16}
              max={-10}
              step={1}
              value={thresholdExp}
              onChange={(e) => setThresholdExp(Number(e.target.value))}
            />
            <span style={{ fontSize: "0.75rem" }}>
              1e-13 recommended (NASA-HDBK-4002B).
            </span>
          </label>
          {mode === "current" && (
            <label className="num-field">
              Shielding (mm Al) — {shielding.toFixed(1)}
              <input
                type="range"
                min={0.1}
                max={8}
                step={0.1}
                value={shielding}
                onChange={(e) => setShielding(Number(e.target.value))}
              />
            </label>
          )}
          {mode === "min_shielding" && (
            <label className="num-field">
              Plot color scale max (mm Al) — {scaleMax}
              <input
                type="range"
                min={1}
                max={10}
                step={1}
                value={scaleMax}
                onChange={(e) => setScaleMax(Number(e.target.value))}
              />
            </label>
          )}
        </div>
      </aside>

      <main className="content">
        <div className="note">
          Visual guide to internal charging currents and shielding
          requirements between LEO and GEO, per the NASA-HDBK-4002B screening
          threshold. Neither this nor the reference tool is benchmarked;
          detailed dielectric analysis needs transport codes.
          {mode === "current" && (
            <>
              {" "}
              In current mode the colour scale is centred on the threshold:
              red cells exceed it (mitigation indicated), blue cells pass.
            </>
          )}
        </div>

        {error && <div className="error-box">{error}</div>}

        {data &&
          data.panels.map((panel) => (
            <section key={panel.name} className="panel-card">
              <h2>{panel.name === "leo" ? "LEO Detail" : "MEO – GEO Detail"}</h2>
              {mode === "min_shielding" ? (
                <Heatmap
                  panel={panel}
                  unit={data.unit}
                  palette="viridis"
                  scaleMax={scaleMax}
                  showValues
                />
              ) : (
                <Heatmap
                  panel={panel}
                  unit={data.unit}
                  scale="log"
                  palette="diverging"
                  scaleMin={threshold / 1000}
                  scaleMax={threshold * 1000}
                  showValues
                />
              )}
            </section>
          ))}
      </main>
    </div>
  );
}
