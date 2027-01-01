import { useEffect, useState } from "react";
import { Clock, RefreshCw, ClipboardCheck } from "lucide-react";
type Run = { id: string; label: string; kind: string; created: number };
type Point = {
  created: number;
  score: number | null;
  model: string;
  payload: { index: { coverage: number }; count: number };
};
type Incident = {
  id: string;
  kind: string;
  status: string;
  reason: string[];
  version: number;
  reviewer: string | null;
  note: string | null;
  created: number;
  updated: number;
};
type Detail = {
  run: Run;
  points: Point[];
  forecast: {
    seconds: number;
    linear: number;
    persistence: number;
    residual_rmse: number;
  }[];
  incidents: Incident[];
};
export function History({ write }: { write: boolean }) {
  const [evaluation, setEvaluation] =
    useState<
      Record<
        string,
        { n: number; linear_mae: number | null; persistence_mae: number | null }
      >
    >();
  const [runs, list] = useState<Run[]>([]),
    [selected, select] = useState(""),
    [detail, set] = useState<Detail>(),
    [error, fail] = useState(""),
    [notes, note] = useState<Record<string, string>>({}),
    [busy, lock] = useState(false);
  async function refresh(signal?: AbortSignal) {
    try {
      const r = await fetch("/api/runs", { signal });
      if (!r.ok) throw Error("History unavailable");
      const items: Run[] = await r.json();
      if (signal?.aborted) return;
      list(items);
      if (!selected) {
        set(undefined);
        return;
      }
      const d = await fetch("/api/runs/" + selected, { signal });
      if (!d.ok) throw Error("Session expired or unavailable");
      const payload = await d.json();
      if (!signal?.aborted) {
        set(payload);
        fail("");
      }
    } catch (e) {
      if (!signal?.aborted) {
        set(undefined);
        fail((e as Error).message);
      }
    }
  }
  useEffect(() => {
    const c = new AbortController();
    set(undefined);
    setEvaluation(undefined);
    refresh(c.signal);
    const t = setInterval(() => refresh(c.signal), 5000);
    return () => {
      c.abort();
      clearInterval(t);
    };
  }, [selected]);
  async function decide(i: Incident, status: string) {
    lock(true);
    fail("");
    try {
      const r = await fetch("/api/incidents/" + i.id, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status, note: notes[i.id], version: i.version }),
      });
      if (!r.ok) throw Error((await r.json()).detail || "Review failed");
      await refresh();
    } catch (e) {
      fail((e as Error).message);
    } finally {
      lock(false);
    }
  }
  const points = detail?.points.slice(-60) || [];
  return (
    <article id="history" className="shelf">
      <div className="bar">
        <b>
          <Clock /> Observation history
        </b>
        <button onClick={() => refresh()}>
          <RefreshCw /> Refresh
        </button>
      </div>
      <p>
        Opt-in sessions retain aggregate data for 24 hours. Experimental scores
        are not accident probabilities.
      </p>
      <label>
        Analysis session
        <select value={selected} onChange={(e) => select(e.target.value)}>
          <option value="">Choose a session</option>
          {runs.map((r) => (
            <option key={r.id} value={r.id}>
              {r.label} · {r.kind} ·{" "}
              {new Date(r.created * 1000).toLocaleTimeString()}
            </option>
          ))}
        </select>
      </label>
      <p role="alert">{error}</p>
      {detail && (
        <>
          <div className="bar">
            <b>{detail.run.label}</b>
            <small>{detail.run.kind.toUpperCase()}</small>
          </div>
          <div className="trend-layout">
            <div className="trend-axis" aria-hidden="true">
              <span>100</span>
              <span>50</span>
              <span>0</span>
            </div>
            <div
              className="trend"
              aria-label="Recent experimental crowd scores"
            >
              {points.map((p, i) => (
                <div
                  key={i}
                  title={
                    new Date(p.created * 1000).toLocaleTimeString() +
                    " · " +
                    (p.score ?? "unknown")
                  }
                  className={p.score === null ? "unknown" : ""}
                >
                  <i
                    style={{
                      height:
                        p.score === null ? "100%" : Math.max(2, p.score) + "%",
                    }}
                  />
                </div>
              ))}
            </div>
          </div>
          {points.length > 0 && (
            <div className="trend-time">
              <span>
                {new Date(points[0].created * 1000).toLocaleTimeString()}
              </span>
              <span>
                {new Date(points.at(-1)!.created * 1000).toLocaleTimeString()}
              </span>
            </div>
          )}
          <p>
            {points.length} recent samples · Striped bars indicate missing
            indicators. Latest score {points.at(-1)?.score ?? "unavailable"} /
            100
          </p>
          <div className="bar">
            <b>Forecast comparison</b>
            {detail.run.kind === "live" && (
              <button
                onClick={async () => {
                  try {
                    const r = await fetch(
                      "/api/runs/" + selected + "/evaluation",
                    );
                    if (!r.ok) throw Error("Evaluation unavailable");
                    setEvaluation(await r.json());
                  } catch (e) {
                    fail((e as Error).message);
                  }
                }}
              >
                Evaluate history
              </button>
            )}
          </div>
          {evaluation && (
            <div className="forecast">
              {Object.entries(evaluation).map(([h, v]) => (
                <div key={h}>
                  <small>
                    {Number(h) / 60} min · {v.n} origins
                  </small>
                  <span>Linear MAE {v.linear_mae ?? "—"}</span>
                  <span>Persistence MAE {v.persistence_mae ?? "—"}</span>
                </div>
              ))}
            </div>
          )}
          {detail.forecast.length ? (
            <div className="forecast">
              {detail.forecast.map((f) => (
                <div key={f.seconds}>
                  <small>+{f.seconds / 60} min</small>
                  <strong>{f.linear}</strong>
                  <span>Persistence {f.persistence}</span>
                  <span>Fit RMSE {f.residual_rmse}</span>
                </div>
              ))}
            </div>
          ) : (
            <p>
              Unavailable. Live forecasts require at least 60 seconds of recent
              comparable, fully measured samples. Recorded clips are replay
              sessions.
            </p>
          )}
          <p>
            Linear extrapolation and persistence baseline. Fit error is not a
            calibrated prediction interval.
          </p>
          <hr />
          <b>
            <ClipboardCheck /> Internal incident reviews
          </b>
          {!detail.incidents.length && (
            <p>No matching incident rule in this session.</p>
          )}
          {detail.incidents.map((i) => (
            <div className="incident" key={i.id}>
              <div className="bar">
                <b>{i.kind}</b>
                <small>{i.status.toUpperCase()}</small>
              </div>
              <p>
                {new Date(i.created * 1000).toLocaleString()} ·{" "}
                {i.reason.join(" · ") || "Region occupancy cue"}
              </p>
              {i.status === "pending" && write ? (
                <>
                  <label>
                    Review note
                    <textarea
                      rows={2}
                      maxLength={500}
                      value={notes[i.id] || ""}
                      onChange={(e) =>
                        note((old) => ({ ...old, [i.id]: e.target.value }))
                      }
                    />
                  </label>
                  <button
                    disabled={busy || !notes[i.id]?.trim()}
                    onClick={() => decide(i, "confirmed")}
                  >
                    Confirm observation
                  </button>{" "}
                  <button
                    disabled={busy || !notes[i.id]?.trim()}
                    onClick={() => decide(i, "dismissed")}
                  >
                    Dismiss
                  </button>
                </>
              ) : (
                i.status !== "pending" && (
                  <p>
                    {i.reviewer} · {i.note}
                  </p>
                )
              )}
            </div>
          ))}
        </>
      )}
    </article>
  );
}
