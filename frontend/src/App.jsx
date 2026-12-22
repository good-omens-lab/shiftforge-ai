import { Plan, Timeline } from "./Planning";
import { fetchWhenReady } from "./api.js";

import React, { useEffect, useMemo, useState } from "react";
import { ResponsiveContainer, PieChart, Pie, Tooltip, Cell } from "recharts";
import {
  Activity,
  Factory,
  Gauge,
  Zap,
  IndianRupee,
  Clock3,
  AlertTriangle,
  RefreshCw,
  CheckCircle2,
  CircleDot,
  Cpu,
  CalendarDays,
  ChevronRight,
  TrendingDown,
  Timer,
  Wrench,
} from "lucide-react";

const API_BASE_URL = import.meta.env.VITE_API_URL || "";

const MACHINE_COLORS = {
  "CNC-01": "#b07be8",
  "CNC-02": "#16a085",
  "CNC-03": "#5b8def",
};

const CHART_COLORS = ["#648df0", "#20a58b", "#a77be6"];

const money = (value) =>
  `₹${Number(value || 0).toLocaleString("en-IN", {
    maximumFractionDigits: 2,
  })}`;

function Metric({ icon: Icon, label, value, sub }) {
  return (
    <div className="metric">
      <div className="metric-top">
        <span>{label}</span>
        <Icon size={17} />
      </div>
      <strong>{value}</strong>
      <small>{sub}</small>
    </div>
  );
}

function Gantt({ items, failed = false }) {
  const latestFinish = Math.max(
    0,
    ...items.map((item) => Number(item.end) || 0),
  );

  const minimumHorizon = failed ? 300 : 210;
  const max = Math.max(minimumHorizon, Math.ceil(latestFinish / 30) * 30);

  const step = 30 * Math.ceil(max / 360);
  const ticks = Array.from(
    { length: Math.floor(max / step) + 1 },
    (_, index) => index * step,
  );

  const machines = ["CNC-01", "CNC-02", "CNC-03"];

  return (
    <div className="gantt">
      <div className="gantt-axis">
        <span>Machine / Time</span>
        <div>
          {ticks.map((tick) => (
            <span
              key={tick}
              style={{
                position: "absolute",
                left: (100 * tick) / max + "%",
                transform: "translateX(-50%)",
              }}
            >
              {tick}
            </span>
          ))}
        </div>
      </div>

      {machines.map((machine) => (
        <div className="gantt-row" key={machine}>
          <div className="machine-label">
            <b>{machine}</b>
            {failed && machine === "CNC-03" && <em>FAILED</em>}
          </div>

          <div className="track">
            {ticks.map((tick) => (
              <i key={tick} style={{ left: `${(tick / max) * 100}%` }} />
            ))}

            {failed && machine === "CNC-03" && (
              <div
                className="failure-zone"
                style={{
                  left: `${(50 / max) * 100}%`,
                  width: `${((max - 50) / max) * 100}%`,
                }}
              >
                Machine unavailable
              </div>
            )}

            {items
              .filter((item) => item.machine === machine)
              .map((item, index) => (
                <div
                  key={`${item.job}-${index}`}
                  className="task"
                  title={`${item.job}: ${item.start}–${item.end} min`}
                  style={{
                    left: `${(item.start / max) * 100}%`,
                    width: `${((item.end - item.start) / max) * 100}%`,
                    background:
                      item.color || MACHINE_COLORS[item.machine] || "#888888",
                  }}
                >
                  {item.job}
                </div>
              ))}
          </div>
        </div>
      ))}

      <div className="axis-foot">
        <span>Minutes from shift start</span>
        <span>
          {failed ? "Recovery schedule" : "Normal production schedule"} ·
          Horizon: {max} min
        </span>
      </div>
    </div>
  );
}

function EnergyChart({ data, total }) {
  if (!data.length) {
    return (
      <div className="empty-chart">
        <Zap size={22} />
        <p>No energy distribution is available.</p>
      </div>
    );
  }

  return (
    <>
      <div className="chart-wrap">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              dataKey="value"
              nameKey="name"
              innerRadius={58}
              outerRadius={88}
              paddingAngle={4}
            >
              {data.map((entry, index) => (
                <Cell
                  key={entry.name}
                  fill={CHART_COLORS[index % CHART_COLORS.length]}
                />
              ))}
            </Pie>
            <Tooltip formatter={(value) => `${Number(value).toFixed(2)} kWh`} />
          </PieChart>
        </ResponsiveContainer>

        <div className="chart-center">
          <b>{Number(total || 0).toFixed(2)}</b>
          <small>kWh total</small>
        </div>
      </div>

      <div className="energy-legend">
        {data.map((entry, index) => (
          <div key={entry.name}>
            <span>
              <i
                style={{
                  background: CHART_COLORS[index % CHART_COLORS.length],
                }}
              />
              {entry.name}
            </span>
            <b>{Number(entry.value).toFixed(2)} kWh</b>
          </div>
        ))}
      </div>
    </>
  );
}

