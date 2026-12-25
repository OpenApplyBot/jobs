import { McpServer } from "@modelcontextprotocol/server";
import { createMcpHandler } from "agents/mcp/server";
import { z } from "zod";

interface Env {
  DB: D1Database;
  INGEST_TOKEN: string;
}

interface JobRow {
  job_id: string;
  title: string;
  apply_url: string;
  company: string;
  company_slug: string;
  location: string;
  department: string;
  employment_type: string;
  work_mode: string;
  experience_level: string;
  skills_json: string;
  compensation: string;
  is_internship: number;
  first_seen: string;
  last_seen: string;
  posted_at: string;
  metadata_json: string;
}

interface SearchFilters {
  q?: string;
  location?: string | string[];
  skills?: string[];
  internship?: boolean;
  remote?: boolean;
  employment_type?: string;
  experience_level?: string;
  limit?: number;
  cursor?: string;
}

const MAX_LIMIT = 50;
const MAX_QUERY_TERMS = 8;
const MAX_INGEST_BATCH = 50;
const CORS_HEADERS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type, Authorization",
  "Access-Control-Max-Age": "86400",
};

function json(data: unknown, status = 200, extraHeaders: Record<string, string> = {}) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "public, max-age=30, s-maxage=60",
      "X-Content-Type-Options": "nosniff",
      ...CORS_HEADERS,
      ...extraHeaders,
    },
  });
}

function error(message: string, status = 400) {
  return json({ error: message }, status, { "Cache-Control": "no-store" });
}

function cleanText(value: unknown, maxLength = 500): string {
  if (typeof value !== "string") return "";
  return value.replace(/[\u0000-\u001f\u007f]/g, " ").replace(/\s+/g, " ").trim().slice(0, maxLength);
}

function parseList(value: string | null): string[] {
  if (!value) return [];
  return [...new Set(value.split(",").map((item) => cleanText(item, 100)).filter(Boolean))].slice(0, 10);
}

function parseBoolean(value: string | null): boolean | undefined {
  if (value === null) return undefined;
  if (value === "true" || value === "1") return true;
  if (value === "false" || value === "0") return false;
  return undefined;
}

function encodeCursor(value: string): string {
  return btoa(value).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/g, "");
}

function decodeCursor(value: string): { lastSeen: string; id: string } | null {
  try {
    const base64 = value.replace(/-/g, "+").replace(/_/g, "/");
    const padded = base64 + "=".repeat((4 - (base64.length % 4)) % 4);
    const decoded = atob(padded);
    const separator = decoded.lastIndexOf("|");
    if (separator < 1) return null;
    const lastSeen = decoded.slice(0, separator);
    const id = decoded.slice(separator + 1);
    if (!Number.isFinite(Date.parse(lastSeen)) || !/^[a-f0-9]{24}$/i.test(id)) return null;
    return { lastSeen, id };
  } catch {
    return null;
  }
}

function safeJob(row: JobRow) {
  let skills: string[] = [];
  let metadata: Record<string, unknown> = {};
  try {
    const parsed = JSON.parse(row.skills_json);
    if (Array.isArray(parsed)) skills = parsed.filter((item): item is string => typeof item === "string");
  } catch { /* Ignore malformed metadata. */ }
  try {
    const parsed = JSON.parse(row.metadata_json);
    if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) metadata = parsed;
  } catch { /* Ignore malformed metadata. */ }

  return {
    id: row.job_id,
    title: row.title,
    apply_url: row.apply_url,
    company: row.company,
    location: row.location,
    department: row.department,
    employment_type: row.employment_type,
    work_mode: row.work_mode,
    experience_level: row.experience_level,
    skills,
    compensation: row.compensation || null,
    is_internship: row.is_internship === 1,
    first_seen: row.first_seen,
    last_seen: row.last_seen,
    posted_at: row.posted_at || null,
    metadata,
  };
}

function addLike(
  where: string[],
  bindings: (string | number)[],
  expression: string,
  value: string,
) {
  const cleaned = cleanText(value, 100);
  if (!cleaned) return;
  where.push(expression + " LIKE ?");
  bindings.push("%" + cleaned + "%");
}

