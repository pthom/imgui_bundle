// What the demos' routes share: the answers in JSON, the checks of a request's body, the rate limits, the admin.

// ADMIN_TOKEN: a secret (wrangler secret put ADMIN_TOKEN; locally, in .dev.vars). Without it, nobody is admin
export type AdminEnv = Env & { ADMIN_TOKEN?: string };

const MAX_BODY = 4096; // in characters: the largest valid request is far smaller

export const CORS = {
  "Access-Control-Allow-Origin": "*", // the demos run on the desktop and in the playground; no cookies to protect
  "Access-Control-Allow-Methods": "GET, POST, DELETE, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type, Authorization",
};

export class BadRequest extends Error {}

export function json(body: unknown, status = 200, headers: Record<string, string> = {}): Response {
  return Response.json(body, { status, headers: { ...CORS, ...headers } });
}

export async function readBody(request: Request): Promise<Record<string, unknown>> {
  const length = Number(request.headers.get("Content-Length") ?? "0");
  if (length > 4 * MAX_BODY) throw new BadRequest("the request is too large"); // before reading it (4 bytes per character at most)
  const raw = await request.text();
  if (raw.length > MAX_BODY) throw new BadRequest("the request is too large");
  let body: unknown = null;
  try {
    body = JSON.parse(raw);
  } catch {
    // reported below
  }
  if (typeof body !== "object" || body === null || Array.isArray(body)) {
    throw new BadRequest("a JSON object is expected");
  }
  return body as Record<string, unknown>;
}

export function text(body: Record<string, unknown>, field: string, maxLength: number, required: boolean): string {
  const value = body[field] ?? "";
  if (typeof value !== "string") throw new BadRequest(`${field}: a string is expected`);
  const s = value.trim();
  if (required && s.length === 0) throw new BadRequest(`${field} is required`);
  if ([...s].length > maxLength) throw new BadRequest(`${field}: at most ${maxLength} characters`);
  if (/[\u0000-\u001f\u007f]/.test(s)) throw new BadRequest(`${field}: no control characters`); // one line of text
  return s;
}

export function number(body: Record<string, unknown>, field: string, isValid: (x: number) => boolean): number {
  const value = body[field];
  if (typeof value !== "number" || !Number.isFinite(value) || !isValid(value)) {
    throw new BadRequest(`${field}: a number in range is expected`);
  }
  return value;
}

// The id in a route such as /julia_points/<id>: a number (else parseInt gives NaN, and D1 a 500)
export function rowId(segment: string, what: string): number {
  if (!/^[0-9]{1,9}$/.test(segment)) throw new BadRequest(`the ${what}'s id is a number`);
  return Number.parseInt(segment, 10);
}

export async function sha256(s: string): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

// The sender, for the rate limits: its IP, hashed; an IPv6 address by its /64 (a user has the whole block)
export async function senderKey(request: Request): Promise<string> {
  const ip = request.headers.get("CF-Connecting-IP") ?? "";
  const block = ip.includes(":") ? ip.split(":").slice(0, 4).join(":") : ip;
  return sha256(block);
}

// A rate limit, reusable by any route: at most `limit` events of a `kind` ("submit", "vote"...) per sender in the
// last hour. Counts the sender's events, and records this one when it passes; true when the sender is over the limit.
// The events older than an hour go away as they are counted (the table stays small).
export async function rateLimited(env: Env, kind: string, sender: string, limit: number): Promise<boolean> {
  const now = new Date();
  const hourAgo = new Date(now.getTime() - 3600_000).toISOString();
  await env.DB.prepare("DELETE FROM rate_limits WHERE created < ?1").bind(hourAgo).run();
  const recent = await env.DB.prepare("SELECT COUNT(*) AS n FROM rate_limits WHERE kind = ?1 AND sender = ?2")
    .bind(kind, sender).first<number>("n");
  if ((recent ?? 0) >= limit) return true;
  await env.DB.prepare("INSERT INTO rate_limits (kind, sender, created) VALUES (?1, ?2, ?3)")
    .bind(kind, sender, now.toISOString()).run();
  return false;
}

export function tooMany(what: string, limit: number): Response {
  return json({ error: `at most ${limit} ${what} per hour: try again later` }, 429);
}

export async function isAdmin(request: Request, env: AdminEnv): Promise<boolean> {
  if (!env.ADMIN_TOKEN) return false;
  const sent = new TextEncoder().encode(request.headers.get("Authorization") ?? "");
  const expected = new TextEncoder().encode(`Bearer ${env.ADMIN_TOKEN}`);
  return sent.byteLength === expected.byteLength && crypto.subtle.timingSafeEqual(sent, expected);
}
