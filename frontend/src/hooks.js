import { useCallback, useEffect, useState } from "react";
import { api } from "./api.js";

// Polls /api/devices. status: loading | ok | error | auth
export function useDevices(intervalMs = 3000) {
  const [devices, setDevices] = useState([]);
  const [status, setStatus] = useState("loading");

  const refresh = useCallback(async () => {
    const res = await api.devices();
    if (res.ok && Array.isArray(res.data)) {
      setDevices(res.data);
      setStatus("ok");
    } else {
      setStatus(res.status === 401 ? "auth" : "error");
    }
  }, []);

  useEffect(() => {
    refresh();
    const id = setInterval(refresh, intervalMs);
    return () => clearInterval(id);
  }, [refresh, intervalMs]);

  return { devices, status, refresh };
}

// Clipboard that also works on plain http:// pages (lab servers are not "secure contexts").
export async function copyText(text) {
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      return true;
    }
  } catch {
    /* fall through to legacy method */
  }
  const area = document.createElement("textarea");
  area.value = text;
  area.style.position = "fixed";
  area.style.opacity = "0";
  document.body.appendChild(area);
  area.select();
  let ok = false;
  try {
    ok = document.execCommand("copy");
  } catch {
    ok = false;
  }
  document.body.removeChild(area);
  return ok;
}

export function formatAgo(seconds) {
  if (seconds < 60) return `${seconds}s`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h`;
  return `${Math.floor(seconds / 86400)}d`;
}
