-- The points that users share in the Julia map demo (the API: src/julia_points.ts)
CREATE TABLE IF NOT EXISTS points (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  c_re REAL NOT NULL,
  c_im REAL NOT NULL,
  view_width REAL NOT NULL,              -- the width of the map's view when shared
  max_iter INTEGER NOT NULL,             -- the iterations when shared
  story TEXT NOT NULL DEFAULT '',
  author TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'shown',  -- shown | hidden (the curation)
  created TEXT NOT NULL                  -- ISO 8601, UTC
);

CREATE TABLE IF NOT EXISTS votes (
  point_id INTEGER NOT NULL REFERENCES points(id),
  voter TEXT NOT NULL,                   -- a random id, kept by the client
  PRIMARY KEY (point_id, voter)
);

-- The rate limits (src/common.ts, rateLimited): one row per event, by kind ("submit", "vote", "list"...), with the
-- sender's IP hashed, deleted after an hour. Replaces the former `submissions` table (drop it after the deploy).
CREATE TABLE IF NOT EXISTS rate_limits (
  kind TEXT NOT NULL,
  sender TEXT NOT NULL,
  created TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS rate_limits_by_sender ON rate_limits (kind, sender);

-- The runs that visitors share from the speed benchmark (the API: src/speed_runs.ts). A speed is in iterations per
-- second, and NULL for a step that the machine did not run.
CREATE TABLE IF NOT EXISTS speed_runs (
  id INTEGER PRIMARY KEY,
  version INTEGER NOT NULL,              -- the benchmark's version: a run compares with the runs of its version
  owner TEXT NOT NULL,                   -- the hash of a random key that the sender's browser keeps
  name TEXT NOT NULL DEFAULT '',         -- the machine, as its sender names it ('': the page shows its hardware)
  tag TEXT NOT NULL DEFAULT '',          -- a short word that tells a sender's runs apart: "lab-3"
  device TEXT NOT NULL,                  -- phone | tablet | computer
  system TEXT NOT NULL,                  -- macOS | Windows | Linux | iOS | Android | other
  runs_in TEXT NOT NULL,                 -- browser | desktop
  browser TEXT NOT NULL DEFAULT '',      -- its name and version ('' on the desktop)
  python TEXT NOT NULL,                  -- Python's version
  processor TEXT NOT NULL DEFAULT '',    -- on the desktop: a browser hides it
  cores INTEGER NOT NULL,                -- as the browser, or the system, reports them
  threads INTEGER NOT NULL,              -- those of the step on all the cores
  gpu TEXT NOT NULL DEFAULT '',          -- its name, as the browser tells it
  python_speed REAL NOT NULL,
  numpy_speed REAL NOT NULL,
  javascript_speed REAL,
  cpp_speed REAL,
  threads_speed REAL,
  cpp_max_speed REAL,                    -- the C++ on all the cores, 8 pixels together (a 7th step, since Dec 2026)
  gpu_speed REAL,
  status TEXT NOT NULL DEFAULT 'shown',  -- shown | hidden (the curation)
  created TEXT NOT NULL                  -- ISO 8601, UTC: when the run was sent, or sent again
);
-- A database made before a column gets it by hand, once (not a statement of this file: a second run would fail):
--   ALTER TABLE speed_runs ADD COLUMN tag TEXT NOT NULL DEFAULT '';
--   ALTER TABLE speed_runs ADD COLUMN cpp_max_speed REAL;
CREATE UNIQUE INDEX IF NOT EXISTS speed_runs_by_owner ON speed_runs (owner, version);  -- one run per browser
CREATE INDEX IF NOT EXISTS speed_runs_by_version ON speed_runs (version, created);

-- The answer of GET /speed_runs, kept ready: one row per version of the benchmark (src/speed_runs.ts, listRuns)
CREATE TABLE IF NOT EXISTS speed_runs_lists (
  version INTEGER PRIMARY KEY,
  runs TEXT NOT NULL,                    -- the shown runs, newest first, in JSON
  built TEXT NOT NULL,                   -- ISO 8601, UTC
  stale INTEGER NOT NULL DEFAULT 0       -- 1: a run arrived, or changed, since `built`
);
