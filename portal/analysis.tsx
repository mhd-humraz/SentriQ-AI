import { useEffect, useState, useRef } from "react";
import { Activity, Square, Play } from "lucide-react";

type Result = {
  model: string;
  index: {
    score: number | null;
    coverage: number;
    parts: Record<string, number | null>;
    method: string;
  };
  quality: string;
  review: {
    combined: boolean;
    reasons: string[];
    missing: string[];
    rule: string;
  };
  hazards:
    null | { label: string; score: number; repeat: boolean; box: number[] }[];
  captured: string;
  repeated_presence: boolean | null;
  count: number;
  heat: string;
  per_m2: number | null;
  motion: null | {
    speed: number;
    direction: string;
    incoming: number;
    outgoing: number;
    growth: number;
    rapid: boolean;
    bottleneck: boolean;
    conflict: boolean;
  };
};
export function Analysis({
  stations,
}: {
  stations: { id: number; event: string; zone: string; camera: string }[];
}) {
  const [evidence, save] = useState<Result[]>([]);
  const [running, start] = useState(false),
    [data, show] = useState<Result>(),
    [status, note] = useState(""),
    form = useRef<HTMLFormElement>(null);
  useEffect(() => {
    const video = document.querySelector("video")!;
    const clear = () => {
      form.current?.reset();
      save([]);
      start(false);
      show(undefined);
      note("");
    };
    video.addEventListener("emptied", clear);
    return () => video.removeEventListener("emptied", clear);
  }, []);
  useEffect(() => {
    if (!running) return;
    const video = document.querySelector("video")!,
      canvas = document.createElement("canvas"),
      ctx = canvas.getContext("2d", { willReadFrequently: true })!;
    const config = new FormData(form.current!);
    const area = config.get("area"),
      dense = config.has("dense");
    let previous: Uint8Array | undefined,
      last = -1,
      timer: number;
    const controller = new AbortController();
    let run: string | undefined;
    async function initialize() {
      if (config.has("history")) {
        try {
          const response = await fetch("/api/runs", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              station_id: config.get("station")
                ? Number(config.get("station"))
                : null,
              label:
                String(config.get("sessionLabel")).trim() || "Camera review",
              kind:
                document.querySelector("#state")?.textContent === "CAMERA" ||
                document.querySelector("#state")?.textContent === "NETWORK"
                  ? "live"
                  : "replay",
            }),
            signal: controller.signal,
          });
          const value = await response.json();
          if (!response.ok) throw Error(value.detail);
          run = value.id;
        } catch (e) {
          if (!controller.signal.aborted) {
            note((e as Error).message);
            start(false);
          }
          return;
        }
      }
      if (!controller.signal.aborted) tick();
    }
    async function tick() {
      try {
        if (
          video.paused ||
          video.readyState < 2 ||
          !video.videoWidth ||
          video.currentTime === last
        ) {
          note("Waiting for playback");
          show(undefined);
          previous = undefined;
          return;
        }
        const x = Number(config.get("left")),
          y = Number(config.get("top")),
          w = Number(config.get("width")),
          h = Number(config.get("height"));
        if (x + w > 100 || y + h > 100)
          throw Error("Region extends outside the frame");
        const sx = video.videoWidth / 100,
          sy = video.videoHeight / 100,
          scale = Math.min(640 / (w * sx), 480 / (h * sy), 1);
        canvas.width = Math.round(w * sx * scale);
        canvas.height = Math.round(h * sy * scale);
        if (canvas.height < 128 || canvas.width < 64)
          throw Error("Use a larger region or higher resolution");
        ctx.drawImage(
          video,
          x * sx,
          y * sy,
          w * sx,
          h * sy,
          0,
          0,
          canvas.width,
          canvas.height,
        );
        const rgba = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
        const bytes = new Uint8Array((rgba.length / 4) * 3);
        for (let i = 0, j = 0; i < rgba.length; i += 4) {
          bytes[j++] = rgba[i];
          bytes[j++] = rgba[i + 1];
          bytes[j++] = rgba[i + 2];
        }
        const dt = video.currentTime - last;
        last = video.currentTime;
        const body = new Blob(
          previous && previous.length === bytes.length && dt > 0
            ? [previous.buffer as ArrayBuffer, bytes]
            : [bytes],
          { type: "application/octet-stream" },
        );
        previous = bytes;
        const captured = new Date().toISOString();
        const r = await fetch(
          "/api/frames?width=" +
            canvas.width +
            "&height=" +
            canvas.height +
            "&dt=" +
            dt +
            "&dense=" +
            dense +
            "&profile=" +
            config.has("profile") +
            "&hazards=" +
            config.has("hazards") +
            (area ? "&area=" + area : "") +
            (run ? "&run=" + run : "") +
            "&restricted=" +
            config.has("restricted"),
          { method: "POST", body, signal: controller.signal },
        );
        const result = await r.json();
        if (controller.signal.aborted) return;
        if (!r.ok) {
          show(undefined);
          previous = undefined;
          note(result.detail || "Frame unavailable");
          if (r.status !== 422 || !String(result.detail).includes("contrast"))
            start(false);
          return;
        }
        result.captured = captured;
        if (
          result.hazards?.length ||
          (config.has("restricted") && result.repeated_presence)
        ) {
          save((old) =>
            [
              result,
              ...old.filter(
                (p) => Date.parse(captured) - Date.parse(p.captured) > 5000,
              ),
            ].slice(0, 5),
          );
        }
        show(result);
        note("Sample · " + new Date().toLocaleTimeString());
      } catch (e) {
        if (!controller.signal.aborted) {
          note((e as Error).message);
          start(false);
          show(undefined);
        }
      } finally {
        if (!controller.signal.aborted) timer = window.setTimeout(tick, 650);
      }
    }
    initialize();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [running]);
  const m = data?.motion;
  return (
    <section className="analysis">
      <b>
        <Activity /> Crowd analysis
      </b>
      <p>
        Experimental · Sends sampled frames to this server while running. Frames
        are processed in memory.
      </p>
      <form
        ref={form}
        onSubmit={(e) => {
          e.preventDefault();
          if (!running && document.querySelector("video")!.hidden) {
            note("Open a source first");
            return;
          }
          show(undefined);
          note("");
          start(!running);
        }}
      >
        <fieldset hidden={running}>
          <label className="mode">
            <input type="checkbox" name="hazards" /> Fire, smoke & fall review
          </label>
          <label className="mode">
            <input type="checkbox" name="history" /> Retain aggregate metrics
            for 24 hours and create internal review records
          </label>
          <label>
            Session label
            <input
              name="sessionLabel"
              maxLength={120}
              placeholder="Optional event / camera name"
            />
          </label>
          <label>
            Associate station (optional)
            <select name="station">
              <option value="">Unassigned session</option>
              {stations.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.event} / {s.zone} / {s.camera}
                </option>
              ))}
            </select>
          </label>
          <details>
            <summary>Region & calibration</summary>
            <p>
              Crop from the top left as a percentage of the frame. Enter the
              measured ground area only for the selected region of a fixed
              camera.
            </p>
            <div className="crop">
              {["left", "top", "width", "height"].map((k, i) => (
                <label key={k}>
                  {k} %
                  <input
                    type="number"
                    name={k}
                    required
                    min={i < 2 ? 0 : 1}
                    max={100}
                    defaultValue={i < 2 ? 0 : 100}
                  />
                </label>
              ))}
            </div>
            <label>
              Area (m²)
              <input
                type="number"
                name="area"
                min=".01"
                max="1000000"
                step="any"
                placeholder="Uncalibrated"
              />
            </label>
            <label>
              <input type="checkbox" name="restricted" /> Flag repeated
              pedestrian detections in this restricted region for review. No
              alerts are sent.
            </label>
            <label>
              <input type="checkbox" name="dense" /> CSRNet Lite · experimental
              dense mode with pose cross-check
            </label>
            <label>
              <input type="checkbox" name="profile" /> Shanghai B pilot
              calibration · dense mode only. Unverified for other venues.
            </label>
          </details>
        </fieldset>
        <button className={running ? "" : "primary"} id="sample">
          {running ? (
            <>
              <Square /> Stop analysis
            </>
          ) : (
            <>
              <Play /> Analyze source
            </>
          )}
        </button>
      </form>
      <p role="status">{status}</p>
      {evidence.length > 0 && (
        <details className="evidence">
          <summary>Review snapshots ({evidence.length})</summary>
          <p>
            Five recent samples at most. Switching sources clears them. Save
            only authorized frames.
          </p>
          {evidence.map((item) => (
            <div key={item.captured}>
              <img
                src={"data:image/jpeg;base64," + item.heat}
                alt="Review snapshot"
              />
              <a
                download={"review-" + Date.parse(item.captured) + ".jpg"}
                href={"data:image/jpeg;base64," + item.heat}
              >
                {new Date(item.captured).toLocaleTimeString()} ·{" "}
                {item.hazards?.map((h) => h.label).join(", ") ||
                  "Restricted region"}{" "}
                ↓
              </a>
            </div>
          ))}
        </details>
      )}
      {data && (
        <div id="result">
          {form.current?.querySelector<HTMLInputElement>("[name=restricted]")
            ?.checked && (
            <div
              className="restriction"
              role="status"
              data-review={data.repeated_presence}
            >
              Restricted region ·{" "}
              {data.repeated_presence === null
                ? "Waiting for comparable frames"
                : data.repeated_presence
                  ? "Review possible occupancy"
                  : "No repeated match in these frames"}
            </div>
          )}
          <section
            className="restriction"
            data-review={data.review.combined}
            role="status"
          >
            <b>
              {data.review.combined
                ? "Combined signals · Officer review"
                : "Signal review"}
            </b>
            <p>
              {data.review.reasons.join(" · ") ||
                "No matching review rule in this sample"}
            </p>
            {data.review.missing.length > 0 && (
              <p>Limitations · {data.review.missing.join(" · ")}</p>
            )}
            <small>{data.review.rule} · Experimental</small>
          </section>
          <div className="score-panel">
            <div className="bar">
              <b>Experimental crowd index</b>
              <strong>{data.index.score ?? "—"} / 100</strong>
            </div>
            <p>
              Indicator coverage {data.index.coverage}% · Full coverage required
            </p>
            <div className="score-track">
              <i style={{ width: (data.index.score ?? 0) + "%" }} />
            </div>
            <div className="score-parts">
              {Object.entries(data.index.parts).map(([k, v]) => (
                <span key={k}>
                  {k} <b>{v ?? "—"}</b>
                </span>
              ))}
            </div>
            <p>Research weights and thresholds. No safety classification.</p>
          </div>
          <div className="reviewbar">
            <b>{data.model}</b>
            <span>{data.quality}</span>
          </div>
          {data.hazards && (
            <div className="signals">
              <b>Hazard review</b>
              {data.hazards.length === 0 ? (
                <p>No candidates in this sample. Coverage is limited.</p>
              ) : (
                data.hazards.map((h, i) => (
                  <p key={i}>
                    {h.label} · {Math.round(h.score * 100)}% detector score ·{" "}
                    {h.repeat
                      ? "Repeated"
                      : h.label === "possible fall"
                        ? "Posture change"
                        : "Single frame"}
                  </p>
                ))
              )}
              <small>MANUAL REVIEW ONLY</small>
            </div>
          )}
          <img
            src={"data:image/jpeg;base64," + data.heat}
            alt="Relative concentration and vertical crossing line"
          />
          <p>
            {data.model} · Relative concentration · Low <i /> High
          </p>
          <div className="measures">
            {[
              ["Estimate", data.count],
              ["Per m²", data.per_m2],
              ["Motion", m ? m.speed + " px/s" : null],
              ["Direction", m?.direction],
              ["Right / left", m ? m.incoming + " / " + m.outgoing : null],
              ["Δ boxes / s", m?.growth],
            ].map(([label, value]) => (
              <div key={label}>
                {label}
                <strong>{value ?? "—"}</strong>
              </div>
            ))}
          </div>
          {m && (
            <p>
              {[
                m.conflict && "Opposing motion",
                m.rapid && "Rapid motion",
                m.bottleneck && "Possible bottleneck",
              ]
                .filter(Boolean)
                .join(" · ") || "No motion flags in this sample"}
            </p>
          )}
          <p>
            Crossings use matched detections across the center line. Camera
            movement can distort all readings. No safety assessment.
          </p>
        </div>
      )}
    </section>
  );
}
