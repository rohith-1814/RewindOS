import React, { useState as state, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import { create } from "zustand";
import { motion } from "framer-motion";
import { AreaChart, Area, ResponsiveContainer, XAxis, Tooltip } from "recharts";
import {
  House,
  History,
  Layers,
  Search,
  ChartNoAxesCombined,
  Shield,
  Settings,
  PanelLeft,
  Plus,
  Star,
  Trash2,
  RotateCcw,
  Monitor,
  Folder,
  Globe,
  Terminal,
  File,
  Code,
  Camera,
  Cloud,
  ArrowUpRight,
} from "lucide-react";
import { project } from "./layout";
import "@fontsource/inter/latin-400.css";
import "@fontsource/inter/latin-600.css";
import "./styles.css";
const api = (window as any).rewind;
const pages = [
  "Overview",
  "Time Machine",
  "Profiles",
  "Ask RewindOS",
  "Analytics",
  "Privacy",
  "Cloud backup",
  "Settings",
];
const icons = [
  House,
  History,
  Layers,
  Search,
  ChartNoAxesCombined,
  Shield,
  Cloud,
  Settings,
];
const useNav = create<{ page: string; go: (s: string) => void }>((set) => ({
  page: pages[0],
  go: (page) => set({ page }),
}));
const stamp = (ts: number) => new Date(ts * 1000).toLocaleString();
const date = (ts: number) => new Date(ts * 1000).toLocaleDateString("sv-SE");
const presets = [
  "Coding",
  "Study",
  "Placement Preparation",
  "Personal",
  "Productivity",
];
function App() {
  const { page, go } = useNav(),
    p = pages.indexOf(page);
  const [s, S] = state<any>(),
    [error, E] = state(""),
    [row, R] = state<any>(),
    [items, I] = state<any[]>([]),
    [live, L] = state<any[]>([]),
    [selected, A] = state<number[]>([]),
    [log, B] = state<string[]>([]),
    [running, U] = state(false),
    [collapsed, C] = state(false),
    [q, Q] = state(""),
    [day, D] = state(""),
    [ids, H] = state<number[]>([]),
    [name, N] = state(""),
    [compare, J] = state<any[]>([]),
    [key, K] = state(""),
    [limit, M] = state(40),
    [busy, W] = state(false),
    [fav, F] = state(false),
    [askDelete, Z] = state(0);
  const stop = useRef(false),
    lock = useRef(false);
  async function call(op: string, data: any = {}) {
    try {
      return await api.call(op, data);
    } catch (e: any) {
      E(e.message);
      return undefined;
    }
  }
  async function refresh() {
    const data = await call("state");
    if (!data) return;
    S(data);
    if (!data.cfg.private) {
      const v = await call("live");
      L(v || []);
    } else L([]);
    return data;
  }
  async function review(r: any) {
    if (lock.current || !r) return;
    const xs = await call("read", { id: r.id });
    if (!xs) return;
    I(xs);
    R(r);
    N(r.name);
    A(xs.map((_: any, i: number) => i));
    B([]);
    J([]);
    Z(0);
  }
  useEffect(() => {
    refresh();
    api.listen(async (a: string) => {
      const data = await refresh();
      if (lock.current || a === "refresh") return;
      if (a === "restore") review(data?.rows.find((r: any) => !r.profile));
      else {
        R(null);
        go(a);
      }
    });
  }, []);
  useEffect(() => {
    Q("");
    D("");
    H([]);
    K("");
    M(40);
    Z(0);
    F(false);
  }, [page]);
  async function mutate(op: string, data: any = {}) {
    E("");
    W(true);
    await call(op, data);
    const d = await refresh();
    W(false);
    return d;
  }
  async function run() {
    if (lock.current) return;
    lock.current = true;
    stop.current = false;
    U(true);
    B([]);
    const failed = [];
    for (const [n, index] of selected.entries()) {
      if (stop.current) {
        failed.push(...selected.slice(n));
        break;
      }
      const detail =
        (await call("restore", { id: row.id, index, first: n === 0 })) ||
        "Failed • disconnected";
      if (detail.startsWith("Failed")) failed.push(index);
      B((old) => [...old, items[index].app + " · " + detail]);
    }
    A(failed);
    U(false);
    lock.current = false;
    await mutate("dismiss");
  }
  if (!s) return <main>{error || "Connecting to your local engine…"}</main>;
  const { rows, cfg } = s,
    history: any[] = rows.filter((r: any) => !r.profile),
    latest = history[0],
    profiles = rows.filter((r: any) => r.profile);
  const settings = (x: any) => mutate("config", x);
  const toggle = (label: string, k: string) => (
    <button
      className="switch"
      role="switch"
      aria-checked={cfg[k]}
      onClick={() => settings({ [k]: !cfg[k] })}
    >
      {label}
      <i />
    </button>
  );
  const week = Array.from({ length: 7 }, (_, i) => {
    const t = new Date();
    t.setDate(t.getDate() - 6 + i);
    return {
      day: t.toLocaleDateString("en", { weekday: "short" }),
      Snapshots: history.filter((r) => date(r.ts) === date(+t / 1000)).length,
    };
  });
  const chart = (
    <section>
      <h3>Snapshots this week</h3>
      <ResponsiveContainer width="100%" height={150}>
        <AreaChart data={week}>
          <XAxis
            dataKey="day"
            axisLine={false}
            tickLine={false}
            tick={{ fill: "#a1a1aa", fontSize: 11 }}
          />
          <Tooltip
            contentStyle={{ background: "#18181b", color: "white", border: 0 }}
          />
          <Area
            dataKey="Snapshots"
            type="monotone"
            fill="#7c3aed"
            stroke="#a78bfa"
            strokeWidth={2}
          />
        </AreaChart>
      </ResponsiveContainer>
    </section>
  );
  const list = (rs: any[]) => (
    <section>
      {rs.slice(0, limit).map((r) => (
        <div className="line" key={r.id}>
          <button
            aria-label="Favourite"
            className={r.fav ? "gold" : ""}
            onClick={() => mutate("fav", { id: r.id })}
          >
            <Star fill={r.fav ? "currentColor" : "none"} />
          </button>
          <button className="grow" onClick={() => review(r)}>
            <b>{r.name}</b>
            <small>{stamp(r.ts)}</small>
            <span>{r.size} items</span>
            <ArrowUpRight />
          </button>
        </div>
      ))}
      {!rs.length && <p>No matching workspaces.</p>}
      {rs.length > limit && (
        <button onClick={() => M(limit + 40)}>Show more</button>
      )}
    </section>
  );
  const stats = [
    ["Active apps", cfg.private ? "—" : new Set(live.map((x) => x.app)).size],
    ["Browser sites", live.filter((x) => x.kind === "tab").length],
    ["Snapshots", history.length],
    ["Database", (s.bytes / 1048576).toFixed(2) + " MB"],
  ];
  const accepted = s.results
    .filter((r: any) => !r.detail.startsWith("Failed"))
    .reduce((n: number, r: any) => n + r.n, 0);
  const save = (
    <button
      disabled={busy || cfg.private}
      className="primary"
      onClick={() => mutate("save")}
    >
      <Plus />
      Save snapshot
    </button>
  );
  const search = async (text: string) => {
    Q(text);
    H((await call("search", { q: text })) || []);
    await refresh();
  };
  const diff = (a: any[], b: any[]) =>
    [
      ...new Set(
        a.filter((x) => !b.some((y) => y.app === x.app)).map((x) => x.app),
      ),
    ].join(", ") || "None";
  const total = s.results.reduce((n: number, r: any) => n + r.n, 0);
  return (
    <div className={cfg.light ? "light" : ""}>
      <header>
        <button aria-label="Toggle sidebar" onClick={() => C(!collapsed)}>
          <PanelLeft />
        </button>
        RewindOS &nbsp; / &nbsp; {page}
      </header>
      <div className="flex">
        <aside style={{ width: collapsed ? 68 : 206 }}>
          <h2>
            <img width="32" src="./icon.svg" />
            {!collapsed && "RewindOS"}
          </h2>
          {pages.map((x, i) => {
            const Icon = icons[i];
            return (
              <button
                key={x}
                title={x}
                className={p === i ? "on" : ""}
                onClick={() => go(x)}
              >
                <Icon />
                {!collapsed && x}
              </button>
            );
          })}
          <footer>
            ●{" "}
            {!collapsed &&
              (cfg.private
                ? "Private mode"
                : cfg.auto
                  ? "Auto capture on"
                  : "Auto capture off")}
          </footer>
        </aside>
        <main>
          {(error || s.lastError || s.error) && (
            <button className="warn" onClick={() => E("")}>
              {error || s.lastError || s.error}
            </button>
          )}
          {!row && s.crash && (
            <section>
              <h2>Session interrupted</h2>
              <p>
                RewindOS last started {stamp(s.crash)}.{" "}
                {latest
                  ? "Latest save · " + stamp(latest.ts)
                  : "No saved session."}
              </p>
              <button disabled={!latest} onClick={() => review(latest)}>
                Review & recover
              </button>
              <button onClick={() => mutate("dismiss")}>Start fresh</button>
            </section>
          )}
          <motion.div
            key={page}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 0.15 }}
          >
            <div className="line">
              <h1>{p ? page : "Welcome back, " + s.user}</h1>
              {p < 3 && save}
            </div>
            {p === 0 && (
              <>
                <section className="hero">
                  <small>YOUR WORKSPACE</small>
                  <h2>
                    {latest ? latest.name : "Never lose where you left off."}
                  </h2>
                  <p>
                    {latest
                      ? "Last saved · " + stamp(latest.ts)
                      : "Save your open windows and return to their layout later."}
                  </p>
                  <div className="line">
                    <button disabled={!latest} onClick={() => review(latest)}>
                      <RotateCcw />
                      Review last snapshot
                    </button>
                    {toggle("Auto capture", "auto")}
                  </div>
                </section>
                <div className="grid grid-cols-4 gap-3">
                  {stats.map(([k, v]) => (
                    <section key={k}>
                      <small>{k}</small>
                      <h2>{v}</h2>
                    </section>
                  ))}
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <section>
                    <h3>
                      Open now{" "}
                      <button title="Refresh" onClick={() => refresh()}>
                        <RotateCcw />
                      </button>
                    </h3>
                    <p>
                      {[...new Set(live.map((x) => x.app))].join(" · ") ||
                        "No supported apps visible"}
                    </p>
                    <small>Local engine connected</small>
                  </section>
                  {chart}
                </div>
                <div className="line">
                  <h3>Recent history</h3>
                  <button onClick={() => go(pages[1])}>View timeline →</button>
                </div>
                {list(history.slice(0, 4))}
              </>
            )}
            {p === 1 && (
              <>
                <div className="line">
                  <input
                    placeholder="Filter by name"
                    value={q}
                    onChange={(e) => Q(e.target.value)}
                  />
                  <input
                    type="date"
                    value={day}
                    onChange={(e) => D(e.target.value)}
                  />
                  <button className={fav ? "gold" : ""} onClick={() => F(!fav)}>
                    <Star />
                    Favourites
                  </button>
                </div>
                {list(
                  history.filter(
                    (r) =>
                      (!fav || r.fav) &&
                      (!day || date(r.ts) === day) &&
                      r.name.toLowerCase().includes(q.toLowerCase()),
                  ),
                )}
              </>
            )}
            {p === 2 && (
              <>
                <p>
                  Open any snapshot, select items and save a profile. Profiles
                  stay until deleted.
                </p>
                <button disabled={!latest} onClick={() => review(latest)}>
                  Build from latest snapshot
                </button>
                {list(profiles)}
              </>
            )}
            {p === 3 && (
              <>
                <p>
                  Search names, apps and paths by keyword or relative date.
                  Search history stays on this device.
                </p>
                <form
                  className="line"
                  onSubmit={(e) => {
                    e.preventDefault();
                    search(q);
                  }}
                >
                  <input
                    className="grow"
                    value={q}
                    onChange={(e) => Q(e.target.value)}
                    placeholder="Find my coding workspace last Friday"
                  />
                  <button className="primary">Search</button>
                </form>
                {s.queries.map((t: string) => (
                  <button key={t} onClick={() => search(t)}>
                    {t}
                  </button>
                ))}
                <button onClick={() => search("")}>Clear history</button>
                {list(
                  ids
                    .map((i) => rows.find((r: any) => r.id === i))
                    .filter(Boolean),
                )}
              </>
            )}
            {p === 4 && (
              <>
                {chart}
                <section>
                  <h3>Snapshots containing each app</h3>
                  {s.apps.map(([app, n]: any) => (
                    <p key={app}>
                      {app} · {n}
                    </p>
                  ))}
                  <h3>Restore outcomes · {total} items</h3>
                  {!!total && (
                    <p>
                      {((100 * accepted) / total).toFixed(1)}% of item requests
                      returned without errors ·{" "}
                      {(
                        s.results.reduce(
                          (v: number, x: any) => v + x.n * x.duration,
                          0,
                        ) / total
                      ).toFixed(2)}{" "}
                      s per item
                    </p>
                  )}
                  {s.results.map((x: any, i: number) => (
                    <p key={i}>
                      {x.app} · {x.detail} × {x.n} · mean{" "}
                      {x.duration.toFixed(2)} s
                    </p>
                  ))}
                  <small>
                    Launch requests do not confirm that content loaded.
                  </small>
                </section>
              </>
            )}
            {p === 5 && (
              <section>
                {toggle("Private mode · suspend capture", "private")}
                {toggle("Automatic snapshots", "auto")}
                <p>
                  Exclude apps, domains and folders by substring, one per line.
                  Applies to future saves and restore attempts.
                </p>
                <textarea
                  defaultValue={cfg.rules}
                  onBlur={(e) => settings({ rules: e.target.value })}
                />
                <p>
                  Changes save on leaving the field. Screenshots and raw window
                  titles are disabled.
                </p>
                <button onClick={() => call("export")}>
                  Export snapshots & profiles as plaintext JSON
                </button>
                <button className="warn" onClick={() => Z(-1)}>
                  Erase history and profiles
                </button>
              </section>
            )}
            {p === 6 && (
              <section>
                <Cloud />
                <h2>Local only</h2>
                <p>
                  Cloud sync is disabled. The desktop does not upload snapshots.
                  A separate Python tool supports manually encrypted exports to
                  your own Cognito and S3 setup. See docs/backup.md.
                </p>
              </section>
            )}
            {p === 7 && (
              <section>
                {toggle("Light appearance", "light")}
                {toggle("Manual save notifications", "notify")}
                {s.packaged ? (
                  toggle("Start with Windows", "login")
                ) : (
                  <p>Startup requires the installed Windows build.</p>
                )}
                {["minutes", "days", "maxMB"].map((k) => (
                  <label key={k}>
                    {k === "maxMB"
                      ? "Stop saving snapshots at (MB)"
                      : k === "days"
                        ? "Keep unstarred snapshots for"
                        : "Capture every"}{" "}
                    <input
                      key={cfg[k]}
                      type="number"
                      min="1"
                      list={k}
                      defaultValue={cfg[k]}
                      onBlur={(e) => settings({ [k]: Number(e.target.value) })}
                    />{" "}
                    {k === "maxMB" ? "" : k}
                    <datalist id={k}>
                      {[1, 5, 10, 15, 30].map((v) => (
                        <option key={v}>{v}</option>
                      ))}
                    </datalist>
                  </label>
                ))}
                <h3>Global shortcuts · Ctrl + Alt</h3>
                {["Save", "Review latest", "Timeline", "Search"].map((a, i) => (
                  <label key={a}>
                    {a}{" "}
                    <input
                      maxLength={1}
                      defaultValue={cfg.keys[i]}
                      onBlur={(e) =>
                        settings({
                          keys: cfg.keys.map((k: string, j: number) =>
                            j === i ? e.target.value.toUpperCase() : k,
                          ),
                        })
                      }
                    />
                  </label>
                ))}
                <p>
                  {s.conflicts.join(", ")}{" "}
                  {s.conflicts.length ? "unavailable" : ""}
                </p>
                {toggle("Enable local companions", "integrations")}
                <p>Connected · {s.feeds.join(", ") || "none"}</p>
                {cfg.integrations && (
                  <button onClick={async () => K(key ? "" : await call("key"))}>
                    {key ? "Hide" : "Show"} pairing key
                  </button>
                )}
                <pre>{cfg.integrations && key}</pre>
                <p>
                  RewindOS · 0.1.0 · SQLite
                  <br />
                  {s.file}
                </p>
              </section>
            )}
          </motion.div>
        </main>
      </div>
      {row && (
        <div className="overlay">
          <section role="dialog" aria-label="Review workspace">
            <div className="line">
              <h2>{row.name}</h2>
              <button disabled={running} onClick={() => R(null)}>
                Close ×
              </button>
            </div>
            <small>
              {stamp(row.ts)} · {items.filter((x) => x.kind === "tab").length}{" "}
              browser sites
            </small>
            <div className="preview">
              {items.map(
                (x, i) =>
                  x.rect &&
                  selected.includes(i) && (
                    <div key={i} style={project(x)}>
                      {x.app}
                    </div>
                  ),
              )}
            </div>
            <fieldset disabled={running}>
              <button
                onClick={() => A(selected.length ? [] : items.map((_, i) => i))}
              >
                {selected.length ? "Clear selection" : "Select all"}
              </button>
              {items.map((x, i) => {
                const Icon =
                  (
                    {
                      folder: Folder,
                      tab: Globe,
                      project: Code,
                      document: File,
                      terminal: Terminal,
                    } as any
                  )[x.kind] || Monitor;
                return (
                  <label key={i}>
                    <input
                      type="checkbox"
                      checked={selected.includes(i)}
                      onChange={() =>
                        A(
                          selected.includes(i)
                            ? selected.filter((j) => j !== i)
                            : [...selected, i],
                        )
                      }
                    />
                    <Icon />
                    {x.app} · {x.path ? x.path + " · " + x.exe : x.exe}
                  </label>
                );
              })}
              <select
                onChange={async (e) =>
                  J(
                    +e.target.value
                      ? await call("read", { id: +e.target.value })
                      : [],
                  )
                }
              >
                <option value="">Compare against…</option>
                {rows
                  .filter((r: any) => r.id !== row.id)
                  .map((r: any) => (
                    <option value={r.id} key={r.id}>
                      {r.name} · {stamp(r.ts)}
                    </option>
                  ))}
              </select>
              {compare.length > 0 && (
                <p>
                  Added here · {diff(items, compare)}
                  <br />
                  Removed here · {diff(compare, items)}
                </p>
              )}
              <div>
                <input
                  list="names"
                  value={name}
                  onChange={(e) => N(e.target.value)}
                />
                <datalist id="names">
                  {presets.map((x) => (
                    <option key={x}>{x}</option>
                  ))}
                </datalist>
                {["Rename", "Save profile"].map((label, i) => (
                  <button
                    key={label}
                    disabled={!name.trim() || (!!i && !selected.length)}
                    onClick={async () => {
                      await mutate(i ? "profile" : "name", {
                        id: row.id,
                        name,
                        selection: selected,
                      });
                      R(null);
                    }}
                  >
                    {label}
                  </button>
                ))}
                <button aria-label="Delete" onClick={() => Z(row.id)}>
                  <Trash2 />
                </button>
              </div>
              <p>
                Check paths before launching. Unsaved edits and process memory
                cannot be recovered.
              </p>
            </fieldset>
            {error && <p className="warn">{error}</p>}
            {log.map((x, i) => (
              <small key={i}>{x}</small>
            ))}
            <div className="sticky bottom-0">
              {running ? (
                <button onClick={() => (stop.current = true)}>
                  Stop after current item · {log.length}/{selected.length}
                </button>
              ) : (
                <button
                  className="primary"
                  disabled={!selected.length}
                  onClick={run}
                >
                  <RotateCcw />
                  Restore selected ({selected.length})
                </button>
              )}
            </div>
          </section>
        </div>
      )}
      {!!askDelete && (
        <div className="overlay">
          <section>
            <h2>
              Delete{" "}
              {askDelete === -1 ? "all history and profiles" : "this workspace"}{" "}
              permanently?
            </h2>
            <button onClick={() => Z(0)}>Cancel</button>
            <button
              className="warn"
              onClick={async () => {
                await mutate("delete", { id: askDelete });
                Z(0);
                R(null);
              }}
            >
              Confirm deletion
            </button>
          </section>
        </div>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
