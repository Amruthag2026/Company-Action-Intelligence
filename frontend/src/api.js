// All calls go through here so errors always become a readable message (never a stack trace).
export async function api(path, opts = {}) {
  let res;
  try {
    res = await fetch(path, { headers: { "Content-Type": "application/json" }, ...opts, body: opts.body ? JSON.stringify(opts.body) : undefined });
  } catch {
    throw new Error("Can't reach the backend. Is it running on port 8001?");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data?.error?.user_message || data?.detail || "Something went wrong. Please try again.");
  return data;
}
