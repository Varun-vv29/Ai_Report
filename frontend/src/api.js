export const API_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");

async function request(method, path) {
  const res = await fetch(`${API_URL}${path}`, { method });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      detail = (await res.json()).detail ?? detail;
    } catch {
      /* not JSON */
    }
    const err = new Error(`${res.status} ${detail}`);
    err.status = res.status;
    err.detail = detail;
    throw err;
  }
  return res.json();
}

export const get = (path) => request("GET", path);
export const post = (path) => request("POST", path);