function DecisionIntelligence({ data }) {
  const [penalty, P] = useState(1);
  const { fifo, nominal } = data.schedules;
  const ranked = Object.entries(data.holdout)
    .filter(([k]) => k !== "scenarios")
    .map(([k, v]) => ({
      k,
      ...v,
      score: v.cost_inr + penalty * v.mean_tardiness_min,
    }))
    .sort((a, b) => a.score - b.score);
  return (
    <section className="subpanel">
      <h3>Decision intelligence</h3>
      <p>Compare observed solver decisions, not causal feature attribution.</p>
      <div style={{ overflowX: "auto" }}>
        <table>
          <thead>
            <tr>
              <th>Job</th>
              <th>FIFO machine / start</th>
              <th>MILP machine / start</th>
              <th>Cost change (INR)</th>
            </tr>
          </thead>
          <tbody>
            {fifo.jobs.map((a) => {
              const b = nominal.jobs.find((j) => j.job === a.job);
              return (
                b && (
                  <tr key={a.job}>
                    <td>J{a.job}</td>
                    <td>
                      M{a.machine} / {a.start_min} min
                    </td>
                    <td>
                      M{b.machine} / {b.start_min} min
                    </td>
                    <td>{(b.cost_inr - a.cost_inr).toFixed(2)}</td>
                  </tr>
                )
              );
            })}
          </tbody>
        </table>
      </div>
      <h4>Deadline reliability trade-off</h4>
      <label>
        Delay penalty (INR/min): {penalty}
        <input
          type="range"
          min="0"
          max="10"
          step="0.1"
          value={penalty}
          onChange={(e) => P(Number(e.target.value))}
        />
      </label>
      <table>
        <thead>
          <tr>
            <th>Strategy</th>
            <th>Mean cost</th>
            <th>Mean tardiness (min)</th>
            <th>All on time</th>
            <th>Combined score</th>
          </tr>
        </thead>
        <tbody>
          {ranked.map((v) => (
            <tr key={v.k}>
              <td>{v.k}</td>
              <td>{v.cost_inr.toFixed(2)}</td>
              <td>{v.mean_tardiness_min.toFixed(2)}</td>
              <td>{(100 * v.all_on_time_fraction).toFixed(1)}%</td>
              <td>{v.score.toFixed(2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>
        Lowest score at selected penalty: <b>{ranked[0]?.k}</b>. This ranks
        existing schedules on 500 synthetic holdout scenarios; it does not
        re-optimize or guarantee future outcomes.
      </p>
    </section>
  );
}

function SustainabilityCenter({ schedules }) {
  const [factor, F] = useState("0.7");
  const f = Number(factor),
    valid = factor !== "" && Number.isFinite(f) && f >= 0 && f <= 2;
  const base = schedules.fifo.metrics.energy_kwh;
  return (
    <section className="subpanel">
      <h3>Sustainability Center</h3>
      <p>
        Processing electricity only. Emissions are hypothetical estimates, not
        measured plant emissions.
      </p>
      <label>
        Assumed grid intensity (kg CO₂e/kWh){" "}
        <input
          type="number"
          min="0"
          max="2"
          step="0.01"
          value={factor}
          onChange={(e) => F(e.target.value)}
        />
      </label>
      <div style={{ overflowX: "auto" }}>
        <table>
          <thead>
            <tr>
              <th>Strategy</th>
              <th>Energy (kWh)</th>
              <th>Energy reduction vs FIFO</th>
              <th>Estimated kg CO₂e</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(schedules).map(([k, s]) => {
              const e = s.metrics.energy_kwh;
              return (
                <tr key={k}>
                  <td>{k.replaceAll("_", " ")}</td>
                  <td>{e.toFixed(3)}</td>
                  <td>
                    {base > 0
                      ? (((base - e) / base) * 100).toFixed(2) + "%"
                      : "—"}
                  </td>
                  <td>{valid ? (e * f).toFixed(3) : "—"}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      {!valid && <p role="alert">Enter a factor between 0 and 2.</p>}
      <small>
        Default 0.7 is illustrative, not an official grid factor. Constant
        intensity does not model hourly carbon variation or carbon-aware
        optimization.
      </small>
    </section>
  );
}

function FactoryPlayback({ schedules }) {
  const [strategy, setStrategy] = useState("nominal"),
    [time, setTime] = useState(0),
    [playing, setPlaying] = useState(false);
  const rows = schedules[strategy].jobs,
    cap = schedules[strategy].metrics.makespan_min;
  useEffect(() => {
    if (!playing) return;
    const id = setInterval(() => setTime((t) => Math.min(cap, t + 1)), 350);
    return () => clearInterval(id);
  }, [playing, cap]);
  useEffect(() => {
    if (time >= cap) setPlaying(false);
  }, [time, cap]);
  return (
    <section className="subpanel">
      <h3>Factory playback · solver-driven</h3>
      <label>
        Schedule{" "}
        <select
          value={strategy}
          onChange={(e) => {
            setStrategy(e.target.value);
            setTime(0);
            setPlaying(false);
          }}
        >
          {Object.keys(schedules).map((k) => (
            <option key={k} value={k}>
              {k.replaceAll("_", " ")}
            </option>
          ))}
        </select>
      </label>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit,minmax(140px,1fr))",
          gap: 12,
          margin: "12px 0",
        }}
      >
        {[1, 2, 3].map((m) => {
          const j = rows.find(
            (j) => j.machine === m && j.start_min <= time && time < j.end_min,
          );
          const progress = j
            ? (time - j.start_min) / (j.end_min - j.start_min)
            : 0;
          return (
            <div className="metric" key={m}>
              <svg
                viewBox="0 0 180 120"
                width="100%"
                role="img"
                aria-label={"CNC " + m + (j ? " running" : " idle")}
              >
                <path
                  d="M20 35 L65 10 H155 L165 35 V95 L120 115 H20Z"
                  fill="#334155"
                />
                <path d="M20 35 H120 V115 H20Z" fill="#64748b" />
                <path d="M120 35 L165 15 V95 L120 115Z" fill="#475569" />
                <rect
                  x="35"
                  y="47"
                  width="65"
                  height="50"
                  rx="4"
                  fill="#0f172a"
                />
                <rect x="45" y="78" width="45" height="8" fill="#94a3b8" />
                <path d="M65 49 V68" stroke="#cbd5e1" strokeWidth="7" />
                <circle
                  cx="111"
                  cy="48"
                  r="5"
                  fill={j ? "#22c55e" : "#94a3b8"}
                />
                {j && (
                  <rect
                    x="47"
                    y="69"
                    width={12 + 30 * progress}
                    height="8"
                    fill="#2dd4bf"
                  />
                )}
              </svg>
              <b>CNC-0{m}</b>
              <p>{j ? "Processing J" + j.job : "Idle"}</p>
              <progress
                aria-label={"Machine " + m + " progress"}
                max="1"
                value={progress}
                style={{ width: "100%" }}
              />
            </div>
          );
        })}
      </div>
      <p>
        Minute {time} / {cap} · Completed{" "}
        {rows.filter((j) => j.end_min <= time).length} / {rows.length}
      </p>
      <input
        aria-label="Playback time"
        type="range"
        min="0"
        max={cap}
        value={time}
        onChange={(e) => setTime(Number(e.target.value))}
        style={{ width: "100%" }}
      />
      <button
        onClick={() => {
          if (time >= cap) setTime(0);
          setPlaying((p) => !p);
        }}
      >
        {playing ? "Pause" : "Play"}
      </button>{" "}
      <button
        onClick={() => {
          setPlaying(false);
          setTime(0);
        }}
      >
        Reset
      </button>
      <small> Schematic visualization, not a physical digital twin.</small>
    </section>
  );
}

function MLBenchmark() {
  const [attempt, retry] = useState(0);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    fetchWhenReady(API_BASE_URL + "/api/v1/benchmark", { signal: controller.signal })
      .then((r) => {
        if (!r.ok) throw new Error("Benchmark unavailable");
        return r.json();
      })
      .then(setData)
      .catch((e) => {
        if (e.name !== "AbortError") setError(e.message);
      });
    return () => controller.abort();
  }, [attempt]);
  if (error)
    return (
      <div role="alert">
        {error}{" "}
        <button
          onClick={() => {
            setError("");
            retry(attempt + 1);
          }}
        >
          Retry benchmark
        </button>
      </div>
    );
  if (!data)
    return <p role="status">Computing schedules and replaying delays…</p>;
  if (!data.schedules?.nominal?.jobs.length)
    return <p role="alert">No jobs returned.</p>;
  return (
    <>
      <Plan data={data} />
      <DisruptionLab />
      <OrderStudio />
      <div className="plan">
        <FactoryPlayback schedules={data.schedules} />
      </div>
      <div className="plan">
        <SustainabilityCenter schedules={data.schedules} />
      </div>
      <div className="plan">
        <DecisionIntelligence data={data} />
      </div>
    </>
  );
}

function OrderStudio() {
  const [jobs, setJobs] = useState("J1,2,8\nJ2,3,10\nJ3,1,6"),
    [power, setPower] = useState("10,12,15"),
    [peak, setPeak] = useState(10),
    [off, setOff] = useState(6),
    [result, setResult] = useState(null),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  async function run(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const r = await fetch(API_BASE_URL + "/api/v1/custom", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          jobs,
          power,
          peak: Number(peak),
          off: Number(off),
        }),
      });
      const d = await r.json();
      if (!r.ok)
        throw Error(
          typeof d.detail === "string" ? d.detail : "Check input values",
        );
      setResult(d);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <details className="plan lab">
      <summary style={{ cursor: "pointer", fontWeight: 700 }}>
        Custom Order Studio — configure your own factory scenario
      </summary>
      <p>
        Deterministic MILP laboratory. Hours, kW and INR/kWh. Three
        interchangeable machines; processing energy only.
      </p>
      <form
        onChange={() => {
          setResult(null);
          setError("");
        }}
        onSubmit={run}
        style={{ display: "grid", gap: 12 }}
      >
        <fieldset disabled={busy}>
          <label>
            Jobs (ID, duration hours, due hour)
            <textarea
              required
              rows={5}
              value={jobs}
              onChange={(e) => setJobs(e.target.value)}
              style={{
                display: "block",
                width: "100%",
                color: "inherit",
                background: "transparent",
              }}
            />
          </label>
          <label>
            Machine power (three comma-separated kW values)
            <input
              required
              value={power}
              onChange={(e) => setPower(e.target.value)}
            />
          </label>
          <label>
            Peak tariff (hours 4–10)
            <input
              type="number"
              min="1"
              max="100"
              required
              value={peak}
              onChange={(e) => setPeak(e.target.value)}
            />
          </label>
          <label>
            Off-peak tariff
            <input
              type="number"
              min="1"
              max="100"
              required
              value={off}
              onChange={(e) => setOff(e.target.value)}
            />
          </label>
          <button disabled={busy} type="submit">
            {busy ? "Optimizing…" : "Run custom optimization"}
          </button>
        </fieldset>
      </form>
      {error && <p role="alert">{error}</p>}
      {result && (
        <>
          <p>
            Solver status:{" "}
            {result.solver_status === "0"
              ? "Optimal"
              : "Uncertified result or FIFO fallback"}
          </p>
          <table>
            <thead>
              <tr>
                <th>Metric</th>
                <th>FIFO</th>
                <th>Optimized</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(result.fifo_metrics).map(([k, v]) => (
                <tr key={k}>
                  <td>{k}</td>
                  <td>{v}</td>
                  <td>{result.optimized_metrics[k]}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {["fifo", "optimized"].map((k) => (
            <div key={k}>
              <h3>{k}</h3>
              <Gantt
                items={result[k].map((j) => ({
                  job: j.job,
                  machine: "CNC-0" + j.machine,
                  start: j.start_hour * 60,
                  end: j.end_hour * 60,
                }))}
              />
            </div>
          ))}
        </>
      )}
    </details>
  );
}

function DisruptionLab() {
  const [machine, M] = useState(2),
    [start, S] = useState(20),
    [duration, D] = useState(15),
    [result, R] = useState(null),
    [error, E] = useState(""),
    [busy, B] = useState(false);
  async function submit(e) {
    e.preventDefault();
    B(true);
    E("");
    R(null);
    try {
      const r = await fetch(API_BASE_URL + "/api/v1/recovery", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          machine: Number(machine),
          start: Number(start),
          duration: Number(duration),
        }),
      });
      const d = await r.json();
      if (!r.ok)
        throw Error(typeof d.detail === "string" ? d.detail : "Invalid outage");
      R({ ...d, machine: +machine, start: +start, duration: +duration });
    } catch (e) {
      E(e.message);
    } finally {
      B(false);
    }
  }
  const cap = result
    ? Math.max(
        result.start + result.duration,
        ...result.before.concat(result.after).map((j) => j.end_min),
      )
    : 1;
  return (
    <details className="plan lab">
      <summary>Disruption Lab — configurable ML schedule recovery</summary>
      <p>
        Start from the risk-aware plan. Jobs that have started stay fixed.
        Choose a boundary between jobs.
      </p>
      <form
        onChange={() => {
          R(null);
          E("");
        }}
        onSubmit={submit}
        style={{ display: "flex", flexWrap: "wrap", gap: 12 }}
      >
        <fieldset disabled={busy}>
          <label>
            Machine{" "}
            <select value={machine} onChange={(e) => M(e.target.value)}>
              {[1, 2, 3].map((m) => (
                <option key={m} value={m}>
                  CNC-0{m}
                </option>
              ))}
            </select>
          </label>
          <label>
            Start (min){" "}
            <input
              type="number"
              min="0"
              max="40"
              step="5"
              required
              value={start}
              onChange={(e) => S(e.target.value)}
            />
          </label>
          <label>
            Duration (min){" "}
            <input
              type="number"
              min="5"
              max="60"
              step="5"
              required
              value={duration}
              onChange={(e) => D(e.target.value)}
            />
          </label>
          <button disabled={busy}>
            {busy ? "Recovering…" : "Simulate outage"}
          </button>
        </fieldset>
      </form>
      {error && <p role="alert">{error}</p>}
      {result && (
        <div id="recovery-result">
          <div className="kicker">
            M{result.machine} unavailable from minute {result.start} to{" "}
            {result.start + result.duration}
          </div>
          <h2 role="status">
            Recovered makespan: {result.makespan_min} min · ₹
            {result.cost_inr.toFixed(2)}
          </h2>
          <div className="compare">
            {["before", "after"].map((k) => (
              <section key={k}>
                <b>{k === "before" ? "Before outage" : "After recovery"}</b>
                <Timeline
                  rows={result[k]}
                  cap={cap}
                  outage={k === "after" ? result : null}
                />
              </section>
            ))}
          </div>
          <p>
            {result.before
              .map((a) => {
                const b = result.after.find((j) => j.job === a.job);
                return a.machine !== b.machine || a.start_min !== b.start_min
                  ? "J" +
                      a.job +
                      " moves from M" +
                      a.machine +
                      " at " +
                      a.start_min +
                      " min to M" +
                      b.machine +
                      " at " +
                      b.start_min +
                      " min."
                  : null;
              })
              .filter(Boolean)
              .join(" ") || "No jobs need to move."}
          </p>
        </div>
      )}
    </details>
  );
}

