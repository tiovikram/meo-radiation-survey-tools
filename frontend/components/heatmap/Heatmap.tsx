"use client";

import { useState } from "react";
import {
  bluesColorFor,
  bluesIsDark,
  colorFor,
  divergingColorFor,
  divergingIsDark,
  isDark,
  viridisColorFor,
  viridisIsDark,
} from "@/lib/colormap";
import type { GridPanel } from "@/types/tid";

interface HeatmapProps {
  panel: GridPanel;
  unit: string;
  scaleMax: number;
  showValues: boolean;
  onCellClick?: (altitudeKm: number, inclinationDeg: number) => void;
  /** "linear" (default): sequential ramp from 0..scaleMax.
   *  "log": diverging ramp over log10(scaleMin)..log10(scaleMax). */
  scale?: "linear" | "log";
  scaleMin?: number;
  palette?: "rocket" | "diverging" | "viridis" | "blues";
}

const CELL_WIDTH = 46;
const CELL_HEIGHT = 30;
const MARGIN_LEFT = 56;
const MARGIN_BOTTOM = 54;
const MARGIN_TOP = 10;
const COLORBAR_WIDTH = 74;

function formatValue(value: number, logScale: boolean): string {
  if (logScale) return value.toExponential(1).replace("e-", "e-").replace("e+", "e");
  if (value >= 100) return value.toFixed(0);
  if (value >= 10) return value.toFixed(1);
  if (value >= 0.05) return value.toFixed(1);
  return "0.0";
}

export default function Heatmap({
  panel,
  unit,
  scaleMax,
  showValues,
  onCellClick,
  scale = "linear",
  scaleMin = 0,
  palette,
}: HeatmapProps) {
  const [hover, setHover] = useState<{ a: number; i: number } | null>(null);
  const logScale = scale === "log";
  const fractionOf = (value: number) =>
    logScale
      ? (Math.log10(Math.max(value, scaleMin)) - Math.log10(scaleMin)) /
        (Math.log10(scaleMax) - Math.log10(scaleMin))
      : Math.min(value / scaleMax, 1);
  const resolvedPalette = palette ?? (logScale ? "diverging" : "rocket");
  const palettes = {
    rocket: [colorFor, isDark],
    diverging: [divergingColorFor, divergingIsDark],
    viridis: [viridisColorFor, viridisIsDark],
    blues: [bluesColorFor, bluesIsDark],
  } as const;
  const [cellColor, cellIsDark] = palettes[resolvedPalette];

  const columns = panel.altitudes_km.length;
  const rows = panel.inclinations_deg.length;
  const plotWidth = columns * CELL_WIDTH;
  const plotHeight = rows * CELL_HEIGHT;
  const width = MARGIN_LEFT + plotWidth + COLORBAR_WIDTH;
  const height = MARGIN_TOP + plotHeight + MARGIN_BOTTOM;

  // rows render top-down from highest inclination
  const rowOrder = [...panel.inclinations_deg.keys()].reverse();

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      style={{ width: "100%", maxWidth: width }}
      role="img"
      aria-label={`Heatmap: ${unit} by altitude and inclination`}
    >
      {rowOrder.map((rowIndex, screenRow) =>
        panel.altitudes_km.map((altitude, colIndex) => {
          const value = panel.values[rowIndex][colIndex];
          const fraction = fractionOf(value);
          const x = MARGIN_LEFT + colIndex * CELL_WIDTH;
          const y = MARGIN_TOP + screenRow * CELL_HEIGHT;
          const hovered =
            hover !== null && hover.a === colIndex && hover.i === rowIndex;
          return (
            <g key={`${rowIndex}-${colIndex}`}>
              <rect
                x={x}
                y={y}
                width={CELL_WIDTH}
                height={CELL_HEIGHT}
                fill={cellColor(fraction)}
                stroke={hovered ? "#1d4ed8" : "#ffffff"}
                strokeWidth={hovered ? 2 : 0.5}
                style={{ cursor: onCellClick ? "pointer" : "default" }}
                onMouseEnter={() => setHover({ a: colIndex, i: rowIndex })}
                onMouseLeave={() => setHover(null)}
                onClick={() =>
                  onCellClick?.(altitude, panel.inclinations_deg[rowIndex])
                }
              >
                <title>
                  {`alt ${altitude} km, inc ${panel.inclinations_deg[rowIndex]} deg: ${value.toPrecision(3)} ${unit}`}
                </title>
              </rect>
              {showValues && (
                <text
                  x={x + CELL_WIDTH / 2}
                  y={y + CELL_HEIGHT / 2 + 3.5}
                  textAnchor="middle"
                  fontSize={logScale ? 8.5 : 10}
                  fill={cellIsDark(fraction) ? "#f8fafc" : "#1e293b"}
                  pointerEvents="none"
                >
                  {formatValue(value, logScale)}
                </text>
              )}
            </g>
          );
        }),
      )}

      {/* Y axis: inclination */}
      {rowOrder.map((rowIndex, screenRow) => (
        <text
          key={`ylab-${rowIndex}`}
          x={MARGIN_LEFT - 8}
          y={MARGIN_TOP + screenRow * CELL_HEIGHT + CELL_HEIGHT / 2 + 3.5}
          textAnchor="end"
          fontSize={10}
          fill="var(--text-secondary)"
        >
          {panel.inclinations_deg[rowIndex]}
        </text>
      ))}
      <text
        transform={`translate(12 ${MARGIN_TOP + plotHeight / 2}) rotate(-90)`}
        textAnchor="middle"
        fontSize={11}
        fill="var(--text-secondary)"
      >
        Inclination (°)
      </text>

      {/* X axis: altitude */}
      {panel.altitudes_km.map((altitude, colIndex) => (
        <text
          key={`xlab-${colIndex}`}
          transform={`translate(${MARGIN_LEFT + colIndex * CELL_WIDTH + CELL_WIDTH / 2} ${MARGIN_TOP + plotHeight + 12}) rotate(-45)`}
          textAnchor="end"
          fontSize={10}
          fill="var(--text-secondary)"
        >
          {altitude}
        </text>
      ))}
      <text
        x={MARGIN_LEFT + plotWidth / 2}
        y={height - 6}
        textAnchor="middle"
        fontSize={11}
        fill="var(--text-secondary)"
      >
        Altitude (km)
      </text>

      {/* Colorbar */}
      {Array.from({ length: 64 }, (_, i) => (
        <rect
          key={`cb-${i}`}
          x={MARGIN_LEFT + plotWidth + 26}
          y={MARGIN_TOP + plotHeight - ((i + 1) * plotHeight) / 64}
          width={14}
          height={plotHeight / 64 + 0.5}
          fill={cellColor((i + 0.5) / 64)}
        />
      ))}
      {[0, 0.25, 0.5, 0.75, 1].map((f) => (
        <text
          key={`cbt-${f}`}
          x={MARGIN_LEFT + plotWidth + 44}
          y={MARGIN_TOP + plotHeight - f * plotHeight + 3.5}
          fontSize={9}
          fill="var(--text-secondary)"
        >
          {logScale ? Math.pow(10, Math.log10(scaleMin) + f * (Math.log10(scaleMax) - Math.log10(scaleMin))).toExponential(0) : (f * scaleMax).toPrecision(3)}
        </text>
      ))}
      <text
        transform={`translate(${width - 4} ${MARGIN_TOP + plotHeight / 2}) rotate(90)`}
        textAnchor="middle"
        fontSize={10}
        fill="var(--text-secondary)"
      >
        {unit}
      </text>
    </svg>
  );
}
