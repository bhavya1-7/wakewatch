import { useCallback, useEffect, useMemo, useState } from "react";
import { api, errorText } from "./api.js";
import { useDevices } from "./hooks.js";
import DeviceCard from "./components/DeviceCard.jsx";
import AddSheet from "./components/AddSheet.jsx";
import Toasts from "./components/Toasts.jsx";
import { Bolt, Moon, Plus, Power, Search, Sun } from "./components/icons.jsx";

let toastId = 0;
const FILTERS = [
  ["all", "All"],
  ["online", "Online"],
  ["offline", "Offline"],
];

function readTheme() {
  try {
    return localStorage.getItem("ww-theme") || "auto";
  } catch {
    return "auto";
  }
}

const LIVE_LABEL = {
  loading: "Connecting…",
  ok: "Live",
  error: "Reconnecting…",
  auth: "Login required",
};

export default function App() {
  const { devices, status, refresh } = useDevices();
  const [filter, setFilter] = useState("all");
  const [query, setQuery] = useState("");
  const [sheetOpen, setSheetOpen] = useState(false);
  const [toasts, setToasts] = useState([]);
  const [theme, setTheme] = useState(readTheme);
  const [confirmAll, setConfirmAll] = useState(false);

  const toast = useCallback((message, kind = "info") => {
    const id = ++toastId;
    setToasts((list) => [...list, { id, message, kind }]);
    setTimeout(() => setToasts((list) => list.filter((t) => t.id !== id)), 3800);
  }, []);

  useEffect(() => {
    const root = document.documentElement;
    if (theme === "auto") root.removeAttribute("data-theme");
    else root.dataset.theme = theme;
    try {
      localStorage.setItem("ww-theme", theme);
    } catch {
      /* storage unavailable */
    }
  }, [theme]);

  const isDark =
    theme === "dark" || (theme === "auto" && window.matchMedia("(prefers-color-scheme: dark)").matches);

  const online = useMemo(() => devices.filter((d) => d.online), [devices]);
  const offline = useMemo(() => devices.filter((d) => !d.online), [devices]);
  const avgCpu = online.length
    ? Math.round(online.reduce((sum, d) => sum + (Number(d.cpu) || 0), 0) / online.length)
    : null;

  const visible = useMemo(() => {
    const q = query.trim().toLowerCase();
    return devices.filter((d) => {
      if (filter === "online" && !d.online) return false;
      if (filter === "offline" && d.online) return false;
      if (!q) return true;
      return [d.name, d.ip, d.mac].some((v) => String(v || "").toLowerCase().includes(q));
    });
  }, [devices, filter, query]);

  const wake = useCallback(
    async (device) => {
      const res = await api.wake(device.name);
      toast(res.ok ? res.data.message : errorText(res), res.ok ? "success" : "error");
    },
    [toast]
  );

  const remove = useCallback(
    async (device) => {
      const res = await api.remove(device.name);
      toast(res.ok ? `Removed ${device.name}` : errorText(res), res.ok ? "success" : "error");
      refresh();
    },
    [toast, refresh]
  );

  const wakeAll = async () => {
    if (!confirmAll) {
      setConfirmAll(true);
      setTimeout(() => setConfirmAll(false), 3000);
      return;
    }
    setConfirmAll(false);
    let sent = 0;
    for (const device of offline) {
      const res = await api.wake(device.name);
      if (res.ok) sent += 1;
    }
    toast(`Magic packets sent to ${sent} of ${offline.length} PCs`, sent === offline.length ? "success" : "error");
  };

  const counts = { all: devices.length, online: online.length, offline: offline.length };

  return (
    <>
      <div className="wallpaper" aria-hidden="true">
        <span className="blob b1" />
        <span className="blob b2" />
        <span className="blob b3" />
      </div>

      <header className="menubar glass">
        <div className="brand">
          <div className="logo"><Bolt size={16} /></div>
          <span>WakeWatch</span>
        </div>
        <div className="menubar-right">
          <span className={`live ${status}`}>
            <i />
            {LIVE_LABEL[status]}
          </span>
          <button
            className="icon-btn"
            onClick={() => setTheme(isDark ? "light" : "dark")}
            aria-label="Toggle light and dark mode"
          >
            {isDark ? <Sun size={16} /> : <Moon size={16} />}
          </button>
        </div>
      </header>

      <main className="container">
        <section className="hero">
          <div>
            <h1>Lab overview</h1>
            <p className="muted">Monitor and wake every PC from one place.</p>
          </div>
          <div className="hero-actions">
            {offline.length > 0 && (
              <button className={`btn ghost ${confirmAll ? "danger" : ""}`} onClick={wakeAll}>
                <Power size={16} />
                {confirmAll ? `Confirm: wake ${offline.length}` : `Wake all (${offline.length})`}
              </button>
            )}
            <button className="btn primary" onClick={() => setSheetOpen(true)}>
              <Plus size={16} /> Add PC
            </button>
          </div>
        </section>

        <section className="stats">
          <div className="stat glass"><span>Total PCs</span><b>{devices.length}</b></div>
          <div className="stat glass good"><span>Online</span><b>{online.length}</b></div>
          <div className="stat glass bad"><span>Offline</span><b>{offline.length}</b></div>
          <div className="stat glass"><span>Average CPU</span><b>{avgCpu === null ? "—" : `${avgCpu}%`}</b></div>
        </section>

        <section className="toolbar">
          <div className="segmented">
            {FILTERS.map(([key, label]) => (
              <button key={key} className={filter === key ? "active" : ""} onClick={() => setFilter(key)}>
                {label} <small>{counts[key]}</small>
              </button>
            ))}
          </div>
          <label className="search glass">
            <Search size={16} />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search name, IP or MAC"
              aria-label="Search PCs"
            />
          </label>
        </section>

        {status === "error" && (
          <div className="banner error">Can’t reach the WakeWatch server. Retrying automatically…</div>
        )}
        {status === "auth" && (
          <div className="banner error">Login required. Reload the page and sign in as admin.</div>
        )}

        {status === "loading" && devices.length === 0 ? (
          <div className="grid">
            {[0, 1, 2].map((i) => <div key={i} className="card glass skeleton" />)}
          </div>
        ) : devices.length === 0 && status === "ok" ? (
          <div className="empty glass">
            <div className="empty-icon"><Bolt size={28} /></div>
            <h2>No PCs yet</h2>
            <p className="muted">Add your first lab PC and it will show up here with live stats.</p>
            <button className="btn primary" onClick={() => setSheetOpen(true)}>
              <Plus size={16} /> Add PC
            </button>
          </div>
        ) : visible.length === 0 ? (
          <p className="muted center">No PCs match your filter.</p>
        ) : (
          <div className="grid">
            {visible.map((d) => (
              <DeviceCard key={d.name} device={d} onWake={wake} onRemove={remove} />
            ))}
          </div>
        )}
      </main>

      <AddSheet open={sheetOpen} onClose={() => setSheetOpen(false)} onAdded={refresh} toast={toast} />
      <Toasts toasts={toasts} />
    </>
  );
}
