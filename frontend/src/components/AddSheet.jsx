import { useEffect, useState } from "react";
import { api, errorText } from "../api.js";
import { copyText } from "../hooks.js";
import { Check, Close, Copy } from "./icons.jsx";

export default function AddSheet({ open, onClose, onAdded, toast }) {
  const [tab, setTab] = useState("install");
  const [command, setCommand] = useState("Loading…");
  const [copied, setCopied] = useState(false);
  const [name, setName] = useState("");
  const [mac, setMac] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!open) return undefined;
    let live = true;
    api.installCommand().then((res) => {
      if (live) setCommand(res.ok ? res.data.command : "Could not load the command");
    });
    return () => {
      live = false;
    };
  }, [open]);

  useEffect(() => {
    if (!open) return undefined;
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  const copy = async () => {
    const ok = await copyText(command);
    if (ok) {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } else {
      toast("Select the command and copy it manually", "error");
    }
  };

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    const res = await api.add(name.trim(), mac.trim());
    setBusy(false);
    if (res.ok) {
      toast(`Added ${name.trim()}`, "success");
      setName("");
      setMac("");
      onAdded();
      onClose();
    } else {
      toast(errorText(res), "error");
    }
  };

  return (
    <div className="backdrop" onMouseDown={onClose}>
      <div
        className="sheet glass"
        role="dialog"
        aria-modal="true"
        aria-label="Add a PC"
        onMouseDown={(e) => e.stopPropagation()}
      >
        <div className="sheet-head">
          <h2>Add a PC</h2>
          <button className="icon-btn" onClick={onClose} aria-label="Close">
            <Close size={16} />
          </button>
        </div>

        <div className="segmented" role="tablist">
          <button className={tab === "install" ? "active" : ""} onClick={() => setTab("install")}>
            Install on the PC
          </button>
          <button className={tab === "manual" ? "active" : ""} onClick={() => setTab("manual")}>
            Add manually
          </button>
        </div>

        {tab === "install" ? (
          <div className="sheet-body">
            <p className="muted">
              Run this once on the lab PC. It installs the client, keeps Wake-on-LAN enabled and
              registers the PC automatically.
            </p>
            <code className="command">{command}</code>
            <button className="btn primary" onClick={copy}>
              {copied ? <Check size={16} /> : <Copy size={16} />}
              {copied ? "Copied" : "Copy command"}
            </button>
          </div>
        ) : (
          <form className="sheet-body" onSubmit={submit}>
            <p className="muted">For a PC that is switched off and has never run the client.</p>
            <label>
              Name
              <input value={name} onChange={(e) => setName(e.target.value)} placeholder="lab-pc-03" required />
            </label>
            <label>
              MAC address
              <input
                value={mac}
                onChange={(e) => setMac(e.target.value)}
                placeholder="AA:BB:CC:DD:EE:FF"
                spellCheck="false"
                required
              />
            </label>
            <button className="btn primary" disabled={busy}>
              {busy ? "Adding…" : "Add PC"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
