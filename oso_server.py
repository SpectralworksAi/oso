#!/usr/bin/env python3
"""ÖSO Public v1.9.1 local server. Your data stays on your PC.
Binds 127.0.0.1 only. No accounts, no keys, nothing sent anywhere
except downloads you approve: base model and training tools."""
import json, os, re, shutil, subprocess, sys, threading, time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "oso-data"
DATA.mkdir(exist_ok=True)
PORT = 8795
VERSION = "ÖSO Public v1.9.1"
BASES = [
    {"id": "qwen25-15b", "name": "Qwen2.5 1.5B Instruct - small, fast, good first try",
     "repo": "Qwen/Qwen2.5-1.5B-Instruct", "size_gb": 3.1},
    {"id": "qwen25-7b", "name": "Qwen2.5 7B Instruct - big, needs 8 GB video card or more",
     "repo": "Qwen/Qwen2.5-7B-Instruct", "size_gb": 15.2},
    {"id": "llama32-3b", "name": "Llama 3.2 3B Instruct - medium",
     "repo": "meta-llama/Llama-3.2-3B-Instruct", "size_gb": 6.4},
]
state = {"pairs_file": "", "pairs_raw": 0, "pairs_clean": 0, "cleaned_file": "",
         "base_id": "", "base_path": "", "model_name": "MyModel"}
jobs = {}  # key -> {proc, log, done, ok, msg}
lock = threading.Lock()


def log_path(key):
    return DATA / (key + ".log")


def start_job(key, cmd, cwd=None):
    lf = open(log_path(key), "ab", buffering=0)
    kw = {}
    if os.name == "nt":
        kw["creationflags"] = subprocess.CREATE_NO_WINDOW
    p = subprocess.Popen(cmd, cwd=cwd or ROOT, stdout=lf, stderr=subprocess.STDOUT, **kw)
    with lock:
        jobs[key] = {"proc": p, "done": False, "ok": None}
    def watch():
        rc = p.wait()
        with lock:
            jobs[key]["done"] = True
            jobs[key]["ok"] = (rc == 0)
    threading.Thread(target=watch, daemon=True).start()
    return p


def job_status(key):
    with lock:
        j = jobs.get(key)
    tail = ""
    lp = log_path(key)
    if lp.exists():
        tail = lp.read_bytes()[-6000:].decode("utf-8", "replace")
    if not j:
        return {"running": False, "done": False, "ok": None, "log": tail}
    return {"running": not j["done"], "done": j["done"], "ok": j["ok"], "log": tail}


def parse_pairs(text):
    pairs, bad = [], 0
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            o = json.loads(line)
        except Exception:
            bad += 1
            continue
        ins = o.get("instruction") or o.get("prompt") or o.get("question") or ""
        out = o.get("output") or o.get("response") or o.get("answer") or ""
        if not ins and isinstance(o.get("messages"), list):
            for m in o["messages"]:
                if m.get("role") == "user":
                    ins = m.get("content", "")
                if m.get("role") == "assistant":
                    out = m.get("content", "")
        if ins and out:
            pairs.append({"instruction": str(ins).strip(), "output": str(out).strip()})
        else:
            bad += 1
    return pairs, bad


def clean_pairs(pairs):
    seen, kept, dup, short = set(), [], 0, 0
    for p in pairs:
        if len(p["instruction"]) < 3 or len(p["output"]) < 3:
            short += 1
            continue
        k = re.sub(r"\s+", " ", (p["instruction"] + "||" + p["output"]).lower())
        if k in seen:
            dup += 1
            continue
        seen.add(k)
        kept.append(p)
    return kept, dup, short


def tools_check():
    mods = {}
    for m in ["torch", "transformers", "peft", "bitsandbytes", "datasets", "huggingface_hub"]:
        try:
            __import__(m)
            mods[m] = True
        except Exception:
            mods[m] = False
    gpu = ""
    if mods.get("torch"):
        try:
            import torch
            gpu = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "NO GPU SEEN BY PYTORCH"
        except Exception as e:
            gpu = "GPU check failed: " + str(e)
    return {"modules": mods, "gpu": gpu, "all_ok": all(mods.values())}



def other_trainer_active():
    import urllib.request
    for port in (8791,8792):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status",timeout=2) as r:
                d=json.loads(r.read().decode("utf-8","ignore"))
            if d.get("training") or d.get("running"):
                return True
        except Exception:
            pass
    return False

def disk_free_gb():
    return round(shutil.disk_usage(ROOT).free / 1e9, 1)


