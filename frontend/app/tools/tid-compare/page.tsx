"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Heatmap from "@/components/heatmap/Heatmap";
import type { GridPanel } from "@/types/tid";

interface CompareResponse {
  numerator_model: string;
  denominator_model: string;
  shielding_mm: number;
  unit: string;
  panels: GridPanel[];
  provenance: Record<string, unknown>;
}

const SHIELDING_LEVELS = [0.5, 1.0, 2.0, 3.0, 5.0, 8.0, 12.0, 20.0];

export default function TidComparePage() {
  const [models, setModels] = useState<string[]>([]);
  const [numerator, setNumerator] = useState("ax8_esp");
  const [denominator, setDenominator] = useState("ax8min_esp");
  const [shielding, setShielding] = useState(5.0);
  const [data, setData] = useState<CompareResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const requestSeq = useRef(0);

  useEffect(() => {
    fetch("/api/tid/compare/models")
      .then(async (r) => {
        if (r.ok) setModels((await r.json()).model_ids ?? []);
      })
      .catch(() => undefined);
  }, []);

  const run = useCallback(async () => {
    const seq = ++requestSeq.current;
    setError(null);
    try {
      const response = await fetch("/api/tid/compare", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          numerator_model: numerator,
          denominator_model: denominator,
          shielding_mm: shielding,
        }),
      });
      if (!response.ok) {
        const detail = await response.json().catch(() => ({}));
        throw new Error(detail.detail ?? `Backend returned ${response.status}`);
      }
      const payload: CompareResponse = await response.json();
      if (seq === requestSeq.current) setData(payload);
    } catch (err) {
      if (seq === requestSeq.current)
        setError(err instanceof Error ? err.message : String(err));
    }
  }, [numerator, denominator, shielding]);

  useEffect(() => {
    void run();
  }, [run]);

  return (
    <div className="page">
      <aside className="sidebar">
        <h1>📊 TID Relative Difference</h1>
        <p className="subtitle">
          Comparing {numerator} vs {denominator} · trapped annual dose ratio
        </p>

        <div className="field-group">
          <h2>Numerator (X)</h2>
          <select
            value={numerator}
            onChange={(e) => setNumerator(e.target.value)}
            style={{ width: "100%", padding: 8 }}
          >
            {models.map((m) => (
              <option key={m}>{m}</option>
            ))}
          </select>
        </div>
        <div className="field-group">
          <h2>Denominator (Y)</h2>
          <select
            value={denominator}
            onChange={(e) => setDenominator(e.target.value)}
            style={{ width: "100%", padding: 8 }}
          >
            {models.map((m) => (
              <option key={m}>{m}</option>
            ))}
          </select>
        </div>
        <div className="field-group">
          <h2>Shielding level</h2>
          <select
            value={shielding}
            onChange={(e) => setShielding(Number(e.target.value))}
            style={{ width: "100%", padding: 8 }}
          >
            {SHIELDING_LEVELS.map((s) => (
              <option key={s} value={s}>
                {s.toFixed(1)} mm Al
              </option>
            ))}
          </select>
        </div>
      </aside>

      <main className="content">
        <div className="note">
          Log-ratio of trapped annual dose between two registered belt-model
          pairings at the chosen shielding (red &gt; 1: numerator hotter;
          blue &lt; 1). Available pairings today are the Ax8 solar-phase
          variants; Ax9 (AE9/AP9) percentile models join once the AFRL Monte
          Carlo engine is packaged.
        </div>

        {error && <div className="error-box">{error}</div>}

        {data &&
          data.panels.map((panel) => (
            <section key={panel.name} className="panel-card">
              <h2>{panel.name === "leo" ? "LEO" : "MEO – GEO"} (ratio)</h2>
              <Heatmap
                panel={panel}
                unit={data.unit}
                scale="log"
                palette="diverging"
                scaleMin={0.1}
                scaleMax={10}
                showValues
              />
            </section>
          ))}
      </main>
    </div>
  );
}
