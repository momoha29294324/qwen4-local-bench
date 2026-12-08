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
    const up = http.request({ hostname: UP.hostname, port: UP.port, path: req.url, method: req.method, headers }, (ur) => {
      let outBytes = 0;
      res.writeHead(ur.statusCode, ur.headers);
      ur.on('data', (c) => { outBytes += c.length; res.write(c); });
      ur.on('end', () => { res.end(); log({ ...entry, status: ur.statusCode, ms: Date.now() - t0, outBytes }); });
    });
    up.on('error', (e) => {
      log({ ...entry, status: 502, ms: Date.now() - t0, error: String(e) });
      if (!res.headersSent) res.writeHead(502, { 'content-type': 'application/json' });
      res.end(JSON.stringify({ error: { message: 'upstream unavailable: ' + e.message } }));
    });
    up.setTimeout(0);
    up.end(body);
  });
}).listen(PORT, '127.0.0.1', () => log({ start: new Date().toISOString(), port: PORT, upstream: UP.href, TEMP, EFFORT, MAXTOK }));