async function searchJobs(env: Env, filters: SearchFilters) {
  const where = [
    "snapshot_id = (SELECT current_snapshot_id FROM catalog_state WHERE id = 1)",
  ];
  const bindings: (string | number)[] = [];

  const terms = cleanText(filters.q, 240).toLowerCase().split(/\s+/).filter(Boolean).slice(0, MAX_QUERY_TERMS);
  for (const term of terms) {
    const pattern = "%" + term + "%";
    where.push("(lower(title) LIKE ? OR lower(company) LIKE ? OR lower(location) LIKE ? OR lower(department) LIKE ? OR lower(skills_json) LIKE ?)");
    bindings.push(pattern, pattern, pattern, pattern, pattern);
  }

  const locations = Array.isArray(filters.location)
    ? filters.location.slice(0, 10)
    : filters.location ? [filters.location] : [];
  if (locations.length) {
    where.push("(" + locations.map(() => "lower(location) LIKE ?").join(" OR ") + ")");
    for (const location of locations) bindings.push("%" + cleanText(location, 100).toLowerCase() + "%");
  }

  if (filters.skills?.length) {
    for (const skill of filters.skills.slice(0, 10)) {
      where.push("lower(skills_json) LIKE ?");
      bindings.push("%" + cleanText(skill, 80).toLowerCase() + "%");
    }
  }

  if (filters.internship !== undefined) {
    where.push("is_internship = ?");
    bindings.push(filters.internship ? 1 : 0);
  }
  if (filters.remote !== undefined) {
    where.push(filters.remote ? "lower(work_mode) LIKE ?" : "lower(work_mode) NOT LIKE ?");
    bindings.push("%remote%");
  }
  addLike(where, bindings, "lower(employment_type)", filters.employment_type || "");
  addLike(where, bindings, "lower(experience_level)", filters.experience_level || "");

  const cursor = filters.cursor ? decodeCursor(filters.cursor) : null;
  if (filters.cursor && !cursor) throw new Error("Invalid pagination cursor");
  if (cursor) {
    where.push("(last_seen < ? OR (last_seen = ? AND job_id < ?))");
    bindings.push(cursor.lastSeen, cursor.lastSeen, cursor.id);
  }

  const limit = Math.min(MAX_LIMIT, Math.max(1, Number(filters.limit) || 20));
  const statement = env.DB.prepare(
    "SELECT job_id, title, apply_url, company, company_slug, location, department, " +
    "employment_type, work_mode, experience_level, skills_json, compensation, " +
    "is_internship, first_seen, last_seen, posted_at, metadata_json " +
    "FROM jobs WHERE " + where.join(" AND ") +
    " ORDER BY last_seen DESC, job_id DESC LIMIT ?",
  ).bind(...bindings, limit + 1);

  const result = await statement.all<JobRow>();
  const rows = result.results || [];
  const hasMore = rows.length > limit;
  const page = rows.slice(0, limit);
  const last = page[page.length - 1];

  return {
    jobs: page.map(safeJob),
    next_cursor: hasMore && last ? encodeCursor(last.last_seen + "|" + last.job_id) : null,
  };
}

async function getJob(env: Env, id: string) {
  const row = await env.DB.prepare(
    "SELECT job_id, title, apply_url, company, company_slug, location, department, " +
    "employment_type, work_mode, experience_level, skills_json, compensation, " +
    "is_internship, first_seen, last_seen, posted_at, metadata_json " +
    "FROM jobs WHERE job_id = ? " +
    "AND snapshot_id = (SELECT current_snapshot_id FROM catalog_state WHERE id = 1) LIMIT 1",
  ).bind(id).first<JobRow>();
  return row ? safeJob(row) : null;
}

async function listJobFilters(env: Env) {
  const snapshot = "snapshot_id = (SELECT current_snapshot_id FROM catalog_state WHERE id = 1)";
  const [locations, employmentTypes, workModes, experienceLevels] = await Promise.all([
    env.DB.prepare("SELECT DISTINCT location AS value FROM jobs WHERE " + snapshot + " AND location != '' ORDER BY value LIMIT 100").all<{ value: string }>(),
    env.DB.prepare("SELECT DISTINCT employment_type AS value FROM jobs WHERE " + snapshot + " AND employment_type != '' ORDER BY value LIMIT 50").all<{ value: string }>(),
    env.DB.prepare("SELECT DISTINCT work_mode AS value FROM jobs WHERE " + snapshot + " AND work_mode != '' ORDER BY value LIMIT 20").all<{ value: string }>(),
    env.DB.prepare("SELECT DISTINCT experience_level AS value FROM jobs WHERE " + snapshot + " AND experience_level != '' ORDER BY value LIMIT 20").all<{ value: string }>(),
  ]);
  return {
    locations: (locations.results || []).map((row) => row.value),
    employment_types: (employmentTypes.results || []).map((row) => row.value),
    work_modes: (workModes.results || []).map((row) => row.value),
    experience_levels: (experienceLevels.results || []).map((row) => row.value),
  };
}

