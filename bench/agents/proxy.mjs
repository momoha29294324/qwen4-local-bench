// Proxy de banc : impose les mêmes réglages d'échantillonnage à tous les harness
// et note ce que chaque harness envoie (taille du prompt système, outils, paramètres).
import http from 'node:http';
import fs from 'node:fs';

const PORT = +(process.env.PROXY_PORT || 8003);
const UP = new URL(process.env.UPSTREAM || 'http://127.0.0.1:8002');
const TEMP = parseFloat(process.env.BENCH_TEMP || '0.6');
const EFFORT = process.env.BENCH_EFFORT || 'high';
// Splash : l'effort « off » s'écrit « none » (2026-12-07)
const SEFFORT = EFFORT === 'off' ? 'none' : EFFORT;
const MAXTOK = parseInt(process.env.BENCH_MAX_TOKENS || '65536', 10);
const LOG = process.env.PROXY_LOG || '/dev/stdout';
let seq = 0;

const log = (o) => fs.appendFileSync(LOG, JSON.stringify(o) + '\n');
const len = (x) => (x == null ? 0 : typeof x === 'string' ? x.length : JSON.stringify(x).length);
const GEN = /^\/(v1\/)?(chat\/completions|messages|responses)$/;

// Horloge Mac simulée (2026-12-08) : pour les runs sur GPU, compte le temps que chaque requête aurait pris
// sur le Mac (relecture du prompt neuf + écriture, réflexion plus lente que code/outils) + le vrai temps
// entre deux requêtes (outils, tests). Écrit le total en secondes dans MAC_CLOCK_FILE. Inactif sans cette variable.
const CLOCK_FILE = process.env.MAC_CLOCK_FILE || '';
const R_PREFILL = parseFloat(process.env.MAC_PREFILL_TPS || '1100');
const R_REASON = parseFloat(process.env.MAC_REASON_TPS || '68');
const R_OTHER = parseFloat(process.env.MAC_OTHER_TPS || '105');
const clock = { base: 0, lastEnd: Date.now() };
let lastWrite = 0;
function writeClock(v, force) {
  if (!CLOCK_FILE) return;
  const now = Date.now();
  if (!force && now - lastWrite < 2000) return;
  lastWrite = now;
  fs.writeFileSync(CLOCK_FILE + '.tmp', String(Math.round(v)));
  fs.renameSync(CLOCK_FILE + '.tmp', CLOCK_FILE);
}
if (CLOCK_FILE) writeClock(0, true);

function inspect(path, b) {
  const info = { model: b.model, stream: b.stream,
    client: { temperature: b.temperature, top_p: b.top_p, top_k: b.top_k, max_tokens: b.max_tokens,
      max_completion_tokens: b.max_completion_tokens, max_output_tokens: b.max_output_tokens,
      reasoning_effort: b.reasoning_effort, reasoning: b.reasoning, thinking: b.thinking,
      output_config: b.output_config, chat_template_kwargs: b.chat_template_kwargs } };
  info.nTools = Array.isArray(b.tools) ? b.tools.length : 0;
  info.toolNames = Array.isArray(b.tools) ? b.tools.map((t) => t.name || t.function?.name || t.type).slice(0, 80) : [];
  info.toolsChars = len(b.tools);
  if (path.includes('messages')) {
    info.systemChars = len(b.system);
    info.nMsgs = (b.messages || []).length;
    info.msgsChars = len(b.messages);
  } else if (path.includes('responses')) {
    info.systemChars = len(b.instructions);
    info.nMsgs = Array.isArray(b.input) ? b.input.length : 1;
    info.msgsChars = len(b.input);
  } else {
    const msgs = b.messages || [];
    info.systemChars = msgs.filter((m) => m.role === 'system' || m.role === 'developer').reduce((a, m) => a + len(m.content), 0);
    info.nMsgs = msgs.length;
    info.msgsChars = len(msgs);
  }
  return info;
}

function rewrite(path, b) {
  b.model = 'qwen4';
  b.temperature = TEMP; b.top_p = 0.95; b.top_k = 20; b.min_p = 0;
  if (EFFORT === 'off') { b.top_p = 0.8; b.presence_penalty = 1.5; }  // réglages Qwen recommandés sans réflexion
  b.chat_template_kwargs = { ...(b.chat_template_kwargs || {}), reasoning_effort: SEFFORT };
  if (path.includes('responses')) {
    b.max_output_tokens = MAXTOK;
    b.reasoning = { ...(b.reasoning || {}), effort: SEFFORT };
  } else if (path.includes('messages')) {
    b.max_tokens = MAXTOK;
    // Splash (2026-12-07) : sans champ « thinking », le dialecte Anthropic coupe la réflexion (reasoning_effort "none").
    // On impose donc une réflexion adaptative à l'effort du banc, comme pour les autres harness.
    if (EFFORT === 'off') { b.thinking = { type: 'disabled' }; if (b.output_config) delete b.output_config.effort; }
    else { b.thinking = { type: 'adaptive' }; b.output_config = { ...(b.output_config || {}), effort: EFFORT }; }
  } else {
    b.max_tokens = MAXTOK;
    delete b.max_completion_tokens;
    b.reasoning_effort = SEFFORT;
    if (CLOCK_FILE && b.stream) b.stream_options = { ...(b.stream_options || {}), include_usage: true };
  }
}

