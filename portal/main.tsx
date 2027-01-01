import { Operations } from "./operations";
import { History } from "./history";
import { Analysis } from "./analysis";
import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  ScanEye,
  Video,
  FolderOpen,
  Unplug,
  Plus,
  MapPin,
  Camera,
  Pencil,
  Trash2,
  LogOut,
  LockKeyhole,
  Radio,
  CalendarDays,
} from "lucide-react";
import { setup } from "./preview";
import "./style.css";
import { Library } from "./library";

type Station = { id: number; event: string; zone: string; camera: string };
type Member = { name: string; role: string };
type Workspace = {
  user: Member & { org: string };
  stations: Station[];
  zones: {
    id: number;
    event: string;
    zone: string;
    lat: number | null;
    lon: number | null;
    radius: number | null;
  }[];
  members: Member[];
};

function Monitor({ write, stations }: { write: boolean; stations: Station[] }) {
  useEffect(setup, []);
  return (
    <article id="monitor-card">
      <div className="bar">
        <b>
          <Radio /> Source monitor
        </b>
        <small id="state">IDLE</small>
      </div>
      <div id="source-name" />
      <div className="screen">
        <div id="empty">
          <div className="lens">
            <ScanEye size={42} />
          </div>
          Choose a video source<p>Connect a camera or open a local file</p>
        </div>
        <video hidden controls muted playsInline />
      </div>
      <div id="metrics" />
      <div className="tools">
        <button className="primary" id="start">
          <Video /> Connect camera
        </button>
        <button id="open">
          <FolderOpen /> Open video
        </button>
        <input hidden type="file" accept="video/*" id="file" />
        <button title="Disconnect" aria-label="Disconnect" id="stop" disabled>
          <Unplug />
        </button>
      </div>
      <select hidden aria-label="Camera device" id="devices" />
      <p hidden id="capture">
        <button id="record">Record clip</button>{" "}
        <span role="status" id="duration">
          Silent · 60 second limit
        </span>
      </p>
      <p id="message" role="status" />
      <p>
        <LockKeyhole /> Local playback · Sharing and analysis are optional
      </p>
      {write && <Analysis stations={stations} />}
    </article>
  );
}

