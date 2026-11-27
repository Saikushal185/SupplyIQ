"use client";

import { useState } from "react";
import { EChart } from "@/components/charts/EChart";
import report from "@/public/backtest.json";

const items = Object.keys(report.items) as Array<keyof typeof report.items>;
export default function Evaluation() {
  const [item, select] = useState(items[items.length - 1]);
  const [elapsed, advance] = useState(0);
  const rows = report.rows.filter((row) => row.item === item).slice(0, 7);
  const history = report.items[item].history;
  const lines = ["actual", "hybrid", "seasonal"] as const;
  const label = {
    actual: "Actual",
    hybrid: "Hybrid forecast",
    seasonal: "Last week's sales",
  };
  const events = report.items[item].incident;
  const fallback = elapsed > 0 && events[elapsed - 1].alert;
  return (
    <article className="panel-surface space-y-5 p-5">
      <h1 className="text-2xl font-semibold">Seven-day forecast review</h1>
      <p>CA_1 · First forecast origin d_1860 · Sales in units</p>
      <label>
        Item{" "}
        <select
          className="bg-slate-900 p-2"
          value={item}
          onChange={(e) => {
            select(e.target.value as typeof item);
            advance(0);
          }}
        >
          {items.map((i) => (
            <option key={i}>{i}</option>
          ))}
        </select>
      </label>
      <EChart
        option={{
          animation: false,
          color: ["#f8fafc", "#38bdf8", "#fbbf24"],
          tooltip: { trigger: "axis" },
          legend: { textStyle: { color: "#e2e8f0" } },
          grid: { left: 48, right: 16, top: 65, bottom: 40 },
          xAxis: {
            type: "category",
            data: Array.from({ length: 21 }, (_, i) => "d_" + (1847 + i)),
            axisLabel: { color: "#cbd5e1" },
          },
          yAxis: { type: "value", axisLabel: { color: "#cbd5e1" } },
          series: lines.map((k) => ({
            type: "line",
            name: label[k],
            data: [
              ...(k === "actual" ? history : history.map(() => null)),
              ...rows.map((r, i) =>
                k === "actual" && i >= elapsed ? null : r[k],
              ),
            ],
            lineStyle: { type: k === "seasonal" ? "dashed" : "solid" },
          })),
        }}
      />
      <p>
        Overall WAPE · Last week's sales{" "}
        {(report.summary.seasonal.wape * 100).toFixed(2)}% · Prophet{" "}
        {(report.summary.prophet.wape * 100).toFixed(2)}% · Hybrid{" "}
        {(report.summary.hybrid.wape * 100).toFixed(2)}%
      </p>
      <h2 className="text-lg font-semibold">Monitoring replay</h2>
      <p>
        Induced incident adds 1,000 units to each hybrid prediction. The chart
        retains the original model outputs.
      </p>
      <button
        className="rounded border border-slate-400 px-3 py-2"
        onClick={() => advance((elapsed + 1) % 8)}
      >
        {elapsed === 7 ? "Restart replay" : "Receive next actual"}
      </button>
      <p role="status">
        {elapsed} / 7 actuals received.{" "}
        {fallback
          ? "Alert · Three consecutive errors above 20 units. Next issue uses the seasonal baseline."
          : "Monitoring the hybrid forecast."}
      </p>
      <table className="w-full text-left text-sm">
        <caption>Issued units and subsequently received sales</caption>
        <thead>
          <tr>
            <th>Day</th>
            <th>Issued</th>
            <th>Actual</th>
            <th>Abs. error</th>
          </tr>
        </thead>
        <tbody>
          {rows.slice(0, Math.min(elapsed + 1, 7)).map((r, i) => {
            const issued = events[i].issued;
            return (
              <tr key={r.day}>
                <td>{r.day}</td>
                <td>{issued}</td>
                <td>{i < elapsed ? r.actual : "Pending"}</td>
                <td>{i < elapsed ? Math.abs(issued - r.actual) : "—"}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </article>
  );
}
