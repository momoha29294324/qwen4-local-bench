#!/usr/bin/env python3
"""Résumé d'un run du banc : serveur llama.cpp + proxy + méta. Usage : summarize.py DOSSIER_RUN"""
import json, os, re, sys
R = sys.argv[1]
TASK = re.compile(r"\| task (\d+) \|")
PROMPT = re.compile(r"prompt eval time =\s*([\d.]+) ms /\s*(\d+) tokens")
GEN = re.compile(r"\s eval time =\s*([\d.]+) ms /\s*(\d+) tokens")
REL = re.compile(r"stop processing: n_tokens = (\d+)")
tasks, order = {}, []
for line in open(os.path.join(R, "server.log"), errors="replace"):
    if "prompt processing, n_tokens" in line: continue
    m = TASK.search(line)
    if not m: continue
    t = tasks.setdefault(int(m.group(1)), {})
    if "launch_slot_" in line: order.append(int(m.group(1)))
    elif (p := PROMPT.search(line)): t["p_ms"], t["p_tok"] = float(p.group(1)), int(p.group(2))
    elif (g := GEN.search(line)): t["g_ms"], t["g_tok"] = float(g.group(1)), int(g.group(2))
    elif (r := REL.search(line)): t["n_ctx"] = int(r.group(1))
done = [tasks[i] for i in order if "g_tok" in tasks[i] or "p_tok" in tasks[i]]
meta = json.load(open(os.path.join(R, "meta.json")))
proxy = []
pp = os.path.join(R, "proxy.jsonl")
if os.path.exists(pp):
    for l in open(pp):
        try: proxy.append(json.loads(l))
        except Exception: pass
gens = [p for p in proxy if "nTools" in p]
first = gens[0] if gens else {}
g_tok = sum(t.get("g_tok", 0) for t in done); g_ms = sum(t.get("g_ms", 0) for t in done)
p_tok = sum(t.get("p_tok", 0) for t in done); p_ms = sum(t.get("p_ms", 0) for t in done)
def tps(tok, ms): return round(tok / (ms / 1000), 1) if ms else None
# Requête par requête (requests.csv) : taille du contexte, part du prompt relue depuis le cache, vitesses
with_ctx = [t for t in done if t.get("n_ctx")]
with open(os.path.join(R, "requests.csv"), "w") as f:
    f.write("n,context_end,prompt_size,prompt_processed,prefill_ms,prefill_tps,generated,gen_ms,gen_tps\n")
    for k, t in enumerate(done, 1):
        g, n = t.get("g_tok", 0), t.get("n_ctx", 0)
        f.write(f"{k},{n},{max(n - g, 0) if n else ''},{t.get('p_tok', 0)},{t.get('p_ms', 0):.0f},{tps(t.get('p_tok', 0), t.get('p_ms', 0)) or ''},{g},{t.get('g_ms', 0):.0f},{tps(g, t.get('g_ms', 0)) or ''}\n")
prompt_total = sum(t["n_ctx"] - t.get("g_tok", 0) for t in with_ctx)
p_tok_ctx = sum(t.get("p_tok", 0) for t in with_ctx)
# Vitesse selon la taille du contexte (génération : requêtes d'au moins 20 tokens ; lecture : au moins 512 tokens lus)
speed_by_ctx = {}
for name, lo, hi in (("0-16K", 0, 16384), ("16-48K", 16384, 49152), ("48-96K", 49152, 98304), ("96K+", 98304, 10**9)):
    sel = [t for t in with_ctx if lo <= t["n_ctx"] - t.get("g_tok", 0) < hi]
    gs = [t for t in sel if t.get("g_tok", 0) >= 20]; ps_ = [t for t in sel if t.get("p_tok", 0) >= 512]
    if sel: speed_by_ctx[name] = {"requests": len(sel),
        "gen_tps": tps(sum(t["g_tok"] for t in gs), sum(t["g_ms"] for t in gs)),
        "prefill_tps": tps(sum(t["p_tok"] for t in ps_), sum(t["p_ms"] for t in ps_))}
# Mémoire et thermique (mem.csv, relevé toutes les 15 s par memlog.sh)
mem = {}
mp = os.path.join(R, "mem.csv")
if os.path.exists(mp):
    import csv
    rows = list(csv.DictReader(open(mp)))
    def col(k):
        v = []
        for r in rows:
            try: v.append(float(r[k]))
            except (TypeError, ValueError, KeyError): pass
        return v
    if rows:
        mem = {"mem_samples": len(rows), "mem_min_free_pct": min(col("free_pct"), default=None),
               "mem_max_swap_mb": max(col("swap_mb"), default=None), "mem_max_compressed_mb": max(col("compressed_mb"), default=None),
               "mem_max_wired_mb": max(col("wired_mb"), default=None), "mem_max_server_mb": max(col("server_mb"), default=None),
               "mem_max_harness_mb": max(col("harness_mb"), default=None),
               "thermal_events": sum(1 for r in rows if (r.get("thermal") or "").strip())}
files = []
W = os.path.join(R, "work")
for root, _, fs in os.walk(W):
    if "/images" in root or "/." in root: continue
    for f in fs:
        if f.endswith((".html", ".css", ".js", ".md")):
            p = os.path.join(root, f); files.append((os.path.relpath(p, W), os.path.getsize(p)))
out = {
  "id": meta["id"], "harness": meta["harness"], "task": meta["task"], "temp": meta["temp"], "effort": meta["effort"],
  "minutes": round(meta["seconds"] / 60, 1), "exit": meta["exit"], "timeout": meta["timeout"],
  "requests": len(done), "generated_tokens": g_tok, "gen_tps": round(g_tok / (g_ms / 1000), 1) if g_ms else None,
  "prompt_tokens_processed": p_tok, "prefill_minutes": round(p_ms / 60000, 1), "prefill_tps": tps(p_tok, p_ms),
  "gen_minutes": round(g_ms / 60000, 1),
  "outside_model_minutes": round(max(meta["seconds"] / 60 - p_ms / 60000 - g_ms / 60000, 0), 1),
  "max_prefill_seconds": round(max((t.get("p_ms", 0) for t in done), default=0) / 1000, 1),
  "prompt_tokens_total": prompt_total,
  "cache_reuse_pct": round(100 * (1 - p_tok_ctx / prompt_total), 1) if prompt_total else None,
  "speed_by_context": speed_by_ctx,
  "first_prompt_tokens": max((t.get("p_tok", 0) for t in done[:3]), default=None),
  "max_context": max((t.get("n_ctx", 0) for t in done), default=0),
  "harness_tools": first.get("nTools"), "harness_tool_names": first.get("toolNames"),
  "harness_system_chars": first.get("systemChars"), "harness_tools_chars": first.get("toolsChars"),
  "client_params_first": first.get("client"), "proxy_requests": len([p for p in proxy if "path" in p]),
  "proxy_errors": len([p for p in proxy if p.get("status", 200) >= 400]),
  **mem,
  "files": files,
  "agenda_score": (open(os.path.join(R, "grade.txt")).readline().strip() if os.path.exists(os.path.join(R, "grade.txt")) else None),
}
json.dump(out, open(os.path.join(R, "summary.json"), "w"), ensure_ascii=False, indent=1)
for k, v in out.items():
    if k not in ("harness_tool_names", "files"): print(f"{k:24} {v}")
print("files", files)