function App() {
  const [data, set] = useState<Workspace>(),
    [error, fail] = useState(""),
    [editing, edit] = useState<Station>(),
    [filter, search] = useState(""),
    [ready, loaded] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null);
  async function request(path = "workspace", method = "GET", body?: FormData) {
    fail("");
    try {
      const r = await fetch("/api/" + path, {
        method,
        headers: { "Content-Type": "application/json" },
        body: body ? JSON.stringify(Object.fromEntries(body)) : undefined,
      });
      if (r.status === 401) {
        set(undefined);
        dialog.current?.close();
        search("");
        if (path !== "login") return;
      }
      const result = await r.json();
      if (!r.ok)
        throw Error(
          typeof result.detail === "string"
            ? result.detail
            : "Check the form fields",
        );
      if (path === "workspace") set(result);
      else {
        dialog.current?.close();
        await request();
      }
    } catch (e) {
      fail((e as Error).message);
    } finally {
      loaded(true);
    }
  }
  useEffect(() => {
    request();
  }, []);
  useEffect(() => {
    if (!data) return;
    const id = setInterval(() => request(), 60000);
    return () => clearInterval(id);
  }, [!!data]);
  function show(row?: Station) {
    edit(row);
    fail("");
    dialog.current?.showModal();
  }
  const alert = <p role="alert">{error}</p>;
  const writable = data?.user.role !== "viewer";
  const rows = data?.stations.filter((s) =>
    [s.camera, s.event, s.zone]
      .join(" ")
      .toLowerCase()
      .includes(filter.toLowerCase()),
  );
  return (
    <>
      <header>
        <strong>
          <ScanEye size={32} /> SentriQ <small>COMMAND</small>
        </strong>
        {data && (
          <button id="exit" onClick={() => request("logout", "POST")}>
            <LogOut /> Sign out
          </button>
        )}
      </header>
      <main>
        {!ready ? (
          "Opening console…"
        ) : !data ? (
          <section id="welcome">
            <div className="art">
              <small>01 / VIDEO OPERATIONS</small>
              <h1>
                SentriQ
                <br />
                Command
              </h1>
              <p>
                Manage event stations and preview authorized camera feeds in one
                workspace.
              </p>
              <div className="radar" />
            </div>
            <form
              id="login"
              onSubmit={(e) => {
                e.preventDefault();
                request("login", "POST", new FormData(e.currentTarget));
              }}
            >
              <small>OPERATOR ACCESS</small>
              <h2>Sign in</h2>
              <label>
                Username
                <input name="name" autoComplete="username" required />
              </label>
              <label>
                Password
                <input
                  name="password"
                  autoComplete="current-password"
                  type="password"
                  required
                />
              </label>
              <button>Open console →</button>
              {alert}
            </form>
          </section>
        ) : (
          <>
            <small>
              {data.user.org} / {data.user.name} · {data.user.role}
            </small>
            <h1 id="monitor">Video operations</h1>
            <nav>
              <a href="#operations">Operations</a>
              <a href="#monitor-card">Monitor</a>
              <a href="#alerts">Test alerts</a>
              <a href="#library">Footage & feeds</a>
              <a href="#areas">Event zones</a>
              <a href="#history">History & review</a>
            </nav>
            <Operations role={data.user.role} />
            <section className="stats">
              {[
                [
                  "Events",
                  new Set(data.zones.map((s) => s.event)).size,
                  CalendarDays,
                ],
                ["Zones", data.zones.length, MapPin],
                ["Stations", data.stations.length, Camera],
              ].map(([label, count, Icon]: any) => (
                <div key={label}>
                  <Icon />
                  <span>{label}</span>
                  <b>{count}</b>
                </div>
              ))}
            </section>
            {!dialog.current?.open && alert}
            <div className="grid">
              <Monitor write={writable} stations={data.stations} />
              <aside>
                <div className="bar">
                  <b>Station directory</b>
                  {writable && (
                    <button id="new" onClick={() => show()}>
                      <Plus /> Add
                    </button>
                  )}
                </div>
                <input
                  type="search"
                  placeholder="Search events, zones or cameras"
                  aria-label="Search stations"
                  value={filter}
                  onChange={(e) => search(e.target.value)}
                />
                <div id="list">
                  {rows?.map((row) => (
                    <div key={row.id}>
                      <b>{row.camera}</b>
                      <span>
                        {row.event} · {row.zone}
                      </span>
                      {writable && (
                        <>
                          <button title="Edit" onClick={() => show(row)}>
                            <Pencil /> Edit
                          </button>{" "}
                          <button
                            aria-label="Delete station"
                            onClick={() =>
                              confirm(
                                "Delete " +
                                  row.camera +
                                  " from this directory?",
                              ) && request("stations/" + row.id, "DELETE")
                            }
                          >
                            <Trash2 />
                          </button>
                        </>
                      )}
                    </div>
                  ))}
                  {!rows?.length && (
                    <p>
                      {filter ? "No matches" : "No stations registered yet."}
                    </p>
                  )}
                </div>
                <p>
                  Station labels are shared. Choose the matching device
                  manually.
                </p>
              </aside>
            </div>
            <Library write={writable} />
            <History write={writable} />
            <article className="shelf" id="areas">
              <b>
                <MapPin /> Event zones
              </b>
              <p>
                Define a circular boundary using decimal coordinates. Save the
                same event and zone names to update a boundary.
              </p>
              {writable && (
                <form
                  id="area"
                  onSubmit={(e) => {
                    e.preventDefault();
                    request("zones", "PUT", new FormData(e.currentTarget));
                  }}
                >
                  {["event", "zone", "lat", "lon", "radius"].map((k, i) => (
                    <label key={k}>
                      {
                        [
                          "Event",
                          "Zone",
                          "Latitude",
                          "Longitude",
                          "Radius (m)",
                        ][i]
                      }
                      <input
                        required
                        name={k}
                        type={i < 2 ? "text" : "number"}
                        maxLength={80}
                        min={[, , -90, -180, 0.01][i]}
                        max={[, , 90, 180, 50000][i]}
                        step="any"
                      />
                    </label>
                  ))}
                  <button className="primary">Save zone</button>
                </form>
              )}
              {data.zones.map((z) => (
                <div className="item" key={z.id}>
                  <b>
                    {z.event} / {z.zone}
                  </b>
                  <span>
                    {z.lat === null
                      ? "Boundary pending"
                      : z.lat + ", " + z.lon + " · " + z.radius + " m"}
                  </span>
                  {writable && (
                    <>
                      <button
                        onClick={() => {
                          const form =
                            document.querySelector<HTMLFormElement>("#area")!;
                          Object.entries(z).forEach(([k, v]) => {
                            const input = form.elements.namedItem(
                              k,
                            ) as HTMLInputElement;
                            if (input) input.value = String(v ?? "");
                          });
                          form.scrollIntoView({ block: "center" });
                        }}
                      >
                        Edit
                      </button>
                      <button
                        title="Remove unassigned zone"
                        onClick={() =>
                          confirm("Delete unassigned zone?") &&
                          request("zones/" + z.id, "DELETE")
                        }
                      >
                        <Trash2 />
                      </button>
                    </>
                  )}
                </div>
              ))}
            </article>
            {data.members.length > 0 && (
              <article className="members">
                <b>Workspace access</b>
                {data.members.map((m) => (
                  <label key={m.name}>
                    {m.name}
                    <select
                      disabled={m.name === data.user.name}
                      value={m.role}
                      onChange={(e) =>
                        request(
                          "members/" +
                            encodeURIComponent(m.name) +
                            "/" +
                            e.target.value,
                          "PATCH",
                        )
                      }
                    >
                      {["admin", "operator", "viewer"].map((role) => (
                        <option key={role}>{role}</option>
                      ))}
                    </select>
                  </label>
                ))}
              </article>
            )}
            <dialog ref={dialog}>
              <form
                key={editing?.id ?? "new"}
                id="station"
                onSubmit={(e) => {
                  e.preventDefault();
                  request(
                    editing ? "stations/" + editing.id : "stations",
                    editing ? "PUT" : "POST",
                    new FormData(e.currentTarget),
                  );
                }}
              >
                <h2>{editing ? "Edit" : "Add"} station</h2>
                {(["event", "zone", "camera"] as const).map((k) => (
                  <label key={k}>
                    {k[0].toUpperCase() + k.slice(1)}
                    <input
                      name={k}
                      defaultValue={editing?.[k]}
                      required
                      maxLength={80}
                    />
                  </label>
                ))}
                {alert}
                <button className="primary">Save station</button>{" "}
                <button
                  type="button"
                  onClick={() => {
                    dialog.current?.close();
                    fail("");
                  }}
                >
                  Cancel
                </button>
              </form>
            </dialog>
          </>
        )}
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
