// The demos' API: a Worker with a D1 database. Each demo has its routes, in a file of its own:
//   /julia_points...  the points that users share in the Julia map demo (julia_points.ts)
//   /speed_runs...    the runs that visitors share from the speed benchmark (speed_runs.ts)
// Errors answer {error: "..."}, with a status of 400, 403, 404 or 429. The tables are in schema.sql.
import { AdminEnv, BadRequest, CORS, json } from "./common";
import { juliaPoints } from "./julia_points";
import { speedRuns } from "./speed_runs";

export default {
  async fetch(request, env): Promise<Response> {
    if (request.method === "OPTIONS") return new Response(null, { headers: CORS });
    const url = new URL(request.url);
    const path = url.pathname.split("/").filter(Boolean);
    try {
      if (path[0] === "julia_points") return await juliaPoints(request, env, url, path);
      if (path[0] === "speed_runs") return await speedRuns(request, env, url, path);
      return json({ error: "not found" }, 404);
    } catch (e) {
      if (e instanceof BadRequest) return json({ error: e.message }, 400);
      throw e;
    }
  },
} satisfies ExportedHandler<AdminEnv>;