export default function App() {
  const [scenario, setScenario] = useState("normal");
  const [activePage, setActivePage] = useState("planning");
  const [showExplanation, setShowExplanation] = useState(true);

  const [apiData, setApiData] = useState(null);
  const [apiLoading, setApiLoading] = useState(true);
  const [apiError, setApiError] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  // Fetch the schedule from FastAPI whenever the scenario changes.
  useEffect(() => {
    const controller = new AbortController();

    async function fetchSchedule() {
      setApiLoading(true);
      setApiError("");
      setApiData(null);

      try {
        const response = await fetchWhenReady(
          `${API_BASE_URL}/api/schedule?scenario=${scenario}`,
          { signal: controller.signal },
        );

        let data;

        try {
          data = await response.json();
        } catch {
          throw new Error(
            `Unreadable backend response (HTTP ${response.status}).`,
          );
        }

        if (!response.ok) {
          throw new Error(
            data?.detail || `API request failed with HTTP ${response.status}.`,
          );
        }

        if (!Array.isArray(data.schedule)) {
          throw new Error(
            "The API response does not contain a valid schedule.",
          );
        }

        setApiData(data);
      } catch (error) {
        if (error.name !== "AbortError") {
          setApiError(
            error.message || "Could not connect to the scheduling backend.",
          );
          setApiData(null);
        }
      } finally {
        if (!controller.signal.aborted) {
          setApiLoading(false);
        }
      }
    }

    fetchSchedule();

    return () => controller.abort();
  }, [scenario, refreshKey]);

  const isRecovery = scenario === "recovery";

  // Convert backend response into the format used by the UI.
  const jobs = useMemo(() => {
    if (!apiData?.schedule) return [];

    return apiData.schedule.map((row) => ({
      job: isRecovery && row.job === "JOB-01" ? "JOB-01 (restart)" : row.job,
      machine: row.machine,
      start: Number(row.start),
      end: Number(row.end),
      color: MACHINE_COLORS[row.machine] || "#888888",
      duration: Number(row.duration ?? Number(row.end) - Number(row.start)),
      energy: Number(row.energy_kwh ?? 0),
      cost: Number(row.cost_rupees ?? 0),
    }));
  }, [apiData, isRecovery]);

  const energyData = useMemo(
    () =>
      (apiData?.energy_by_machine || []).map((item) => ({
        name: item.name,
        value: Number(item.value || 0),
      })),
    [apiData],
  );

  const energy = Number(apiData?.energy_kwh || 0);
  // console.log("RECOVERY API DATA:", apiData);
  // console.log("GANTT JOB DATA:", jobs);
  const cost = Number(apiData?.cost_rupees || 0);
  const makespan = Number(apiData?.makespan || 0);

  const scheduledJobs = Number(apiData?.scheduled_jobs ?? jobs.length);

  const solverStatus = apiData?.solver_status || "WAITING";

  const summary = useMemo(() => {
    if (isRecovery) {
      return (
        "The backend excludes CNC-03 and re-optimizes the remaining " +
        "jobs from minute 90. JOB-01 is restarted on CNC-01, while " +
        "the optimizer assigns the other remaining jobs to available machines."
      );
    }

    return (
      "The OR-Tools optimizer assigns eligible jobs to CNC machines " +
      "while respecting modeled release times, deadlines, machine " +
      "eligibility and machine non-overlap constraints."
    );
  }, [isRecovery]);

  const pageTitles = {
    overview: "Factory overview",
    schedule: "Production schedule",
    energy: "Energy analytics",
    disruptions: "Disruption management",
  };

  const pageDescriptions = {
    overview: "Production scheduling, energy cost and disruption response",
    schedule: "Machine allocation, job sequencing and production timeline",
    energy: "Operating energy and modeled electricity expenditure",
    disruptions: "Machine failure status and revised production plan",
  };

  const showOverview = activePage === "overview";
  const showSchedule = activePage === "overview" || activePage === "schedule";
  const showEnergy = activePage === "overview" || activePage === "energy";
  const showDisruptions =
    activePage === "overview" || activePage === "disruptions";

  function navigate(page) {
    setActivePage(page);
    window.scrollTo(0, 0);
  }

  function refreshSchedule() {
    setRefreshKey((current) => current + 1);
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <Factory size={22} />
          </div>
          <div>
            <b>ShiftForge</b>
            <small>AI PRODUCTION INTELLIGENCE</small>
          </div>
        </div>

        <div className="side-label">ML + MILP · 6 JOBS</div>
        <button
          className={"nav " + (activePage === "planning" ? "active" : "")}
          onClick={() => navigate("planning")}
        >
          <Activity size={17} /> Shift planner
        </button>
        <div className="side-label">CP-SAT · 5 JOBS</div>

        <button
          className={`nav ${activePage === "overview" ? "active" : ""}`}
          onClick={() => navigate("overview")}
        >
          <Gauge size={17} /> CNC overview
        </button>

        <button
          className={`nav ${activePage === "schedule" ? "active" : ""}`}
          onClick={() => navigate("schedule")}
        >
          <CalendarDays size={17} /> Production schedule
        </button>

        <button
          className={`nav ${activePage === "energy" ? "active" : ""}`}
          onClick={() => navigate("energy")}
        >
          <Zap size={17} /> Energy analytics
        </button>

        <button
          className={`nav ${activePage === "disruptions" ? "active" : ""}`}
          onClick={() => navigate("disruptions")}
        >
          <AlertTriangle size={17} /> Disruptions
        </button>

        <div className="sidebar-bottom">
          <div
            className={`live-dot ${
              apiLoading ? "connecting" : apiError ? "offline" : ""
            }`}
          />
          <span>Backend connection</span>
          <small>
            {apiLoading ? "CONNECTING" : apiError ? "OFFLINE" : "OR-TOOLS API"}
          </small>
        </div>
      </aside>

      <main className="main">
        {activePage === "planning" ? (
          <div className="planner">
            <MLBenchmark />
          </div>
        ) : (
          <>
            <div className="kicker">CP-SAT workshop / Five synthetic jobs</div>
            <header className="topbar">
              <div>
                <div className="eyebrow">GOOD OMENS · CNC WORKSHOP</div>
                <h1>{pageTitles[activePage]}</h1>
                <p>{pageDescriptions[activePage]}</p>
              </div>

              <div className="top-actions">
                <span
                  className={`status-pill ${
                    apiLoading ? "loading" : apiError ? "offline" : "connected"
                  }`}
                >
                  <span />
                  {apiLoading
                    ? "CONNECTING..."
                    : apiError
                      ? "BACKEND OFFLINE"
                      : "OPTIMIZER CONNECTED"}
                </span>

                <button
                  className="refresh-button"
                  onClick={refreshSchedule}
                  disabled={apiLoading}
                  title="Refresh schedule"
                  aria-label="Refresh schedule"
                >
                  <RefreshCw size={16} />
                </button>

                <div className="avatar">GO</div>
              </div>
            </header>

            {apiError && (
              <div className="notice api-notice">
                <AlertTriangle size={16} />
                <span>
                  Backend unavailable: {apiError} Please retry in a moment.
                </span>
                <button className="text-button" onClick={refreshSchedule}>
                  Retry
                </button>
              </div>
            )}

            {apiLoading && (
              <div className="notice api-notice">
                <RefreshCw size={16} />
                <span>Connecting to the optimizer. If the server is asleep, it may take a minute to start.</span>
              </div>
            )}

            {!apiLoading && !apiError && apiData && (
              <div className="backend-meta">
                <span>
                  <CheckCircle2 size={14} /> Backend response received
                </span>
                <span>Solver: {solverStatus}</span>
                <span>Scenario: {apiData.scenario || scenario}</span>
              </div>
            )}

            {(showOverview || activePage === "disruptions") && (
              <section className="scenario-banner">
                <div>
                  <div className="eyebrow">SCENARIO CONTROL</div>
                  <h2>
                    {isRecovery
                      ? "Machine breakdown recovery"
                      : "Normal production plan"}
                  </h2>
                  <p>
                    {isRecovery
                      ? "CNC-03 failure at minute 50 · re-optimization at minute 90"
                      : "Energy-cost-aware production schedule · all machines available"}
                  </p>
                </div>

                <div className="scenario-actions">
                  <button
                    className={scenario === "normal" ? "selected" : ""}
                    onClick={() => setScenario("normal")}
                    disabled={apiLoading}
                  >
                    Normal operation
                  </button>

                  <button
                    className={scenario === "recovery" ? "selected" : ""}
                    onClick={() => setScenario("recovery")}
                    disabled={apiLoading}
                  >
                    <RefreshCw size={14} /> Breakdown scenario
                  </button>
                </div>
              </section>
            )}

            {showOverview && (
              <section className="metrics">
                <Metric
                  icon={Activity}
                  label="Scheduled jobs"
                  value={
                    apiLoading
                      ? "..."
                      : apiError
                        ? "—"
                        : `${scheduledJobs} / ${apiData.requested_jobs}`
                  }
                  sub={
                    isRecovery
                      ? "Remaining jobs replanned"
                      : "Jobs assigned by optimizer"
                  }
                />

                <Metric
                  icon={Clock3}
                  label="Makespan"
                  value={
                    apiLoading ? "..." : apiError ? "—" : `${makespan} min`
                  }
                  sub={isRecovery ? "Recovery schedule" : "Normal schedule"}
                />

                <Metric
                  icon={Zap}
                  label="Operating energy"
                  value={
                    apiLoading
                      ? "..."
                      : apiError
                        ? "—"
                        : `${energy.toFixed(2)} kWh`
                  }
                  sub={isRecovery ? "Remaining jobs only" : "Scheduled jobs"}
                />

                <Metric
                  icon={IndianRupee}
                  label="Electricity cost"
                  value={apiLoading ? "..." : apiError ? "—" : money(cost)}
                  sub="Illustrative tariff model"
                />
              </section>
            )}

            {showSchedule && (
              <section className="panel">
                <div className="panel-head">
                  <div>
                    <h3>Production schedule</h3>
                    <p>Machine allocation and job execution timeline</p>
                  </div>

                  <span className="tag">
                    <CircleDot size={12} />{" "}
                    {isRecovery ? "RECOVERY PLAN" : "OPTIMIZED PLAN"}
                  </span>
                </div>

                {apiLoading ? (
                  <div className="panel-loading">
                    <RefreshCw size={20} />
                    <span>Loading schedule from optimizer...</span>
                  </div>
                ) : apiError ? (
                  <div className="panel-loading error">
                    <AlertTriangle size={20} />
                    <span>
                      Schedule unavailable. Check the backend connection.
                    </span>
                  </div>
                ) : jobs.length ? (
                  <>
                    <Gantt items={jobs} failed={isRecovery} />

                    <div className="legend">
                      <span>
                        <i
                          style={{
                            background: MACHINE_COLORS["CNC-01"],
                          }}
                        />{" "}
                        CNC-01
                      </span>
                      <span>
                        <i
                          style={{
                            background: MACHINE_COLORS["CNC-02"],
                          }}
                        />{" "}
                        CNC-02
                      </span>
                      <span>
                        <i
                          style={{
                            background: MACHINE_COLORS["CNC-03"],
                          }}
                        />{" "}
                        CNC-03
                      </span>
                      {isRecovery && (
                        <span>
                          <i style={{ background: "#e45d63" }} /> Unavailable
                        </span>
                      )}
                    </div>

                    {activePage === "schedule" && (
                      <div className="schedule-table-wrap">
                        <h3>Assigned operations</h3>

                        <table className="schedule-table">
                          <thead>
                            <tr>
                              <th>Job</th>
                              <th>Machine</th>
                              <th>Start (min)</th>
                              <th>Finish (min)</th>
                              <th>Duration</th>
                              <th>Energy</th>
                              <th>Cost</th>
                            </tr>
                          </thead>

                          <tbody>
                            {jobs.map((job, index) => (
                              <tr key={`${job.job}-${index}`}>
                                <td>{job.job}</td>
                                <td>{job.machine}</td>
                                <td>{job.start}</td>
                                <td>{job.end}</td>
                                <td>{job.duration} min</td>
                                <td>{job.energy.toFixed(2)} kWh</td>
                                <td>{money(job.cost)}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </>
                ) : (
                  <div className="panel-loading">
                    <AlertTriangle size={20} />
                    <span>The optimizer returned no scheduled jobs.</span>
                  </div>
                )}
              </section>
            )}

            {showEnergy && (
              <div
                className={
                  activePage === "energy" ? "energy-page" : "lower-grid"
                }
              >
                <section className="panel">
                  <div className="panel-head">
                    <div>
                      <h3>Energy distribution</h3>
                      <p>Operating energy by machine, from the backend</p>
                    </div>
                    <Zap size={17} />
                  </div>

                  {apiLoading ? (
                    <div className="panel-loading">
                      <RefreshCw size={20} />
                      <span>Loading energy results...</span>
                    </div>
                  ) : apiError ? (
                    <div className="panel-loading error">
                      <AlertTriangle size={20} />
                      <span>Energy data unavailable.</span>
                    </div>
                  ) : (
                    <EnergyChart data={energyData} total={energy} />
                  )}
                </section>

                {activePage === "energy" && (
                  <section className="panel energy-details">
                    <div className="panel-head">
                      <div>
                        <h3>Energy and cost summary</h3>
                        <p>
                          Calculated from operating-load and tariff assumptions
                        </p>
                      </div>
                      <IndianRupee size={17} />
                    </div>

                    <div className="energy-kpis">
                      <Metric
                        icon={Zap}
                        label="Scheduled operating energy"
                        value={
                          apiLoading
                            ? "..."
                            : apiError
                              ? "—"
                              : `${energy.toFixed(2)} kWh`
                        }
                        sub="Machine operating load only"
                      />

                      <Metric
                        icon={IndianRupee}
                        label="Modeled electricity cost"
                        value={
                          apiLoading ? "..." : apiError ? "—" : money(cost)
                        }
                        sub="Illustrative time-of-use tariffs"
                      />
                    </div>

                    <div className="notice">
                      <AlertTriangle size={16} />
                      <span>
                        Idle energy, auxiliary loads, setup energy and real
                        utility tariff data are not included.
                      </span>
                    </div>
                  </section>
                )}
              </div>
            )}

            {showDisruptions && (
              <section className="panel">
                <div className="panel-head">
                  <div>
                    <h3>Machine status</h3>
                    <p>Availability in the selected scenario</p>
                  </div>
                  <Cpu size={17} />
                </div>

                {["CNC-01", "CNC-02", "CNC-03"].map((machine, index) => {
                  const machineFailed = isRecovery && machine === "CNC-03";

                  const power = apiData?.machine_kw?.[machine];

                  return (
                    <div className="machine-status" key={machine}>
                      <div className="machine-symbol">
                        <Cpu size={18} />
                      </div>

                      <div className="machine-info">
                        <b>{machine}</b>
                        <small>
                          {machineFailed
                            ? "Unavailable after breakdown at minute 50"
                            : power
                              ? `Available · ${power} kW`
                              : "Awaiting plan"}
                        </small>
                      </div>

                      <span
                        className={`state ${machineFailed ? "down" : "up"}`}
                      >
                        {machineFailed
                          ? "FAILED"
                          : power
                            ? "AVAILABLE"
                            : "UNKNOWN"}
                      </span>
                    </div>
                  );
                })}

                <div className="notice">
                  <AlertTriangle size={16} />
                  <span>
                    {isRecovery
                      ? "CNC-03 is excluded from recovery optimization. JOB-01 restarts from the beginning; the interrupted first attempt is not included in displayed recovery energy and cost."
                      : "No active machine disruptions in this scenario. Select Breakdown scenario to fetch the recovery schedule."}
                  </span>
                </div>

                {isRecovery && (
                  <div className="recovery-summary">
                    <div>
                      <Wrench size={16} />
                      <span>Failure detected</span>
                      <b>Minute 50</b>
                    </div>

                    <div>
                      <RefreshCw size={16} />
                      <span>Re-optimization</span>
                      <b>Minute 90</b>
                    </div>

                    <div>
                      <Timer size={16} />
                      <span>Revised makespan</span>
                      <b>
                        {apiLoading || apiError ? "—" : `${makespan} minutes`}
                      </b>
                    </div>
                  </div>
                )}
              </section>
            )}

            {showDisruptions && (
              <section className="panel recommendation">
                <div className="recommend-icon">
                  <CheckCircle2 size={20} />
                </div>

                <div className="recommend-content">
                  <div className="eyebrow">SCHEDULER EXPLANATION</div>

                  <h3>
                    {apiLoading
                      ? "Generating production plan..."
                      : apiError
                        ? "Plan unavailable"
                        : isRecovery
                          ? "Recovery plan generated"
                          : "Production plan generated"}
                  </h3>

                  <p>{summary}</p>

                  {showExplanation && (
                    <div className="explain-detail">
                      {isRecovery
                        ? "Recovery assumptions: CNC-03 remains unavailable; JOB-01 restarts from the beginning; the optimizer is allowed to relax due dates during recovery. Displayed recovery energy and cost exclude the interrupted first attempt on CNC-03."
                        : "Optimization model: minimize modeled electricity cost, then makespan. Constraints include machine eligibility, one job per machine at a time, release times and job deadlines. Tariff and machine-power values are illustrative prototype inputs."}
                    </div>
                  )}
                </div>

                <button
                  className="text-button"
                  onClick={() => setShowExplanation((value) => !value)}
                >
                  {showExplanation ? "Hide details" : "Show details"}{" "}
                  <ChevronRight size={14} />
                </button>
              </section>
            )}

            {activePage === "overview" && (
              <section className="panel comparison-panel">
                <div className="panel-head">
                  <div>
                    <h3>Current optimizer result</h3>
                    <p>Values are taken from the selected backend scenario</p>
                  </div>
                  <TrendingDown size={17} />
                </div>

                <div className="scenario-compare">
                  <div>
                    <span>Selected scenario</span>
                    <b>
                      {apiLoading
                        ? "Loading..."
                        : apiError
                          ? "Unavailable"
                          : `${makespan} min`}
                    </b>
                    <small>
                      {isRecovery ? "Breakdown recovery" : "Normal operation"}
                    </small>
                  </div>

                  <div>
                    <span>Optimizer status</span>
                    <b>
                      {apiLoading ? "..." : apiError ? "ERROR" : solverStatus}
                    </b>
                    <small>
                      {apiError
                        ? "Retry backend connection"
                        : "Status returned by OR-Tools"}
                    </small>
                  </div>
                </div>

                <p className="small-note">
                  Normal and recovery scenarios schedule different sets of work.
                  Their energy and cost totals should not be interpreted as a
                  like-for-like efficiency comparison. Current inputs are
                  synthetic prototype data, not live factory telemetry.
                </p>
              </section>
            )}

            <footer>
              ShiftForge AI · Good Omens · Optimizer-connected prototype ·
              Synthetic scenario data, not live factory telemetry.
            </footer>
          </>
        )}
      </main>
    </div>
  );
}
