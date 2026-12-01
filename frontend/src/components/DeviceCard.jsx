import { useEffect, useRef, useState } from "react";
import Ring from "./Ring.jsx";
import { Monitor, Power } from "./icons.jsx";
import { formatAgo } from "../hooks.js";

export default function DeviceCard({ device, onWake, onRemove }) {
  const [waking, setWaking] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const timers = useRef([]);

  useEffect(() => () => timers.current.forEach(clearTimeout), []);
  useEffect(() => {
    if (device.online) setWaking(false);
  }, [device.online]);

  const later = (fn, ms) => timers.current.push(setTimeout(fn, ms));

  const wake = async () => {
    setWaking(true);
    await onWake(device);
    later(() => setWaking(false), 30000); // give the PC time to boot
  };

  const remove = () => {
    if (!confirming) {
      setConfirming(true);
      later(() => setConfirming(false), 3000);
      return;
    }
    onRemove(device);
  };

  return (
    <article className={`card glass ${device.online ? "is-online" : "is-offline"}`}>
      <header className="card-head">
        <div className="device-icon"><Monitor size={20} /></div>
        <div className="card-title">
          <h3>{device.name}</h3>
          <span className="sub">{device.ip || "No IP yet"}</span>
        </div>
        <span className={`pill ${device.online ? "on" : "off"}`}>
          <i />
          {device.online ? "Online" : "Offline"}
        </span>
      </header>

      {device.online ? (
        <div className="rings">
          <Ring value={device.cpu} label="CPU" />
          <Ring value={device.ram} label="RAM" />
        </div>
      ) : (
        <p className="lastseen">
          {device.last_seen_ago == null
            ? "Never seen online"
            : `Last seen ${formatAgo(device.last_seen_ago)} ago`}
        </p>
      )}

      <dl className="meta">
        <div><dt>MAC</dt><dd>{device.mac}</dd></div>
        {device.broadcast && <div><dt>Broadcast</dt><dd>{device.broadcast}</dd></div>}
      </dl>

      <footer className="card-actions">
        {!device.online && (
          <button className="btn primary grow" onClick={wake} disabled={waking}>
            <Power size={16} />
            {waking ? "Waking…" : "Wake"}
          </button>
        )}
        <button className={`btn ghost ${confirming ? "danger" : ""}`} onClick={remove}>
          {confirming ? "Confirm" : "Remove"}
        </button>
      </footer>
    </article>
  );
}
