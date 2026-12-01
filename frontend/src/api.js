// Thin wrapper around the WakeWatch REST API.
async function request(method, url, body) {
  try {
    const res = await fetch(url, {
      method,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    });
    let data = null;
    try {
      data = await res.json();
    } catch {
      /* response had no JSON body */
    }
    return { ok: res.ok, status: res.status, data };
  } catch {
    return { ok: false, status: 0, data: null };
  }
}

export const api = {
  devices: () => request("GET", "/api/devices"),
  wake: (name) => request("POST", `/api/wake/${encodeURIComponent(name)}`),
  remove: (name) => request("DELETE", `/api/devices/${encodeURIComponent(name)}`),
  add: (name, mac) => request("POST", "/api/devices", { name, mac }),
  installCommand: () => request("GET", "/api/install-command"),
};

export const errorText = (res) =>
  res.status === 0 ? "Server unreachable" : res.data?.error || `Request failed (${res.status})`;