def train_progress():
    st = job_status("train")
    losses, step, total = [], 0, 0
    lp = log_path("train")
    if lp.exists():
        txt = lp.read_bytes()[-200000:].decode("utf-8", "replace")
        for m in re.finditer(r"'loss':\s*([0-9.]+).*?'epoch':\s*([0-9.]+)", txt):
            losses.append(float(m.group(1)))
        for m in re.finditer(r"(\d+)/(\d+)\s*\[", txt):
            step, total = int(m.group(1)), int(m.group(2))
    st["losses"] = losses[-200:]
    st["step"], st["total_steps"] = step, total
    st["percent"] = round(100 * step / total, 1) if total else 0
    return st


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send_json(self, obj, code=200):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def body(self):
        n = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(n) if n else b"{}"
        try:
            return json.loads(raw.decode("utf-8", "replace"))
        except Exception:
            return {}

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            b = (ROOT / "oso.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
        elif self.path == "/api/ping":
            self.send_json({"ok": True, "version": VERSION, "disk_free_gb": disk_free_gb()})
        elif self.path == "/api/sample":
            text = (ROOT / "sample-pairs.jsonl").read_text(encoding="utf-8")
            pairs, bad = parse_pairs(text)
            self.send_json({"ok": True, "name": "sample-pairs.jsonl SAMPLE ONLY",
                            "count": len(pairs), "bad": bad, "text": text,
                            "preview": pairs[:5]})
        elif self.path == "/api/bases":
            out = []
            for b in BASES:
                p = DATA / "bases" / b["id"]
                out.append({**b, "downloaded": (p / "config.json").exists(), "path": str(p)})
            self.send_json({"ok": True, "bases": out})
        elif self.path == "/api/tools":
            self.send_json({"ok": True, **tools_check()})
        elif self.path == "/api/state":
            self.send_json({"ok": True, "state": state, "disk_free_gb": disk_free_gb()})
        elif self.path == "/api/download/status":
            self.send_json({"ok": True, **job_status("download")})
        elif self.path == "/api/tools/status":
            self.send_json({"ok": True, **job_status("tools")})
        elif self.path == "/api/status":
            self.send_json({"ok":True,"version":VERSION,"training":job_status("train")["running"],"running":job_status("train")["running"]})
        elif self.path == "/api/train/status":
            self.send_json({"ok": True, **train_progress()})
        elif self.path == "/api/finish/status":
            self.send_json({"ok": True, **job_status("finish")})
        else:
            self.send_json({"ok": False, "msg": "not found"}, 404)

    def do_POST(self):
        d = self.body()
        if self.path == "/api/pairs/save":
            text = d.get("text", "")
            pairs, bad = parse_pairs(text)
            if not pairs:
                return self.send_json({"ok": False, "msg": "No usable pairs found. Each line must be JSON with instruction and output."})
            name = re.sub(r"[^A-Za-z0-9._-]", "_", d.get("name", "my-pairs.jsonl"))[:80]
            p = DATA / ("raw-" + name)
            p.write_text(text, encoding="utf-8")
            state.update(pairs_file=str(p), pairs_raw=len(pairs), pairs_clean=0, cleaned_file="")
            self.send_json({"ok": True, "count": len(pairs), "bad": bad, "preview": pairs[:5]})
        elif self.path == "/api/clean":
            if not state["pairs_file"]:
                return self.send_json({"ok": False, "msg": "Load pairs first."})
            pairs, bad = parse_pairs(Path(state["pairs_file"]).read_text(encoding="utf-8"))
            kept, dup, short = clean_pairs(pairs)
            out = DATA / "pairs-cleaned.jsonl"
            out.write_text("\n".join(json.dumps(p, ensure_ascii=False) for p in kept) + "\n",
                           encoding="utf-8")
            state.update(pairs_clean=len(kept), cleaned_file=str(out))
            self.send_json({"ok": True, "raw": len(pairs), "kept": len(kept),
                            "duplicates_removed": dup, "too_short_removed": short,
                            "bad_lines": bad, "file": str(out)})
        elif self.path == "/api/base/download":
            if not d.get("approved"):
                return self.send_json({"ok": False, "msg": "Tick the download approval box first. Nothing downloaded."})
            base = next((b for b in BASES if b["id"] == d.get("id")), None)
            if not base:
                return self.send_json({"ok": False, "msg": "Pick a base model from the list."})
            if disk_free_gb() < base["size_gb"] + 25:
                return self.send_json({"ok": False, "msg": "Not enough free disk. Need base size plus about 25 GB for training and the finished model. Free now: %s GB." % disk_free_gb()})
            dest = DATA / "bases" / base["id"]
            state.update(base_id=base["id"], base_path=str(dest))
            code = ("from huggingface_hub import snapshot_download;"
                    "snapshot_download(%r, local_dir=%r);print('BASE DOWNLOAD DONE')" % (base["repo"], str(dest)))
            start_job("download", [sys.executable, "-c", code])
            self.send_json({"ok": True, "msg": "Downloading %s from Hugging Face. Large download, can take a very long time depending on internet, disk, and GPU. Watch the log." % base["repo"]})
        elif self.path == "/api/base/use-local":
            p = Path(d.get("path", ""))
            if not (p / "config.json").exists():
                return self.send_json({"ok": False, "msg": "That folder has no config.json, so it is not a model folder."})
            state.update(base_id="local", base_path=str(p))
            self.send_json({"ok": True, "msg": "Using your model folder: " + str(p)})
        elif self.path == "/api/tools/install":
            if not d.get("approved"):
                return self.send_json({"ok": False, "msg": "Tick the install approval box first. Nothing installed."})
            start_job("tools", [sys.executable, "-m", "pip", "install", "-r", str(ROOT / "requirements.txt")])
            self.send_json({"ok": True, "msg": "Installing training tools. Large download, can take a very long time depending on internet, disk, and GPU. Watch the log."})
        elif self.path == "/api/train/start":
            if other_trainer_active() or job_status("train")["running"]:
                return self.send_json({"ok": False, "msg": "Stopped. Training is already running. Nothing killed, nothing trained."}, 409)
            if not state["cleaned_file"] or not state["pairs_clean"]:
                return self.send_json({"ok": False, "msg": "Load and clean your pairs first."})
            if not state["base_path"] or not (Path(state["base_path"]) / "config.json").exists():
                return self.send_json({"ok": False, "msg": "Download or pick a base model first."})
            tc = tools_check()
            if not tc["all_ok"]:
                return self.send_json({"ok": False, "msg": "Training tools missing. Press Install tools in Step 3 first."})
            if "NO GPU" in tc["gpu"]:
                return self.send_json({"ok": False, "msg": "PyTorch cannot see your video card. Training stopped before it started. Install the CUDA PyTorch build, then try again."})
            if disk_free_gb() < 25:
                return self.send_json({"ok": False, "msg": "Less than 25 GB free. Checkpoints are about 1 GB each, latest 10 kept. Free space first."})
            name = re.sub(r"[^A-Za-z0-9 _-]", "", d.get("model_name", "MyModel")).strip() or "MyModel"
            state["model_name"] = name
            run = DATA / "runs" / (name.replace(" ", "-") + "-" + time.strftime("%Y-%m-%d-%H%M"))
            run.mkdir(parents=True, exist_ok=True)
            state["run_dir"] = str(run)
            cmd = [sys.executable, str(ROOT / "train_model.py"),
                   "--base", state["base_path"], "--pairs", state["cleaned_file"],
                   "--out", str(run), "--name", name,
                   "--epochs", str(d.get("epochs", 2)), "--lr", str(d.get("lr", 0.0001)),
                   "--rank", str(d.get("rank", 32)), "--batch", str(d.get("batch", 4))]
            start_job("train", cmd)
            self.send_json({"ok": True, "run_dir": str(run),
                            "msg": "Training started in a new folder. Nothing overwritten. Checkpoints: latest 10 kept, older ones removed only after a newer one finishes, never the newest."})
        elif self.path == "/api/train/stop":
            with lock:
                j = jobs.get("train")
            if j and not j["done"]:
                j["proc"].terminate()
                self.send_json({"ok": True, "msg": "Stop sent. Your checkpoints stay in the run folder."})
            else:
                self.send_json({"ok": True, "msg": "Training is not running."})
        elif self.path == "/api/finish/start":
            run = d.get("run_dir") or state.get("run_dir", "")
            if not run or not Path(run).exists():
                return self.send_json({"ok": False, "msg": "No finished run folder found. Train first."})
            cmd = [sys.executable, str(ROOT / "merge_gguf.py"),
                   "--base", state["base_path"], "--run", run,
                   "--name", state.get("model_name", "MyModel")]
            start_job("finish", cmd)
            self.send_json({"ok": True, "msg": "Merging, making GGUF, adding to Ollama. Watch the log."})
        elif self.path == "/api/who":
            model = d.get("model", "")
            expect = (d.get("expect") or state.get("model_name", "")).lower()
            try:
                req = urllib.request.Request(
                    "http://127.0.0.1:11434/api/generate",
                    data=json.dumps({"model": model, "stream": False,
                                     "prompt": "Who are you? Answer with your name only."}).encode(),
                    headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=120) as r:
                    ans = json.loads(r.read()).get("response", "")
                self.send_json({"ok": True, "answer": ans,
                                "pass": bool(expect and expect in ans.lower())})
            except Exception as e:
                self.send_json({"ok": False, "msg": "Ollama did not answer: " + str(e)})
        elif self.path == "/api/shutdown":
            self.send_json({"ok": True, "msg": "ÖSO closing."})
            threading.Thread(target=lambda: (time.sleep(0.3), os._exit(0)), daemon=True).start()
        else:
            self.send_json({"ok": False, "msg": "not found"}, 404)


if __name__ == "__main__":
    print(VERSION, "on http://127.0.0.1:%d" % PORT, flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
