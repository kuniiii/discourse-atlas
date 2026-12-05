/**
 * canon-jev: the live half of the Jev compass (AI Discourse Atlas, 4 Dec 2026).
 *
 * The page answers most queries from compass.json (precomputed). This Worker answers only what the precompute cannot:
 * a free sentence. It holds the Jev key as a secret and asks Jev FIXED questions, so a page cannot use the key for
 * anything else:
 *   POST /read {q}                 how to read a query: intent, time, region, "broad?", one yes/no per kind of source
 *   POST /rank {q, candidates[]}   a 3-level score (unrelated / neighbouring / same topic) per candidate phrase;
 *                                  candidates must be phrases of the atlas's vocabulary, at most 250
 *   GET  /status                   today's spend against the cap
 * Guards: CORS and an Origin check (ALLOWED_ORIGIN and 127.0.0.1), a per-visitor rate limit (an IPv6 visitor is its
 * /64), a ceiling on live calls per minute for everyone together (so one burst cannot spend the day's cap), a daily
 * spend cap counted from Jev's own usage numbers, and a cache by normalised query. All state is in one SQLite Durable
 * Object. The Origin check only keeps other pages from using the endpoint in a browser; the spend is protected by the
 * rate limits and the caps.
 */
import { DurableObject } from "cloudflare:workers";
import fixed from "./fixed.json";

// URL, model and price copy scripts/corpus/jev.py, the source of truth: change them there first.
const JEV_URL = "https://api.typesafe.ai/v1/systemone";
const MODEL = "jev-1.14.0";
const PRICE = 0.042e-6; // USD per input token (jev.PRICE_PER_TOKEN)
const TOKENS_PER_BYTE = 0.3; // measured 0.275 on the precompute's 3,475 calls; rounded up for the estimate
const MAX_Q = 200;
const MAX_CAND = 250;
const MAX_CAND_LEN = 60;
const PER_MINUTE = 20; // live (uncached) calls per visitor per minute
const PER_DAY = 300; // live calls per visitor per day
const ALL_PER_MINUTE = 60; // live calls per minute, all visitors together
const CACHE_DAYS = 30;

const VOCAB = new Set<string>(fixed.vocab);
const REGIONS: Record<string, string> = fixed.regions;

const INTENT: Record<string, string> = {
  find: "Find one specific work, product, company, talk or paper the person already has in mind",
  explore: "Browse a topic and what is around it, for inspiration",
  compare: "Compare two things, or two sides such as research and industry",
  new: "What is new, recent or rising",
  who: "Who builds it: companies, startups, products",
  research: "What research papers say about it",
  gap: "What is missing or understudied: a research or product gap",
};
const SOURCE_Q: Record<string, string> = {
  research: "Does `query` ask for research papers or what researchers say (CHI, UIST, CSCW, IUI, DIS, arXiv, HCI research)?",
  talks: "Does `query` ask for conference talks (AI Engineer, Figma Config, Hatch)?",
  news: "Does `query` ask for Hacker News stories or discussion?",
  yc: "Does `query` ask for startups, companies or products?",
  podcasts: "Does `query` ask for podcast episodes?",
};
const TIME: Record<string, string> = {
  none: "No time is mentioned",
  "2025": "Asks about 2025",
  "2026": "Asks about 2026",
  both: "Compares 2025 with 2026, or asks how it changed",
  recent: "Asks for what is new or recent, without naming a year",
};
const TERM_LEVELS = [
  "Unrelated to the query, or only shares a word with it",
  "A neighbouring topic: not what the query asks for, but useful to someone exploring it",
  "The same topic as the query, or a part of it",
];

type Json = Record<string, unknown>;
type JevAnswer = { probabilities?: Record<string, number>; noul?: number; score?: number };
type JevResponse = { answers?: Record<string, JevAnswer>; usage?: { input_tokens?: number; output_tokens?: number }; model?: string };

// ---------------------------------------------------------------- origin and responses
function allowedOrigin(origin: string | null, env: Env): boolean {
  if (!origin) return false;
  if (origin === env.ALLOWED_ORIGIN) return true;
  return /^http:\/\/127\.0\.0\.1(:\d{1,5})?$/.test(origin);
}

