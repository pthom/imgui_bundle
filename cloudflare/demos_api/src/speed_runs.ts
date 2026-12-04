// The API of the runs that visitors share from the speed benchmark (the playground's explorables/python_speed).
//   GET  /speed_runs?version=<n>  -> the shown runs of this version of the benchmark, newest first
//   POST /speed_runs              {version, owner, name, tag, device, system, runs_in, browser, python, processor,
//                                  cores, threads, gpu, python_speed, numpy_speed, javascript_speed, cpp_speed,
//                                  threads_speed, cpp_max_speed, gpu_speed} -> {id}
// A speed is in iterations per second. Python's and NumPy's are required: the others may be null (no JavaScript and
// no GPU step on the desktop, no C++ without a compiler).
// name: the machine, as its sender names it. The page sends none for a visitor, and shows the machine's hardware
// instead (its processor, its GPU). A script that runs the benchmark on a fleet of machines gives one.
// tag: a short word that tells a sender's runs apart ("lab-3"). The texts that hold a slur are refused (words.ts).
// A browser has one run per version of the benchmark: `owner` is a random key that it keeps, and its next run
// replaces the one it sent. The key is stored hashed, and never sent back.
// The admin (header "Authorization: Bearer <ADMIN_TOKEN>") also gets the hidden runs, may hide or show one, and may
// delete a hidden one:
//   POST   /speed_runs/<id>/status {status: "shown" | "hidden"} -> {status}
//   DELETE /speed_runs/<id> -> {deleted: <id>}
import { AdminEnv, BadRequest, CORS, isAdmin, json, number, rateLimited, readBody, rowId, senderKey, sha256, text, tooMany } from "./common";
import { holdsRefusedWord } from "./words";

const SPEEDS = ["python_speed", "numpy_speed", "javascript_speed", "cpp_speed", "threads_speed", "cpp_max_speed",
                "gpu_speed"];
const REQUIRED_SPEEDS = 2; // the first ones: Python's and NumPy's
const MIN_SPEED = 1e3; // a very wide range: it stops a zero or a typo, not a liar
const MAX_SPEED = 1e13;
const DEVICES = ["phone", "tablet", "computer"];
const SYSTEMS = ["macOS", "Windows", "Linux", "iOS", "Android", "other"];
const RUNS_IN = ["browser", "desktop"];
const MAX_NAME = 40;
const TAG = /^[A-Za-z0-9._-]{0,10}$/;
const MAX_BROWSER = 40;
const MAX_PYTHON = 20;
const MAX_PROCESSOR = 80;
const MAX_GPU = 120;
const OWNER = /^[A-Za-z0-9-]{16,64}$/;
const SENDS_PER_HOUR = 60; // per IP (an IPv6 /64): an office, a school or a meetup shares one
const MAX_RUNS = 1000; // listed: the newest ones
const LIST_SECONDS = 30; // the list is built again this often at most
// What a run tells of itself (not its owner, nor its version)
const COLUMNS = `id, name, tag, device, system, runs_in, browser, python, processor, cores, threads, gpu,
                 ${SPEEDS.join(", ")}, created`;

function oneOf(body: Record<string, unknown>, field: string, choices: string[]): string {
  const value = body[field];
  if (typeof value !== "string" || !choices.includes(value)) {
    throw new BadRequest(`${field}: one of ${choices.join(", ")} is expected`);
  }
  return value;
}

// A text of a run that the list shows: a slur is refused
function shownText(body: Record<string, unknown>, field: string, maxLength: number, required = false): string {
  const value = text(body, field, maxLength, required);
  if (holdsRefusedWord(value)) throw new BadRequest(`${field}: this text is not accepted here`);
  return value;
}

function tagOf(body: Record<string, unknown>): string {
  const tag = shownText(body, "tag", 10);
  if (!TAG.test(tag)) throw new BadRequest('tag: at most 10 letters, digits, "-", "_" or "."');
  return tag;
}

function versionOf(value: unknown): number {
  const version = Number(value);
  if (!Number.isInteger(version) || version < 1 || version > 10000) {
    throw new BadRequest("version: the benchmark's version is expected");
  }
  return version;
}

// The list is one row of JSON per version, in speed_runs_lists: a visit reads that row, not a thousand runs (D1
// counts the rows read). A run that arrives marks it stale, and it is built again LIST_SECONDS after its last build.
async function listRuns(env: Env, version: number): Promise<Response> {
  const list = await env.DB.prepare("SELECT runs, built, stale FROM speed_runs_lists WHERE version = ?1")
    .bind(version).first<{ runs: string; built: string; stale: number }>();
  const now = new Date();
  const isFresh = list !== null && (list.stale === 0 || now.getTime() - Date.parse(list.built) < LIST_SECONDS * 1000);
  let runs = list?.runs ?? "[]";
  if (!isFresh) {
    const { results } = await env.DB.prepare(
      `SELECT ${COLUMNS} FROM speed_runs WHERE version = ?1 AND status = 'shown' ORDER BY created DESC LIMIT ${MAX_RUNS}`,
    ).bind(version).all();
    runs = JSON.stringify(results);
    await env.DB.prepare(
      `INSERT INTO speed_runs_lists (version, runs, built, stale) VALUES (?1, ?2, ?3, 0)
       ON CONFLICT (version) DO UPDATE SET runs = excluded.runs, built = excluded.built, stale = 0`,
    ).bind(version, runs, now.toISOString()).run();
  }
  const headers = { ...CORS, "Content-Type": "application/json", "Cache-Control": `public, max-age=${LIST_SECONDS}` };
  return new Response(runs, { headers });
}