function createMcpServer(env: Env) {
  const server = new McpServer({ name: "OpenApplyBot", version: "0.1.0" });

  server.registerTool(
    "search_jobs",
    {
      description: "Search recently observed employer-direct jobs. Returns job title, official apply URL, and factual metadata for matching. Results are limited to the active published snapshot.",
      inputSchema: z.object({
        q: z.string().max(240).optional(),
        location: z.array(z.string().max(100)).max(10).optional(),
        skills: z.array(z.string().max(80)).max(10).optional(),
        internship: z.boolean().optional(),
        remote: z.boolean().optional(),
        employment_type: z.string().max(100).optional(),
        experience_level: z.string().max(100).optional(),
        limit: z.number().int().min(1).max(MAX_LIMIT).optional(),
        cursor: z.string().max(200).optional(),
      }),
    },
    async (input) => {
      try {
        const result = await searchJobs(env, input);
        return { content: [{ type: "text", text: JSON.stringify(result) }] };
      } catch (cause) {
        const message = cause instanceof Error ? cause.message : "Job search failed";
        return { content: [{ type: "text", text: "Error: " + message }], isError: true };
      }
    },
  );

  server.registerTool(
    "get_job",
    {
      description: "Retrieve one recently observed job by its OpenApplyBot ID.",
      inputSchema: z.object({ id: z.string().regex(/^[a-f0-9]{24}$/i) }),
    },
    async ({ id }) => {
      const job = await getJob(env, id);
      return {
        content: [{ type: "text", text: job ? JSON.stringify(job) : "Job not found in the active snapshot." }],
        isError: !job,
      };
    },
  );

  server.registerTool(
    "list_job_filters",
    {
      description: "List currently available locations, employment types, work modes, and experience levels for job-search filters.",
      inputSchema: z.object({}),
    },
    async () => ({
      content: [{ type: "text", text: JSON.stringify(await listJobFilters(env)) }],
    }),
  );

  return server;
}

function safeApplyUrl(value: unknown): string | null {
  const raw = cleanText(value, 2000);
  try {
    const url = new URL(raw);
    if (url.protocol !== "https:" || !url.hostname || url.username || url.password) return null;
    if (url.hostname === "localhost" || url.hostname.endsWith(".local") || url.hostname.endsWith(".internal")) return null;
    return url.toString();
  } catch {
    return null;
  }
}

function isIsoDate(value: unknown): value is string {
  return typeof value === "string" && value.length <= 40 && Number.isFinite(Date.parse(value));
}

function normalizeIncomingJob(raw: unknown, snapshotId: string) {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) return null;
  const job = raw as Record<string, unknown>;
  const id = cleanText(job.id, 24);
  const title = cleanText(job.title, 500);
  const applyUrl = safeApplyUrl(job.apply_url);
  const company = cleanText(job.company, 200);
  const firstSeen = job.first_seen;
  const lastSeen = job.last_seen;
  if (!/^[a-f0-9]{24}$/i.test(id) || !title || !applyUrl || !company || !isIsoDate(firstSeen) || !isIsoDate(lastSeen)) return null;

  const skills = Array.isArray(job.skills)
    ? [...new Set(job.skills.filter((item): item is string => typeof item === "string").map((item) => cleanText(item, 80)).filter(Boolean))].slice(0, 40)
    : [];
  const metadataInput = job.metadata && typeof job.metadata === "object" && !Array.isArray(job.metadata)
    ? job.metadata as Record<string, unknown>
    : {};
  const metadata: Record<string, unknown> = {};
  for (const key of ["graduation_batches", "paid", "off_campus", "visa_sponsorship", "deadline", "eligible_countries", "remote_scope"]) {
    if (key in metadataInput) metadata[key] = metadataInput[key];
  }

  return {
    job_id: id,
    snapshot_id: snapshotId,
    title,
    apply_url: applyUrl,
    company,
    company_slug: cleanText(job.company_slug, 120),
    location: cleanText(job.location, 500),
    department: cleanText(job.department, 200),
    employment_type: cleanText(job.employment_type, 100),
    work_mode: cleanText(job.work_mode, 40) || "Unknown",
    experience_level: cleanText(job.experience_level, 80) || "Unknown",
    skills_json: JSON.stringify(skills),
    compensation: cleanText(job.compensation, 200),
    is_internship: job.is_internship === true ? 1 : 0,
    first_seen: firstSeen,
    last_seen: lastSeen,
    posted_at: isIsoDate(job.posted_at) ? job.posted_at : "",
    metadata_json: JSON.stringify(metadata),
  };
}

