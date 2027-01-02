import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { MapPin, ShieldCheck, Download, RefreshCw, Radio } from "lucide-react";
export type Station = {
  id: number;
  event: string;
  zone: string;
  camera: string;
};
type Zone = {
  id: number;
  event: string;
  zone: string;
  lat: number | null;
  lon: number | null;
  radius: number | null;
};
type Feed = Station & {
  run: string | null;
  kind: string | null;
  fresh: boolean;
  count: number | null;
  score: number | null;
  created: number | null;
  review: null | { combined: boolean };
};
type Alert = {
  id: string;
  event: string;
  zone: string;
  status: string;
  version: number;
  expires: number | null;
  messages: { en: string; ml: string; hi: string };
};
type Ops = {
  zones: Zone[];
  stations: Feed[];
  incidents: {
    id: string;
    kind: string;
    status: string;
    label: string;
    station_id: number | null;
  }[];
  alerts: Alert[];
  audit: { actor: string; action: string; created: number }[];
  generated: number;
};
function ZoneMap({
  zones,
  stations,
  chosen,
  choose,
}: {
  zones: Zone[];
  stations: Feed[];
  chosen: number | null;
  choose: (id: number) => void;
}) {
  const el = useRef<HTMLDivElement>(null),
    map = useRef<L.Map | null>(null),
    layer = useRef<L.FeatureGroup | null>(null),
    [tiles, toggle] = useState(false);
  const boundsKey = zones
    .map((z) => [z.id, z.lat, z.lon, z.radius].join(":"))
    .join("|");
  useEffect(() => {
    const m = L.map(el.current!, { worldCopyJump: true }).setView([20, 78], 4);
    map.current = m;
    layer.current = L.featureGroup().addTo(m);
    const resize = new ResizeObserver(() => m.invalidateSize());
    resize.observe(el.current!);
    return () => {
      resize.disconnect();
      m.remove();
      map.current = null;
    };
  }, []);
  useEffect(() => {
    const m = map.current;
    if (!m || !tiles) return;
    const t = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 19,
    }).addTo(m);
    return () => {
      t.remove();
    };
  }, [tiles]);
  useEffect(() => {
    const m = map.current!,
      g = layer.current!;
    g.clearLayers();
    zones.forEach((z) => {
      if (z.lat === null || z.lon === null || !z.radius) return;
      const peers = stations.filter(
        (s) => s.event === z.event && s.zone === z.zone && s.fresh,
      );
      const flagged = peers.some((s) => s.review?.combined);
      const color = flagged ? "#ffbc68" : peers.length ? "#3dd8bd" : "#8ba1bb";
      const circle = L.circle([z.lat, z.lon], {
        radius: z.radius,
        color,
        fillOpacity: 0.18,
        weight: z.id === chosen ? 4 : 2,
      }).addTo(g);
      const label = document.createElement("div");
      label.textContent =
        z.event +
        " / " +
        z.zone +
        " · " +
        (flagged
          ? "Review cue"
          : peers.length
            ? "Live samples"
            : "No recent data");
      circle.bindTooltip(label);
      circle.on("click", () => choose(z.id));
    });
  }, [zones, stations, chosen]);
  useEffect(() => {
    const valid = zones.filter(
      (z) => z.lat !== null && z.lon !== null && z.radius,
    );
    if (valid.length)
      map.current!.fitBounds(layer.current!.getBounds(), {
        padding: [30, 30],
        maxZoom: 17,
      });
  }, [boundsKey]);
  return (
    <>
      <div
        className="map-holder"
        ref={el}
        aria-label="Configured event zones map"
      />
      <div className="map-controls">
        <label>
          <input
            type="checkbox"
            checked={tiles}
            onChange={(e) => toggle(e.target.checked)}
          />{" "}
          OpenStreetMap basemap (sends map requests externally)
        </label>
        <span>○ Gray · No recent data</span>
        <span className="mint">○ Teal · Live data</span>
        <span className="amber">○ Amber · Review cue</span>
      </div>
    </>
  );
}
export function Operations({ role }: { role: string }) {
  const [delivery, setDelivery] = useState("");
  const [data, set] = useState<Ops>(),
    [error, fail] = useState(""),
    [selected, choose] = useState<number | null>(null),
    [busy, lock] = useState(false);
  const form = useRef<HTMLFormElement>(null);
  async function refresh(signal?: AbortSignal) {
    try {
      const r = await fetch("/api/operations", { signal });
      if (!r.ok) throw Error("Operations unavailable");
      const v = await r.json();
      if (!signal?.aborted) {
        set(v);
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
    refresh(c.signal);
    const i = setInterval(() => refresh(c.signal), 5000);
    return () => {
      c.abort();
      clearInterval(i);
    };
  }, []);
  async function submit(path: string, method: string, body: unknown) {
    lock(true);
    fail("");
    try {
      const r = await fetch("/api/" + path, {
        method,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!r.ok) throw Error((await r.json()).detail || "Request failed");
      if (method === "PATCH") {
        const result = await r.json();
        setDelivery(result.push === "accepted"
          ? "Firebase accepted the drill update. Device delivery is unconfirmed."
          : result.push === "failed"
            ? "Alert saved. Push failed. Check the Firebase configuration."
            : "Alert saved. No push sent.");
      }
      await refresh();
      return true;
    } catch (e) {
      fail((e as Error).message);
    } finally {
      lock(false);
    }
  }
  const zone = data?.zones.find((z) => z.id === selected);
  const confirmed =
    data?.incidents.filter(
      (i) =>
        i.status === "confirmed" &&
        data.stations.some(
          (s) =>
            s.id === i.station_id &&
            s.event === zone?.event &&
            s.zone === zone?.zone,
        ),
    ) || [];
  const live = data?.stations.filter((s) => s.fresh).length || 0;
  return (
    <section id="operations" className="shelf">
      <div className="ops-title">
        <div>
          <small>OPERATIONS</small>
          <h2>Command overview</h2>
        </div>
        <button onClick={() => refresh()}>
          <RefreshCw /> Refresh
        </button>
      </div>
      {error && <p role="alert">{error}</p>}
      {data && (
        <>
          <div className="ops-metrics">
            {[
              ["Recent sources", live],
              [
                "Pending reviews",
                data.incidents.filter((i) => i.status === "pending").length,
              ],
              [
                "Active test alerts",
                data.alerts.filter((a) => a.status === "published").length,
              ],
              [
                "Mapped zones",
                data.zones.filter((z) => z.lat !== null && z.radius).length,
              ],
            ].map(([k, v]) => (
              <div key={k}>
                <span>{k}</span>
                <strong>{v}</strong>
              </div>
            ))}
          </div>
          <div className="ops-grid">
            <article>
              <div className="bar">
                <b>
                  <MapPin /> Geographic overview
                </b>
                <small>{data.zones.length} zones</small>
              </div>
              <ZoneMap
                zones={data.zones}
                stations={data.stations}
                chosen={selected}
                choose={choose}
              />
              <label>
                Inspect zone
                <select
                  value={selected ?? ""}
                  onChange={(e) =>
                    choose(e.target.value ? Number(e.target.value) : null)
                  }
                >
                  <option value="">All zones</option>
                  {data.zones.map((z) => (
                    <option key={z.id} value={z.id}>
                      {z.event} / {z.zone}
                    </option>
                  ))}
                </select>
              </label>
            </article>
            <article>
              <b>
                <Radio /> Source status
              </b>
              <p>Manually assigned station sessions. No combined headcount.</p>
              {data.stations
                .filter(
                  (s) =>
                    !zone || (s.event === zone.event && s.zone === zone.zone),
                )
                .map((s) => (
                  <div className="source-row" key={s.id}>
                    <div>
                      <b>{s.camera}</b>
                      <p>
                        {s.event} / {s.zone}
                      </p>
                    </div>
                    <div>
                      <small data-fresh={s.fresh}>
                        {s.fresh
                          ? "LIVE SAMPLE"
                          : s.kind === "replay"
                            ? "REPLAY"
                            : s.created
                              ? "STALE"
                              : "UNOBSERVED"}
                      </small>
                      <p>
                        {s.fresh
                          ? "Count " +
                            s.count +
                            " · Index " +
                            (s.score ?? "unknown")
                          : "—"}
                      </p>
                    </div>
                  </div>
                ))}
              {!data.stations.length && <p>No registered stations.</p>}
            </article>
          </div>
          <article className="shelf" id="alerts">
            <div className="bar">
              <b>
                <ShieldCheck /> Test alert desk
              </b>
              <small>DRILL ONLY</small>
            </div>
            <p>
              Draft translated messages. Administrators publish to the local
              test feed only. No emergency dispatch.
            </p>
            {role !== "viewer" && (
              <form
                ref={form}
                onSubmit={async (e) => {
                  e.preventDefault();
                  const f = new FormData(e.currentTarget);
                  if (
                    await submit("alerts", "POST", {
                      zone_id: selected,
                      incident: f.get("incident") || null,
                      duration: Number(f.get("duration")),
                      messages: {
                        en: f.get("en"),
                        ml: f.get("ml"),
                        hi: f.get("hi"),
                      },
                    })
                  )
                    form.current?.reset();
                }}
              >
                <p>
                  Target ·{" "}
                  {zone
                    ? zone.event + " / " + zone.zone
                    : "Choose a mapped zone above"}
                </p>
                <div className="alert-fields">
                  <label>
                    Linked observation
                    <select name="incident" key={selected}>
                      <option value="">Standalone test drill</option>
                      {confirmed.map((i) => (
                        <option key={i.id} value={i.id}>
                          {i.kind} · {i.label}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Expiry (minutes)
                    <input
                      type="number"
                      name="duration"
                      min={1}
                      max={60}
                      defaultValue={15}
                      required
                    />
                  </label>
                </div>
                <div className="alert-fields">
                  {[
                    ["en", "English"],
                    ["ml", "Malayalam"],
                    ["hi", "Hindi"],
                  ].map(([k, v]) => (
                    <label key={k}>
                      {v}
                      <textarea name={k} required maxLength={500} rows={2} />
                    </label>
                  ))}
                </div>
                <button className="primary" disabled={busy || !zone?.radius}>
                  Save test draft
                </button>
              </form>
            )}
            {delivery && <p role="status">{delivery}</p>}
            {data.alerts.map((a) => (
              <div className="incident" key={a.id}>
                <div className="bar">
                  <b>
                    {a.event} / {a.zone}
                  </b>
                  <small>{a.status.toUpperCase()}</small>
                </div>
                <p lang="en"><strong>English</strong> · {a.messages.en}</p>
                <p lang="ml"><strong>മലയാളം</strong> · {a.messages.ml}</p>
                <p lang="hi"><strong>हिन्दी</strong> · {a.messages.hi}</p>
                {role === "admin" && a.status === "published" && (
                  <details>
                    <summary>Drill route reference</summary>
                    <p>Alert ID <code style={{ overflowWrap: "anywhere" }}>{a.id}</code></p>
                    <p>Expiry (Unix seconds) {a.expires}</p>
                  </details>
                )}
                {a.expires && (
                  <p>Expires {new Date(a.expires * 1000).toLocaleString()}</p>
                )}
                {role === "admin" && a.status === "draft" && (
                  <button
                    disabled={busy}
                    onClick={() =>
                      confirm(
                        "Publish this clearly labeled test alert to the local drill feed?",
                      ) &&
                      submit("alerts/" + a.id, "PATCH", {
                        action: "publish",
                        version: a.version,
                      })
                    }
                  >
                    Approve test alert
                  </button>
                )}
                {role === "admin" &&
                  ["draft", "published"].includes(a.status) && (
                    <button
                      disabled={busy}
                      onClick={() =>
                        submit("alerts/" + a.id, "PATCH", {
                          action: "cancel",
                          version: a.version,
                        })
                      }
                    >
                      Cancel alert
                    </button>
                  )}
              </div>
            ))}
          </article>
          <article className="shelf">
            <div className="bar">
              <b>Reports & audit</b>
              <button
                onClick={() => {
                  const u = URL.createObjectURL(
                    new Blob([JSON.stringify(data, null, 2)], {
                      type: "application/json",
                    }),
                  );
                  const a = document.createElement("a");
                  a.download = "sentriq-operations.json";
                  a.href = u;
                  a.click();
                  setTimeout(() => URL.revokeObjectURL(u), 1000);
                }}
              >
                <Download /> Export JSON
              </button>
            </div>
            <p>
              Snapshot of organization records and recent source status.
              Contains operational metadata.
            </p>
            {data.audit.slice(0, 15).map((a, i) => (
              <div className="source-row" key={i}>
                <span>{a.action}</span>
                <span>
                  {a.actor} · {new Date(a.created * 1000).toLocaleTimeString()}
                </span>
              </div>
            ))}
          </article>
        </>
      )}
    </section>
  );
}