// The admin's list: every run of the version, the hidden ones too, read at each call
async function listAllRuns(env: Env, version: number): Promise<Response> {
  const { results } = await env.DB.prepare(
    `SELECT ${COLUMNS}, status FROM speed_runs WHERE version = ?1 ORDER BY created DESC LIMIT ${MAX_RUNS}`,
  ).bind(version).all();
  return json(results);
}

async function markStale(env: Env, version: number): Promise<void> {
  await env.DB.prepare("UPDATE speed_runs_lists SET stale = 1 WHERE version = ?1").bind(version).run();
}

async function addRun(request: Request, env: Env): Promise<Response> {
  const body = await readBody(request);
  const version = versionOf(body.version);
  if (typeof body.owner !== "string" || !OWNER.test(body.owner)) {
    throw new BadRequest("owner: 16 to 64 letters, digits or dashes are expected");
  }
  const isCount = (x: number) => Number.isInteger(x) && x >= 1 && x <= 4096;
  const machine = [
    shownText(body, "name", MAX_NAME), tagOf(body), oneOf(body, "device", DEVICES), oneOf(body, "system", SYSTEMS),
    oneOf(body, "runs_in", RUNS_IN), shownText(body, "browser", MAX_BROWSER), shownText(body, "python", MAX_PYTHON, true),
    shownText(body, "processor", MAX_PROCESSOR), number(body, "cores", isCount), number(body, "threads", isCount),
    shownText(body, "gpu", MAX_GPU),
  ];
  const speeds = SPEEDS.map((field, k) => {
    if (k >= REQUIRED_SPEEDS && (body[field] === null || body[field] === undefined)) return null;
    return number(body, field, (x) => x >= MIN_SPEED && x <= MAX_SPEED);
  });

  if (await rateLimited(env, "speed_run", await senderKey(request), SENDS_PER_HOUR)) {
    return tooMany("runs", SENDS_PER_HOUR);
  }
  // The browser's former run of this version, if any, becomes this one. Its status stays: a hidden run stays hidden.
  const fields = ["name", "tag", "device", "system", "runs_in", "browser", "python", "processor", "cores", "threads",
                  "gpu", ...SPEEDS, "created"];
  const values = [...machine, ...speeds, new Date().toISOString()];
  const id = await env.DB.prepare(
    `INSERT INTO speed_runs (version, owner, ${fields.join(", ")})
     VALUES (?1, ?2, ${fields.map((_, k) => `?${k + 3}`).join(", ")})
     ON CONFLICT (owner, version) DO UPDATE SET ${fields.map((field) => `${field} = excluded.${field}`).join(", ")}
     RETURNING id`,
  ).bind(version, await sha256(body.owner), ...values).first<number>("id");
  await markStale(env, version);
  return json({ id }, 201);
}

async function setStatus(request: Request, env: Env, runId: number): Promise<Response> {
  const status = (await readBody(request)).status;
  if (status !== "shown" && status !== "hidden") throw new BadRequest('status: "shown" or "hidden" is expected');
  const version = await env.DB.prepare("UPDATE speed_runs SET status = ?1 WHERE id = ?2 RETURNING version")
    .bind(status, runId).first<number>("version");
  if (version === null) return json({ error: "no such run" }, 404);
  await markStale(env, version);
  return json({ status });
}

async function deleteRun(env: Env, runId: number): Promise<Response> {
  // Only a hidden run: a deletion takes two steps
  const deleted = await env.DB.prepare("DELETE FROM speed_runs WHERE id = ?1 AND status = 'hidden'").bind(runId).run();
  if (deleted.meta.changes === 0) return json({ error: "no such hidden run (hide it first)" }, 404);
  return json({ deleted: runId });
}

// The routes under /speed_runs: `path` is the URL's path, split ("speed_runs", then an id, then an action)
export async function speedRuns(request: Request, env: AdminEnv, url: URL, path: string[]): Promise<Response> {
  if (path.length === 1) {
    if (request.method === "GET") {
      const version = versionOf(url.searchParams.get("version"));
      return (await isAdmin(request, env)) ? await listAllRuns(env, version) : await listRuns(env, version);
    }
    if (request.method === "POST") return await addRun(request, env);
    return json({ error: "not found" }, 404);
  }
  const runId = rowId(path[1], "run");
  const forAdmin = (path.length === 2 && request.method === "DELETE")
    || (path.length === 3 && request.method === "POST" && path[2] === "status");
  if (!forAdmin) return json({ error: "not found" }, 404);
  if (!(await isAdmin(request, env))) return json({ error: "for the admin only" }, 403);
  return path.length === 2 ? await deleteRun(env, runId) : await setStatus(request, env, runId);
}