function ingestTokenMatches(request: Request, expected: string): boolean {
  const actual = request.headers.get("Authorization") || "";
  const wanted = "Bearer " + expected;
  if (!expected || actual.length !== wanted.length) return false;
  let difference = 0;
  for (let index = 0; index < actual.length; index += 1) {
    difference |= actual.charCodeAt(index) ^ wanted.charCodeAt(index);
  }
  return difference === 0;
}

async function ingestBatch(request: Request, env: Env) {
  if (!ingestTokenMatches(request, env.INGEST_TOKEN)) return error("Unauthorized", 401);
  const contentLength = Number(request.headers.get("Content-Length") || 0);
  if (contentLength > 500_000) return error("Request body is too large", 413);

  let rawBody = "";
  try {
    rawBody = await request.text();
  } catch {
    return error("Expected a JSON request body");
  }
  if (rawBody.length > 500_000) return error("Request body is too large", 413);

  let body: unknown;
  try {
    body = JSON.parse(rawBody);
  } catch {
    return error("Expected a JSON request body");
  }

  if (!body || typeof body !== "object" || Array.isArray(body)) return error("Invalid request body");
  const input = body as Record<string, unknown>;
  const snapshotId = cleanText(input.snapshot_id, 64);
  if (!/^[a-f0-9-]{16,64}$/i.test(snapshotId)) return error("Invalid snapshot_id");
  if (!Array.isArray(input.jobs) || input.jobs.length < 1 || input.jobs.length > MAX_INGEST_BATCH) {
    return error("jobs must contain between 1 and " + MAX_INGEST_BATCH + " records");
  }

  const jobs = input.jobs.map((job) => normalizeIncomingJob(job, snapshotId));
  if (jobs.some((job) => !job)) return error("One or more jobs failed validation");

  const statements = jobs.map((job) => env.DB.prepare(
    "INSERT INTO jobs (job_id, snapshot_id, title, apply_url, company, company_slug, location, " +
    "department, employment_type, work_mode, experience_level, skills_json, compensation, " +
    "is_internship, first_seen, last_seen, posted_at, metadata_json) " +
    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) " +
    "ON CONFLICT(job_id, snapshot_id) DO UPDATE SET snapshot_id = excluded.snapshot_id, title = excluded.title, " +
    "apply_url = excluded.apply_url, company = excluded.company, company_slug = excluded.company_slug, " +
    "location = excluded.location, department = excluded.department, employment_type = excluded.employment_type, " +
    "work_mode = excluded.work_mode, experience_level = excluded.experience_level, skills_json = excluded.skills_json, " +
    "compensation = excluded.compensation, is_internship = excluded.is_internship, first_seen = excluded.first_seen, " +
    "last_seen = excluded.last_seen, posted_at = excluded.posted_at, metadata_json = excluded.metadata_json",
  ).bind(
    job!.job_id, job!.snapshot_id, job!.title, job!.apply_url, job!.company, job!.company_slug,
    job!.location, job!.department, job!.employment_type, job!.work_mode, job!.experience_level,
    job!.skills_json, job!.compensation, job!.is_internship, job!.first_seen, job!.last_seen,
    job!.posted_at, job!.metadata_json,
  ));

  await env.DB.batch(statements);
  return json({ accepted: jobs.length, snapshot_id: snapshotId }, 200, { "Cache-Control": "no-store" });
}

