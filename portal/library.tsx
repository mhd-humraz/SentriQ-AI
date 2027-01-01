import { useState, useEffect, useRef } from "react";
import { Upload, Play, Trash2, Radio, Film } from "lucide-react";
type Clip = { id: string; title: string; created: number };
export function Library({ write }: { write: boolean }) {
  const [library, set] = useState<{ clips: Clip[]; sources: string[] }>({
    clips: [],
    sources: [],
  });
  const [message, status] = useState(""),
    [busy, lock] = useState(false);
  const [report, show] = useState<{
    id: string;
    points: { seconds: number; detections: number; model: string }[];
  }>();
  async function analyze(c: Clip) {
    lock(true);
    status("Sampling frames…");
    show(undefined);
    try {
      const result = await fetch("/api/media/" + c.id + "/samples", {
        method: "POST",
      });
      const points = await result.json();
      if (!result.ok) throw Error(points.detail);
      show({ id: c.id, points });
      status("");
    } catch (e) {
      status((e as Error).message);
    } finally {
      lock(false);
    }
  }
  const file = useRef<HTMLInputElement>(null);
  async function update(path = "", method = "GET", body?: File) {
    lock(true);
    status(body ? "Processing video…" : "");
    try {
      const result = await fetch("/api/media" + path, {
        method,
        body,
        headers: body ? { "Content-Type": "application/octet-stream" } : {},
      });
      if (!result.ok)
        throw Error((await result.json()).detail || "Unable to open library");
      if (method === "GET") set(await result.json());
      else await update();
    } catch (e) {
      status((e as Error).message);
    } finally {
      lock(false);
    }
  }
  useEffect(() => {
    update();
  }, []);
  function play(path: string, label: string) {
    window.dispatchEvent(
      new CustomEvent("source", { detail: { path, label } }),
    );
    document
      .querySelector(".screen")
      ?.scrollIntoView({ block: "center", behavior: "smooth" });
  }
  return (
    <article className="shelf" id="library">
      <div className="bar">
        <b>
          <Film /> Shared footage
        </b>
        {write && (
          <button
            id="upload"
            disabled={busy}
            onClick={() => file.current?.click()}
          >
            <Upload /> Upload
          </button>
        )}
      </div>
      <input
        ref={file}
        id="upload-file"
        hidden
        type="file"
        accept=".mp4,.avi,.mov,.webm"
        onChange={(e) => {
          const f = e.target.files?.[0];
          e.target.value = "";
          if (!f) return;
          if (f.size > 100 * 1024 * 1024) return status("File exceeds 100 MiB");
          if (
            confirm(
              "Share this authorized clip with this organization for 24 hours? Only the first 5 minutes of silent video are retained.",
            )
          )
            update("?title=" + encodeURIComponent(f.name), "POST", f);
        }}
      />
      <p>MP4, MOV, AVI or WebM · 100 MiB maximum · Expires after 24 hours</p>
      <p role="status">{message}</p>
      {library.clips.map((c) => (
        <div className="item" key={c.id}>
          <button onClick={() => play("/api/media/" + c.id, c.title)}>
            <Play /> {c.title}
          </button>
          <span>
            Until {new Date((c.created + 86400) * 1000).toLocaleString()}
          </span>
          {write && (
            <button
              className="analyze"
              disabled={busy}
              onClick={() => analyze(c)}
            >
              Sample pedestrians
            </button>
          )}
          {report?.id === c.id && (
            <div className="report">
              <b>
                Experimental · {report.points[0]?.model} pedestrian detections
              </b>
              <p>
                One frame per second, up to 12 seconds. Detections can miss
                people or include objects. These are not unique counts or safety
                estimates.
              </p>
              <div>
                {report.points.map((p) => (
                  <span key={p.seconds}>
                    {p.seconds}s <strong>{p.detections}</strong>
                  </span>
                ))}
              </div>
            </div>
          )}
          {write && (
            <button
              aria-label="Remove clip"
              onClick={() =>
                confirm("Remove this shared clip?") &&
                update("/" + c.id, "DELETE")
              }
            >
              <Trash2 />
            </button>
          )}
        </div>
      ))}
      {!library.clips.length && !busy && (
        <p>No shared clips yet. Open video keeps footage local.</p>
      )}
      <hr />
      <b>
        <Radio /> Network cameras
      </b>
      {library.sources.length ? (
        library.sources.map((n) => (
          <button
            className="feed"
            key={n}
            onClick={() => play("/api/live/" + encodeURIComponent(n), n)}
          >
            {n}
          </button>
        ))
      ) : (
        <p>No feeds configured for this organization.</p>
      )}
    </article>
  );
}