function cors(origin: string | null, env: Env): Record<string, string> {
  return allowedOrigin(origin, env)
    ? {
        "Access-Control-Allow-Origin": origin as string,
        "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type",
        "Access-Control-Max-Age": "86400",
        Vary: "Origin",
      }
    : { Vary: "Origin" };
}

function json(body: unknown, status: number, headers: Record<string, string> = {}): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", ...headers },
  });
}

function norm(q: string): string {
  return q.normalize("NFKC").toLowerCase().replace(/[‘’]/g, "'").replace(/\s+/g, " ").trim().replace(/^[\s"'.,;:!?]+|[\s"'.,;:!?]+$/g, "");
}

async function sha(s: string): Promise<string> {
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

/** The address a rate limit counts: an IPv4 address as it is, an IPv6 address by its /64 (one household or host). */
function rateAddress(ip: string): string {
  if (!ip.includes(":")) return ip;
  const [head, tail = ""] = ip.toLowerCase().split("::");
  const h = head ? head.split(":") : [];
  const t = tail ? tail.split(":") : [];
  const full = ip.includes("::") ? [...h, ...Array(Math.max(0, 8 - h.length - t.length)).fill("0"), ...t] : h;
  return full.slice(0, 4).map((x) => x.replace(/^0+(?=.)/, "")).join(":") + "::/64";
}

/** A keyed daily hash of the address (HMAC-SHA256 with the VISITOR_SALT secret): it cannot be reversed by hashing
 * every address, and it changes every day. Rows are deleted after two days. */
async function visitorId(day: string, addr: string, salt: string): Promise<string> {
  const k = await crypto.subtle.importKey("raw", new TextEncoder().encode(salt), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = await crypto.subtle.sign("HMAC", k, new TextEncoder().encode(`${day}|${addr}`));
  return [...new Uint8Array(sig)].slice(0, 8).map((b) => b.toString(16).padStart(2, "0")).join("");
}

function utcDay(): string {
  return new Date().toISOString().slice(0, 10);
}

function secondsToMidnightUTC(): number {
  const now = new Date();
  const next = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + 1);
  return Math.ceil((next - now.getTime()) / 1000);
}

function top(a: JevAnswer | undefined, n: number): [string, number][] | null {
  if (!a?.probabilities) return null;
  return Object.entries(a.probabilities)
    .sort((x, y) => y[1] - x[1])
    .slice(0, n)
    .map(([k, p]) => [k, Math.round(p * 1000) / 1000]);
}

// ---------------------------------------------------------------- the fixed question sets
function readQuestions(): Json {
  const qs: Json = {
    intent: { type: "choice", instructions: "What does the person who typed `query` into the search box of a map of AI research, talks, startups and news want?", criteria: INTENT },
    time: { type: "choice", instructions: "What time does `query` ask about?", criteria: TIME },
    region: { type: "choice", instructions: "Which region of the map is `query` about?", criteria: REGIONS },
    broad: { type: "noul", instructions: "Is `query` so broad or ambiguous that it could mean several unrelated topics?" },
  };
  for (const [k, txt] of Object.entries(SOURCE_Q)) qs[`src_${k}`] = { type: "noul", instructions: txt };
  return qs;
}

function rankQuestions(cands: string[]): Json {
  const qs: Json = {};
  cands.forEach((t, i) => {
    qs[`t${i}`] = { type: "score", instructions: `How does the term "${t}" relate to what \`query\` is looking for?`, criteria: TERM_LEVELS };
  });
  return qs;
}

function shapeRead(a: Record<string, JevAnswer>): Json {
  const sources: Record<string, number> = {};
  for (const k of Object.keys(SOURCE_Q)) if (a[`src_${k}`]?.noul !== undefined) sources[k] = Math.round((a[`src_${k}`].noul as number) * 1000) / 1000;
  return {
    intent: top(a.intent, 3),
    time: top(a.time, 3),
    region: top(a.region, 3),
    broad: a.broad?.noul !== undefined ? Math.round(a.broad.noul * 1000) / 1000 : null,
    sources,
  };
}

function shapeRank(a: Record<string, JevAnswer>, cands: string[]): Json {
  // per candidate, in the order sent: [unrelated, neighbouring, same] x 1000, or null when Jev gave no answer
  return {
    levels: ["unrelated", "neighbouring", "same"],
    scores: cands.map((_, i) => {
      const p = a[`t${i}`]?.probabilities;
      return p ? [0, 1, 2].map((L) => Math.round((p[String(L)] ?? 0) * 1000)) : null;
    }),
  };
}

// ---------------------------------------------------------------- the handler
export default {
  async fetch(request: Request, env: Env, ctx: ExecutionContext): Promise<Response> {
    const url = new URL(request.url);
    const origin = request.headers.get("Origin");
    const ch = cors(origin, env);

    if (request.method === "OPTIONS") {
      return allowedOrigin(origin, env) ? new Response(null, { status: 204, headers: ch }) : json({ error: "origin_not_allowed" }, 403, ch);
    }
    const ledger = env.LEDGER.get(env.LEDGER.idFromName("ledger"));

    if (request.method === "GET" && url.pathname === "/status") {
      return json({ ...(await ledger.status()), cap_usd: Number(env.DAILY_CAP_USD), model: MODEL }, 200, ch);
    }
    if (request.method !== "POST" || (url.pathname !== "/read" && url.pathname !== "/rank")) {
      return json({ error: "not_found", routes: ["POST /read {q}", "POST /rank {q, candidates[]}", "GET /status"] }, 404, ch);
    }
    if (!allowedOrigin(origin, env)) {
      return json({ error: "origin_not_allowed", reason: "This endpoint answers the AI Discourse Atlas pages only." }, 403, ch);
    }

    let body: { q?: unknown; candidates?: unknown };
    try {
      if (Number(request.headers.get("Content-Length") || 0) > 32768) return json({ error: "too_large" }, 413, ch);
      body = await request.json();
    } catch {
      return json({ error: "bad_json" }, 400, ch);
    }
    if (typeof body.q !== "string" || !norm(body.q)) return json({ error: "bad_query", reason: "q must be a non-empty string" }, 400, ch);
    if (body.q.length > MAX_Q) return json({ error: "bad_query", reason: `q is longer than ${MAX_Q} characters` }, 400, ch);
    const q = norm(body.q);
    const kind = url.pathname.slice(1) as "read" | "rank";

    let questions: Json;
    let cands: string[] = [];
    if (kind === "read") {
      questions = readQuestions();
    } else {
      if (!Array.isArray(body.candidates) || body.candidates.length === 0) return json({ error: "bad_candidates", reason: "candidates must be a non-empty array" }, 400, ch);
      if (body.candidates.length > MAX_CAND) return json({ error: "bad_candidates", reason: `at most ${MAX_CAND} candidates` }, 400, ch);
      const seen = new Set<string>();
      for (const c of body.candidates) {
        if (typeof c !== "string" || c.length > MAX_CAND_LEN || !VOCAB.has(c)) {
          return json({ error: "bad_candidates", reason: "every candidate must be a phrase of the atlas's vocabulary", bad: typeof c === "string" ? c.slice(0, 60) : null }, 400, ch);
        }
        if (!seen.has(c)) {
          seen.add(c);
          cands.push(c);
        }
      }
      questions = rankQuestions(cands);
    }

    const key = await sha(`${kind}|${MODEL}|${q}|${cands.join("\u0001")}`);
    const hit = await ledger.cached(key);
    if (hit) return json({ ...JSON.parse(hit), cached: true }, 200, ch);

    const payload = JSON.stringify({ model: MODEL, state: { query: q }, questions });
    const est = payload.length * TOKENS_PER_BYTE * PRICE;
    if (!env.VISITOR_SALT) {
      console.log(JSON.stringify({ msg: "VISITOR_SALT is not set: live calls are off" }));
      return json({ error: "not_configured", reason: "Live answers are off; the precomputed answers still work." }, 503, ch);
    }
    const ip = request.headers.get("CF-Connecting-IP") || "unknown";
    const day = utcDay();
    const visitor = await visitorId(day, rateAddress(ip), env.VISITOR_SALT); // keyed daily hash, never the address itself
    const gate = await ledger.reserve(day, visitor, est, Number(env.DAILY_CAP_USD), PER_MINUTE, PER_DAY, ALL_PER_MINUTE);
    if (!gate.ok) {
      const retry = gate.error === "daily_cap" ? secondsToMidnightUTC() : 60;
      return json({ ...gate, retry_after_s: retry }, 429, { ...ch, "Retry-After": String(retry) });
    }

    let res: JevResponse;
    const t0 = Date.now();
    try {
      const r = await fetch(JEV_URL, {
        method: "POST",
        headers: { Authorization: `Bearer ${env.JEV_API_KEY}`, "Content-Type": "application/json" },
        body: payload,
        signal: AbortSignal.timeout(20000),
      });
      if (!r.ok) {
        const detail = (await r.text()).slice(0, 200);
        await ledger.settle(day, est, 0, false);
        console.log(JSON.stringify({ msg: "jev error", status: r.status, detail }));
        return json({ error: "upstream", status: r.status }, 502, ch);
      }
      res = await r.json();
    } catch (e) {
      await ledger.settle(day, est, 0, false);
      console.log(JSON.stringify({ msg: "jev failed", error: String(e).slice(0, 200) }));
      return json({ error: "upstream_failed" }, 502, ch);
    }
    const tok = res.usage?.input_tokens ?? Math.round(payload.length * TOKENS_PER_BYTE);
    const cost = tok * PRICE;
    const answers = res.answers ?? {};
    const out = {
      kind,
      q,
      model: res.model ?? MODEL,
      ...(kind === "read" ? shapeRead(answers) : { candidates: cands, ...shapeRank(answers, cands) }),
      usage: { input_tokens: tok, output_tokens: res.usage?.output_tokens ?? null, usd: Math.round(cost * 1e7) / 1e7 },
      ms: Date.now() - t0,
    };
    await ledger.settle(day, est, cost, true, key, JSON.stringify(out));
    console.log(JSON.stringify({ msg: "jev call", kind, tokens: tok, usd: cost, ms: out.ms }));
    return json({ ...out, cached: false }, 200, ch);
  },
} satisfies ExportedHandler<Env>;

// ---------------------------------------------------------------- the ledger: spend, rate limits, cache
export class Ledger extends DurableObject<Env> {
  sql: SqlStorage;

  constructor(ctx: DurableObjectState, env: Env) {
    super(ctx, env);
    this.sql = ctx.storage.sql;
    this.sql.exec(`CREATE TABLE IF NOT EXISTS spend (day TEXT PRIMARY KEY, usd REAL NOT NULL, calls INTEGER NOT NULL, reserved REAL NOT NULL DEFAULT 0)`);
    this.sql.exec(`CREATE TABLE IF NOT EXISTS hits (visitor TEXT, slot TEXT, n INTEGER NOT NULL, PRIMARY KEY (visitor, slot))`);
    this.sql.exec(`CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, body TEXT NOT NULL, made INTEGER NOT NULL)`);
  }

  status(): { day: string; spent_usd: number; calls: number; cached_answers: number } {
    const day = utcDay();
    const r = this.sql.exec<{ usd: number; calls: number }>(`SELECT usd, calls FROM spend WHERE day = ?`, day).toArray()[0];
    const c = this.sql.exec<{ n: number }>(`SELECT COUNT(*) AS n FROM cache`).one().n;
    return { day, spent_usd: Math.round((r?.usd ?? 0) * 1e6) / 1e6, calls: r?.calls ?? 0, cached_answers: c };
  }

  cached(key: string): string | null {
    const r = this.sql.exec<{ body: string; made: number }>(`SELECT body, made FROM cache WHERE key = ?`, key).toArray()[0];
    if (!r || Date.now() - r.made > CACHE_DAYS * 86400e3) return null;
    return r.body;
  }

  /** Checks the visitor's rate and the day's cap, and books the estimated cost before the call is made. */
  reserve(day: string, visitor: string, est: number, cap: number, perMinute: number, perDay: number, allPerMinute: number): { ok: true } | { ok: false; error: string; reason: string; spent_usd?: number; cap_usd?: number } {
    const minute = new Date().toISOString().slice(0, 16);
    const s = this.sql.exec<{ usd: number; reserved: number }>(`SELECT usd, reserved FROM spend WHERE day = ?`, day).toArray()[0] ?? { usd: 0, reserved: 0 };
    if (s.usd + s.reserved + est > cap) {
      return {
        ok: false, error: "daily_cap", spent_usd: Math.round(s.usd * 1e6) / 1e6, cap_usd: cap,
        reason: `Today's budget for live model calls ($${cap.toFixed(2)}) is spent. Answers from the precompute still work; live answers return at 00:00 UTC.`,
      };
    }
    const nMin = this.sql.exec<{ n: number }>(`SELECT n FROM hits WHERE visitor = ? AND slot = ?`, visitor, minute).toArray()[0]?.n ?? 0;
    const nDay = this.sql.exec<{ n: number }>(`SELECT n FROM hits WHERE visitor = ? AND slot = ?`, visitor, day).toArray()[0]?.n ?? 0;
    const nAll = this.sql.exec<{ n: number }>(`SELECT n FROM hits WHERE visitor = '*' AND slot = ?`, minute).toArray()[0]?.n ?? 0;
    if (nAll >= allPerMinute) return { ok: false, error: "busy", reason: "Many people are asking right now. Try again in a minute; the precomputed answers still work." };
    if (nMin >= perMinute) return { ok: false, error: "rate_limit", reason: `At most ${perMinute} live questions a minute per visitor. Try again in a minute.` };
    if (nDay >= perDay) return { ok: false, error: "rate_limit", reason: `At most ${perDay} live questions a day per visitor.` };
    this.sql.exec(`INSERT INTO hits (visitor, slot, n) VALUES (?, ?, 1) ON CONFLICT (visitor, slot) DO UPDATE SET n = n + 1`, visitor, minute);
    this.sql.exec(`INSERT INTO hits (visitor, slot, n) VALUES (?, ?, 1) ON CONFLICT (visitor, slot) DO UPDATE SET n = n + 1`, visitor, day);
    this.sql.exec(`INSERT INTO hits (visitor, slot, n) VALUES ('*', ?, 1) ON CONFLICT (visitor, slot) DO UPDATE SET n = n + 1`, minute);
    this.sql.exec(`INSERT INTO spend (day, usd, calls, reserved) VALUES (?, 0, 0, ?) ON CONFLICT (day) DO UPDATE SET reserved = reserved + excluded.reserved`, day, est);
    // tidy: minute slots older than an hour, day slots older than two days (both are short ISO strings, so text order works)
    const hourAgo = new Date(Date.now() - 3600e3).toISOString().slice(0, 16);
    const twoDaysAgo = new Date(Date.now() - 2 * 86400e3).toISOString().slice(0, 10);
    this.sql.exec(`DELETE FROM hits WHERE (length(slot) = 16 AND slot < ?) OR (length(slot) = 10 AND slot < ?)`, hourAgo, twoDaysAgo);
    return { ok: true };
  }

  /** Replaces the reservation with what Jev's usage says it cost, and keeps the answer. */
  settle(day: string, est: number, cost: number, called: boolean, key?: string, body?: string): void {
    this.sql.exec(`UPDATE spend SET reserved = MAX(0, reserved - ?), usd = usd + ?, calls = calls + ? WHERE day = ?`, est, cost, called ? 1 : 0, day);
    if (key && body) {
      this.sql.exec(`INSERT OR REPLACE INTO cache (key, body, made) VALUES (?, ?, ?)`, key, body, Date.now());
      this.sql.exec(`DELETE FROM cache WHERE made < ?`, Date.now() - CACHE_DAYS * 86400e3);
    }
  }
}
