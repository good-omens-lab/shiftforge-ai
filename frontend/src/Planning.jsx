import React, { useState } from "react";

const labels = {
  fifo: "FIFO",
  nominal: "Nominal MILP",
  risk_aware: "Risk-aware",
};

export function Timeline({ rows, cap, outage }) {
  const step = cap <= 50 ? 10 : 20;
  const ticks = Array.from(
    { length: Math.floor((cap - 8) / step) + 1 },
    (_, i) => i * step,
  );
  return (
    <div className="strip">
      {[1, 2, 3].map((m) => (
        <div key={m} className="lane">
          <b>M{m}</b>
          <div style={{ backgroundSize: (100 * step) / cap + "% 100%" }}>
            {outage?.machine === m && (
              <span
                className="out"
                style={{
                  left: (100 * outage.start) / cap + "%",
                  width: (100 * outage.duration) / cap + "%",
                }}
              >
                Outage
              </span>
            )}
            {rows
              .filter((j) => j.machine === m)
              .map((j) => {
                const caption =
                  "J" +
                  j.job +
                  " on M" +
                  m +
                  ", " +
                  j.start_min +
                  "–" +
                  j.end_min +
                  " min";
                return (
                  <span
                    key={j.job}
                    className={"bar job" + j.job}
                    role="img"
                    aria-label={caption}
                    title={caption}
                    style={{
                      left: (100 * j.start_min) / cap + "%",
                      width: (100 * (j.end_min - j.start_min)) / cap + "%",
                    }}
                  >
                    J{j.job}
                  </span>
                );
              })}
          </div>
        </div>
      ))}
      <div className="scale">
        {ticks.map((t) => (
          <span key={t} style={{ left: (100 * t) / cap + "%" }}>
            {t}
          </span>
        ))}
        <span style={{ right: 0 }}>{cap} min</span>
      </div>
    </div>
  );
}

export function Plan({ data }) {
  const [key, choose] = useState("nominal");
  const { schedules, holdout } = data;
  const plan = schedules[key],
    a = schedules.fifo.metrics,
    b = plan.metrics;
  const cut = (1 - b.cost_inr / a.cost_inr) * 100;
  const f = holdout.nominal,
    r = holdout.risk_aware;
  return (
    <>
      <section className="plan" id="plan">
        <div className="kicker">Production planning / Six synthetic jobs</div>
        <div className="row">
          <h1>Shift schedule</h1>
          <div className="chooser">
            {Object.keys(labels).map((k) => (
              <button
                key={k}
                aria-pressed={k === key}
                onClick={() => choose(k)}
              >
                {labels[k]}
              </button>
            ))}
          </div>
        </div>
        <div className="readings" aria-live="polite">
          <div>
            Electricity cost<strong>₹{b.cost_inr.toFixed(2)}</strong>
            <span>
              {key === "fifo"
                ? "Reference plan"
                : cut.toFixed(1) + "% below FIFO"}
            </span>
          </div>
          <div>
            Processing energy<strong>{b.energy_kwh.toFixed(3)} kWh</strong>
            <span>FIFO uses {a.energy_kwh.toFixed(3)} kWh</span>
          </div>
          <div>
            Last job finishes<strong>{b.makespan_min} min</strong>
            <span>FIFO finishes at {a.makespan_min} min</span>
          </div>
        </div>
        <Timeline rows={plan.jobs} cap={b.makespan_min} />
        <p className="note">
          Each bar represents one job. Electricity costs ₹10/kWh from minute 10
          to 30 and ₹6/kWh outside that window.
        </p>
      </section>
      <section className="plan" id="risk">
        <div className="kicker">
          Duration uncertainty / {holdout.scenarios} held-out simulations
        </div>
        <h2>What happens if jobs run long?</h2>
        <div className="compare">
          {[
            [f, "Nominal MILP"],
            [r, "Risk-aware"],
          ].map(([v, name]) => (
            <div key={name}>
              <b>{name}</b>
              <div className="riskline">
                <strong>{(100 * v.all_on_time_fraction).toFixed(1)}%</strong>{" "}
                all jobs on time
              </div>
              <div className="rail">
                <div style={{ width: 100 * v.all_on_time_fraction + "%" }} />
              </div>
              <p>
                {v.mean_tardiness_min.toFixed(2)} min mean total delay · ₹
                {v.cost_inr.toFixed(2)} mean cost
              </p>
            </div>
          ))}
        </div>
        <p className="note">
          Each operation has a 25% chance of taking five extra minutes. Both
          plans miss the deadline in most simulations.
        </p>
      </section>
    </>
  );
}
