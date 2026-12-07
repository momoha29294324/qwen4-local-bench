"""Vitesse de plusieurs cœurs Qwen4 sous Splash 1.7.7 + DFlash2, même protocole que bench-splash.py (2K ×2, 48K, 96K).
Usage : python3 bench-quants.py UD-IQ2_M UD-Q3_K_XL UD-IQ4_XS UD-Q4_K_XL
Chaque cœur prend la table PLE IQ4_NL déjà sur le Mac (partie 2 d'UD-IQ3_XXS) et le même brouillon DFlash2.
Résultats : state/bench-quants.jsonl ; journaux : state/serve-<cœur>.log. Le Mac doit être libre (Qwen arrêté, applis fermées)."""
import json, os, re, signal, subprocess, sys, time, urllib.request
from pathlib import Path
from uuid import uuid4

root = Path(__file__).resolve().parent
gguf = Path.home() / "llm-models/Qwen4-35B-A3B-GGUF"
ple = gguf / "UD-IQ3_XXS/Qwen4-35B-A3B-UD-IQ3_XXS-00002-of-00002.gguf"
mmproj = gguf / "mmproj-F16.gguf"
runtime = root / "runtime/splash-1.7.7-arm64-macos26"
state = root / "state"
corpus = Path.home() / "Documents/bench-harness/gpu/corpus"
PORT = 8012

def env():
    e = dict(os.environ)
    e.update(SPLASH_DATA_DIR=str(state / "splash"), HF_HOME=str(state / "hf"), HF_HUB_OFFLINE="1",
             TMPDIR=str(state / "tmp"), PYTHONPATH=str(runtime))
    return e

def model_dir(q):
    d = root / f"model-{q}"
    d.mkdir(exist_ok=True)
    core = gguf / q / f"Qwen4-35B-A3B-{q}-00001-of-00002.gguf"
    if not core.exists():
        raise SystemExit(f"cœur absent : {core}")
    for name, target in ((core.name, core), (f"Qwen4-35B-A3B-{q}-00002-of-00002.gguf", ple), ("mmproj-F16.gguf", mmproj)):
        link = d / name
        if link.is_symlink() or link.exists():
            link.unlink()
        link.symlink_to(target)
    return d

def post(path, body, timeout=1800):
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)

def ready():
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/v1/models", timeout=5) as r:
            return r.status == 200
    except Exception:
        return False

def swap():
    return subprocess.check_output(["sysctl", "-n", "vm.swapusage"], text=True).strip()

def run(q, retry=True):
    name = f"local/qwen4-splash-{q.lower()}"
    log = state / f"serve-{q}.log"
    args = [str(runtime / "python/bin/python3"), "-P", "-m", "install.launcher", "serve",
            "--host", "127.0.0.1", "--port", str(PORT), "--model", name, "--model-dir", str(model_dir(q)),
            "--draft-model", str(root / "draft"), "--mmproj", str(mmproj),
            "--max-context", "131072", "--max-cache-disk", "4G", "--default-reasoning-effort", "high",
            "--sampling-default", "temperature=0.6", "--sampling-default", "top_p=0.95", "--sampling-default", "top_k=20"]
    print(f"\n=== {q} : démarrage", flush=True)
    with log.open("w") as out:
        p = subprocess.Popen(args, env=env(), stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
    try:
        for _ in range(900):
            if ready():
                break
            if p.poll() is not None:
                # macOS ajoute com.apple.provenance aux métadonnées ~3 s après leur création : leur ctime change
                # et Splash croit le fichier modifié. Au 2e lancement, les métadonnées sont stables.
                if retry and "resolved model file changed" in log.read_text(errors="replace"):
                    print(f"{q} : métadonnées pas encore stables (macOS), nouvel essai dans 10 s", flush=True)
                    time.sleep(10); return run(q, retry=False)
                print(f"{q} : Splash s'est arrêté, voir {log}", flush=True); return
            time.sleep(1)
        else:
            print(f"{q} : pas prêt après 15 min, voir {log}", flush=True); return
        stream = re.search(r"Routed experts .*?\((\d+)%\)", log.read_text(errors="replace"))
        resident = stream.group(1) + " %" if stream else "tous"
        print(f"{q} : prêt, experts en RAM : {resident}", flush=True)
        text = "".join((corpus / n).read_text() for n in ("long_fr.txt", "long_code.txt", "fr_wiki.txt", "code_py.txt", "code_web.txt", "agent.txt"))
        tokens = post("/tokenize", {"content": text})["tokens"]
        for size, rep, offset in [(2048, 0, 0), (2048, 1, 2048 // 3 + 977), (49152, 0, 0), (98304, 0, 49152 // 3 + 977)]:
            if offset + size > len(tokens):
                offset = 0
            t0 = time.monotonic()
            d = post("/v1/completions", {"model": name, "prompt": tokens[offset:offset + size], "max_tokens": 256,
                                         "temperature": 0.6, "top_k": 20, "top_p": 0.95, "seed": rep, "cache_salt": str(uuid4())})
            t = d["timings"]
            r = {"quant": q, "ctx": size, "rep": rep, "seconds": round(time.monotonic() - t0, 2), "experts_ram": resident,
                 "prefill_tps": round(t["prompt_per_second"], 1), "decode_tps": round(t["predicted_per_second"], 1),
                 "timings": t, "swap": swap()}
            with (state / "bench-quants.jsonl").open("a") as f:
                print(json.dumps(r), file=f)
            print(f"{q} {size:>6} : lecture {r['prefill_tps']} tok/s, écriture {r['decode_tps']} tok/s ({r['seconds']} s)", flush=True)
    finally:
        try:
            os.killpg(p.pid, signal.SIGTERM)
        except ProcessLookupError:
            return
        try:
            p.wait(60)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
        time.sleep(5)

if __name__ == "__main__":
    for q in sys.argv[1:] or ["UD-IQ2_M"]:
        run(q)