http.createServer((req, res) => {
  const id = ++seq; const t0 = Date.now();
  const chunks = [];
  req.on('data', (c) => chunks.push(c));
  req.on('end', () => {
    let body = Buffer.concat(chunks);
    const path = req.url.split('?')[0];
    const entry = { id, t: new Date(t0).toISOString(), method: req.method, path, inBytes: body.length };
    if (body.length && (req.headers['content-type'] || '').includes('json')) {
      try {
        const b = JSON.parse(body.toString('utf8'));
        if (GEN.test(path)) { Object.assign(entry, inspect(path, b)); rewrite(path, b); }
        else if (b.model) b.model = 'qwen4';
        body = Buffer.from(JSON.stringify(b));
      } catch (e) { entry.parseError = String(e); }
    }
    const headers = { ...req.headers, host: UP.host, 'content-length': String(body.length) };
    delete headers['accept-encoding'];
    const timed = CLOCK_FILE && GEN.test(path);
    if (timed) clock.base += Math.max(0, t0 - clock.lastEnd) / 1000;   // temps réel hors modèle (outils, tests)
    const sse = { buf: '', rC: 0, oC: 0, usage: null, timings: null, raw: [] };
    const scan = (line) => {
      if (!line.startsWith('data:')) return;
      const s = line.slice(5).trim();
      if (!s || s === '[DONE]') return;
      try {
        const j = JSON.parse(s);
        const d = j.choices && j.choices[0] && j.choices[0].delta;
        if (d) { if (d.reasoning_content || d.reasoning) sse.rC++; else if (d.content || d.tool_calls) sse.oC++; }
        if (j.usage) sse.usage = j.usage;
        if (j.timings) sse.timings = j.timings;
      } catch {}
    };
    const up = http.request({ hostname: UP.hostname, port: UP.port, path: req.url, method: req.method, headers }, (ur) => {
      let outBytes = 0;
      res.writeHead(ur.statusCode, ur.headers);
      ur.on('data', (c) => {
        outBytes += c.length; res.write(c);
        if (!timed) return;
        sse.buf += c.toString('utf8');
        const lines = sse.buf.split('\n'); sse.buf = lines.pop();
        lines.forEach(scan);
        if (sse.rC + sse.oC === 0 && !sse.buf.startsWith('data:')) sse.raw.push(c);
        writeClock(clock.base + sse.rC / R_REASON + sse.oC / R_OTHER);
      });
      ur.on('end', () => {
        res.end();
        const out = { ...entry, status: ur.statusCode, ms: Date.now() - t0, outBytes };
        if (timed) {
          scan(sse.buf);
          if (!sse.usage && sse.raw.length) { try { const j = JSON.parse(Buffer.concat(sse.raw).toString('utf8')); sse.usage = j.usage; sse.timings = j.timings; } catch {} }
          const u = sse.usage || {}, t = sse.timings || {};
          const promptNew = t.prompt_n ?? Math.max(0, (u.prompt_tokens || 0) - ((u.prompt_tokens_details && u.prompt_tokens_details.cached_tokens) || 0));
          const comp = u.completion_tokens ?? t.predicted_n ?? (sse.rC + sse.oC);
          const share = sse.rC + sse.oC > 0 ? sse.rC / (sse.rC + sse.oC) : 0;
          const sec = promptNew / R_PREFILL + (comp * share) / R_REASON + (comp * (1 - share)) / R_OTHER;
          clock.base += sec; clock.lastEnd = Date.now(); writeClock(clock.base, true);
          out.mac = { sec: Math.round(sec * 10) / 10, promptNew, comp, reasonShare: Math.round(share * 100) / 100, clock: Math.round(clock.base) };
        }
        log(out);
      });
    });
    up.on('error', (e) => {
      log({ ...entry, status: 502, ms: Date.now() - t0, error: String(e) });
      if (!res.headersSent) res.writeHead(502, { 'content-type': 'application/json' });
      res.end(JSON.stringify({ error: { message: 'upstream unavailable: ' + e.message } }));
    });
    up.setTimeout(0);
    up.end(body);
  });
}).listen(PORT, process.env.PROXY_HOST || '127.0.0.1', () => log({ start: new Date().toISOString(), port: PORT, upstream: UP.href, TEMP, EFFORT, MAXTOK }));
