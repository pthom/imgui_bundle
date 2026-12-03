// The API of the points that users share in the Julia map demo (the playground's explorables/julia_map).
//   GET  /julia_points?voter=<id>  -> the shown points, newest first, with their votes and whether this voter voted
//   POST /julia_points             {name, c_re, c_im, view_width, max_iter, story, author} -> {id}
//   POST /julia_points/<id>/vote   {voter, vote: true | false} -> {votes}
// The admin (header "Authorization: Bearer <ADMIN_TOKEN>") also gets the hidden points, may hide or show one, and
// may delete a hidden one (with its votes):
//   POST   /julia_points/<id>/status {status: "shown" | "hidden"} -> {status}
//   DELETE /julia_points/<id> -> {deleted: <id>}
import { AdminEnv, BadRequest, isAdmin, json, number, rateLimited, readBody, rowId, senderKey, text, tooMany } from "./common";

const MAX_NAME = 40;
const MAX_STORY = 300;
const MAX_AUTHOR = 40;
const SUBMISSIONS_PER_HOUR = 5; // per IP (an IPv6 /64)
const VOTES_PER_HOUR = 30; // per IP: a voter id is any string, so the IP is what bounds the votes
const READS_PER_HOUR = 300; // per IP: a GET reads every point, with its votes
const VOTER_ID = /^[A-Za-z0-9-]{8,64}$/;

async function listPoints(request: Request, env: Env, voter: string, admin: boolean): Promise<Response> {
  if (await rateLimited(env, "list", await senderKey(request), READS_PER_HOUR)) return tooMany("reads", READS_PER_HOUR);
  const { results } = await env.DB.prepare(
    `SELECT id, name, c_re, c_im, view_width, max_iter, story, author, created, status,
            (SELECT COUNT(*) FROM votes WHERE point_id = points.id) AS votes,
            EXISTS (SELECT 1 FROM votes WHERE point_id = points.id AND voter = ?1) AS voted_by_me
     FROM points WHERE status = 'shown' OR ?2 ORDER BY created DESC LIMIT 1000`,
  ).bind(voter, admin ? 1 : 0).all<{ voted_by_me: number }>();
  const points = results.map((point) => ({ ...point, voted_by_me: point.voted_by_me === 1 }));
  return json(points, 200, admin ? {} : { "Cache-Control": "public, max-age=30" }); // the edge answers the bursts
}

async function setStatus(request: Request, env: Env, pointId: number): Promise<Response> {
  const status = (await readBody(request)).status;
  if (status !== "shown" && status !== "hidden") throw new BadRequest('status: "shown" or "hidden" is expected');
  const changed = await env.DB.prepare("UPDATE points SET status = ?1 WHERE id = ?2").bind(status, pointId).run();
  if (changed.meta.changes === 0) return json({ error: "no such point" }, 404);
  return json({ status });
}

async function deletePoint(env: Env, pointId: number): Promise<Response> {
  // Only a hidden point: a deletion takes two steps. Its votes go first (they refer to it), in the same transaction
  const [, deleted] = await env.DB.batch([
    env.DB.prepare(`DELETE FROM votes WHERE point_id = ?1
                    AND EXISTS (SELECT 1 FROM points WHERE id = ?1 AND status = 'hidden')`).bind(pointId),
    env.DB.prepare("DELETE FROM points WHERE id = ?1 AND status = 'hidden'").bind(pointId),
  ]);
  if (deleted.meta.changes === 0) return json({ error: "no such hidden point (hide it first)" }, 404);
  return json({ deleted: pointId });
}

async function addPoint(request: Request, env: Env): Promise<Response> {
  const body = await readBody(request);
  const name = text(body, "name", MAX_NAME, true);
  const story = text(body, "story", MAX_STORY, false);
  const author = text(body, "author", MAX_AUTHOR, false);
  const c_re = number(body, "c_re", (x) => Math.abs(x) <= 2.5);
  const c_im = number(body, "c_im", (x) => Math.abs(x) <= 2.5);
  if (Math.hypot(c_re, c_im) > 2.5) throw new BadRequest("c: |c| <= 2.5 is expected");
  const view_width = number(body, "view_width", (x) => x > 0 && x <= 10);
  const max_iter = number(body, "max_iter", (x) => Number.isInteger(x) && x >= 10 && x <= 250);

  if (await rateLimited(env, "submit", await senderKey(request), SUBMISSIONS_PER_HOUR)) {
    return tooMany("points", SUBMISSIONS_PER_HOUR);
  }
  const now = new Date();
  const id = await env.DB.prepare(
    `INSERT INTO points (name, c_re, c_im, view_width, max_iter, story, author, created)
     VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8) RETURNING id`,
  ).bind(name, c_re, c_im, view_width, max_iter, story, author, now.toISOString()).first<number>("id");
  return json({ id }, 201);
}

async function vote(request: Request, env: Env, pointId: number): Promise<Response> {
  const body = await readBody(request);
  const voter = body.voter;
  if (typeof voter !== "string" || !VOTER_ID.test(voter)) {
    throw new BadRequest("voter: 8 to 64 letters, digits or dashes are expected");
  }
  if (typeof body.vote !== "boolean") throw new BadRequest("vote: true or false is expected");
  if (await rateLimited(env, "vote", await senderKey(request), VOTES_PER_HOUR)) return tooMany("votes", VOTES_PER_HOUR);
  const shown = await env.DB.prepare("SELECT 1 AS shown FROM points WHERE id = ?1 AND status = 'shown'")
    .bind(pointId).first();
  if (shown === null) return json({ error: "no such point" }, 404);
  const statement = body.vote
    ? "INSERT OR IGNORE INTO votes (point_id, voter) VALUES (?1, ?2)"
    : "DELETE FROM votes WHERE point_id = ?1 AND voter = ?2";
  await env.DB.prepare(statement).bind(pointId, voter).run();
  const votes = await env.DB.prepare("SELECT COUNT(*) AS n FROM votes WHERE point_id = ?1")
    .bind(pointId).first<number>("n");
  return json({ votes });
}

// The routes under /julia_points: `path` is the URL's path, split ("julia_points", then an id, then an action)
export async function juliaPoints(request: Request, env: AdminEnv, url: URL, path: string[]): Promise<Response> {
  if (path.length === 1) {
    const admin = await isAdmin(request, env);
    if (request.method === "GET") {
      return await listPoints(request, env, url.searchParams.get("voter") ?? "", admin);
    }
    if (request.method === "POST") return await addPoint(request, env);
    return json({ error: "not found" }, 404);
  }
  const pointId = rowId(path[1], "point");
  if (path.length === 2 && request.method === "DELETE") {
    if (!(await isAdmin(request, env))) return json({ error: "for the admin only" }, 403);
    return await deletePoint(env, pointId);
  }
  if (path.length === 3 && request.method === "POST") {
    if (path[2] === "vote") return await vote(request, env, pointId);
    if (path[2] === "status") {
      if (!(await isAdmin(request, env))) return json({ error: "for the admin only" }, 403);
      return await setStatus(request, env, pointId);
    }
  }
  return json({ error: "not found" }, 404);
}