async function completeIngest(request: Request, env: Env) {
  if (!ingestTokenMatches(request, env.INGEST_TOKEN)) return error("Unauthorized", 401);
  const contentLength = Number(request.headers.get("Content-Length") || 0);
  if (contentLength > 8_192) return error("Request body is too large", 413);

  let rawBody = "";
  try {
    rawBody = await request.text();
  } catch {
    return error("Expected a JSON request body");
  }
  if (rawBody.length > 8_192) return error("Request body is too large", 413);

  let body: unknown;
  try {
    body = JSON.parse(rawBody);
  } catch {
    return error("Expected a JSON request body");
  }
  if (!body || typeof body !== "object" || Array.isArray(body)) return error("Invalid request body");
  const snapshotId = cleanText((body as Record<string, unknown>).snapshot_id, 64);
  if (!/^[a-f0-9-]{16,64}$/i.test(snapshotId)) return error("Invalid snapshot_id");

  const count = await env.DB.prepare("SELECT COUNT(*) AS count FROM jobs WHERE snapshot_id = ?")
    .bind(snapshotId)
    .first<{ count: number }>();
  if (!count || count.count < 1) return error("Refusing to publish an empty snapshot", 409);

  const publishedAt = new Date().toISOString();
  await env.DB.batch([
    env.DB.prepare("UPDATE catalog_state SET current_snapshot_id = ?, synced_at = ? WHERE id = 1")
      .bind(snapshotId, publishedAt),
    env.DB.prepare("DELETE FROM jobs WHERE snapshot_id != ?").bind(snapshotId),
  ]);

  return json({ published: true, jobs: count.count, snapshot_id: snapshotId, synced_at: publishedAt }, 200, {
    "Cache-Control": "no-store",
  });
}

async function handleRest(request: Request, env: Env): Promise<Response> {
  const url = new URL(request.url);
  const path = url.pathname;

  if (request.method === "OPTIONS") {
    return new Response(null, { status: 204, headers: CORS_HEADERS });
  }

  if (request.method === "GET" && path === "/health") {
    const state = await env.DB.prepare("SELECT current_snapshot_id, synced_at FROM catalog_state WHERE id = 1")
      .first<{ current_snapshot_id: string | null; synced_at: string | null }>();
    return json({ ok: true, catalog_ready: Boolean(state?.current_snapshot_id), synced_at: state?.synced_at || null });
  }

  if (request.method === "GET" && (path === "/api/jobs" || path === "/api/jobs/search")) {
    try {
      const internship = parseBoolean(url.searchParams.get("internship"));
      const remote = parseBoolean(url.searchParams.get("remote"));
      const result = await searchJobs(env, {
        q: url.searchParams.get("q") || "",
        location: parseList(url.searchParams.get("location")),
        skills: parseList(url.searchParams.get("skills")),
        internship,
        remote,
        employment_type: url.searchParams.get("employment_type") || undefined,
        experience_level: url.searchParams.get("experience_level") || undefined,
        limit: Number(url.searchParams.get("limit") || 20),
        cursor: url.searchParams.get("cursor") || undefined,
      });
      return json(result);
    } catch (cause) {
      return error(cause instanceof Error ? cause.message : "Job search failed");
    }
  }

  const match = path.match(/^\/api\/jobs\/([a-f0-9]{24})$/i);
  if (request.method === "GET" && match) {
    const job = await getJob(env, match[1]);
    return job ? json({ job }) : error("Job not found", 404);
  }

  if (request.method === "GET" && path === "/api/filters") {
    return json(await listJobFilters(env));
  }

  if (request.method === "POST" && path === "/api/ingest/batch") {
    return ingestBatch(request, env);
  }

  if (request.method === "POST" && path === "/api/ingest/complete") {
    return completeIngest(request, env);
  }

  return error("Not found", 404);
}

export default {
  async fetch(request: Request, env: Env, ctx: ExecutionContext) {
    const path = new URL(request.url).pathname;
    if (path === "/mcp") {
      const handler = createMcpHandler(() => createMcpServer(env), { route: "/mcp" });
      return handler(request, env, ctx);
    }
    return handleRest(request, env);
  },
} satisfies ExportedHandler<Env>;
