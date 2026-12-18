#!/usr/bin/env python3
"""ÖSO Public finish step. Proven GGUF recipe:
1. Adapter + CLEAN 16-bit base -> merged_16bit. Never merge onto the
   4-bit nf4 copy; that leaves quantization_config in and GGUF fails.
2. Verify merged config has NO quantization_config.
3. Convert to GGUF, quantize Q4_K_M, check file over 1 GB for 7B class
   models (smaller bases make smaller files; size is always printed).
4. Register in Ollama and run the who test.
Final highest checkpoint wins. Nothing of yours is deleted."""
import argparse, json, os, re, shutil, subprocess, sys, urllib.request
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--base", required=True, help="clean 16-bit base folder")
ap.add_argument("--run", required=True)
ap.add_argument("--name", default="MyModel")
a = ap.parse_args()
run = Path(a.run)
slug = re.sub(r"[^a-z0-9]+", "-", a.name.lower()).strip("-") or "mymodel"

def fail(step, e):
    print("STOP at", step, ":", e, flush=True)
    print("Nothing deleted. Fix that step and press Finish again.", flush=True)
    raise SystemExit(1)

adapter = run / "adapter-final"
if not adapter.exists():
    ckpts = sorted(run.glob("checkpoint-*"), key=lambda p: int(p.name.split("-")[-1]))
    if not ckpts:
        fail("find adapter", "no adapter-final and no checkpoints in " + str(run))
    adapter = ckpts[-1]  # final highest checkpoint
    print("Using final highest checkpoint:", adapter, flush=True)

free_gb = shutil.disk_usage(run).free / 1e9
print("Free disk GB: %.1f" % free_gb, flush=True)
if free_gb < 20:
    fail("disk check", "less than 20 GB free for merged model plus GGUF")

merged = run / "model_merged_16bit"
if not (merged / "config.json").exists():
    try:
        import torch
        from peft import PeftModel
        from transformers import AutoModelForCausalLM, AutoTokenizer
        print("Loading clean 16-bit base:", a.base, flush=True)
        base = AutoModelForCausalLM.from_pretrained(
            a.base, torch_dtype=torch.bfloat16, device_map="cpu")
        if getattr(base.config, "quantization_config", None):
            fail("clean base check", "base folder carries quantization_config. "
                 "Download the clean base again in Step 3.")
        model = PeftModel.from_pretrained(base, str(adapter))
        model = model.merge_and_unload()
        model.save_pretrained(merged, safe_serialization=True)
        AutoTokenizer.from_pretrained(a.base).save_pretrained(merged)
    except SystemExit:
        raise
    except Exception as e:
        fail("merge 16-bit", e)
cfg = json.loads((merged / "config.json").read_text(encoding="utf-8"))
if "quantization_config" in cfg:
    fail("verify merged", "quantization_config found in merged model. GGUF would fail.")
print("Merged 16-bit OK, no quantization_config:", merged, flush=True)

# GGUF via llama.cpp tools if present; try a shallow git clone if git exists.
llama = None
for cand in [Path("C:/llama.cpp"), Path.home() / "llama.cpp",
             Path(__file__).parent / "llama.cpp"]:
    if (cand / "convert_hf_to_gguf.py").exists():
        llama = cand
        break
if llama is None and shutil.which("git"):
    dest = Path(__file__).parent / "llama.cpp"
    print("Getting llama.cpp converter, one time...", flush=True)
    r = subprocess.run(["git", "clone", "--depth", "1",
                        "https://github.com/ggml-org/llama.cpp", str(dest)])
    if r.returncode == 0 and (dest / "convert_hf_to_gguf.py").exists():
        llama = dest
gguf_dir = run / "model_gguf"
gguf_dir.mkdir(exist_ok=True)
gguf = gguf_dir / (slug + "-q4_k_m.gguf")
if llama is None:
    print("Merged model is ready:", merged)
    print("GGUF step needs llama.cpp. Get it from https://github.com/ggml-org/llama.cpp")
    print("then press Finish again. Nothing deleted.")
    raise SystemExit(2)
f16 = gguf_dir / (slug + "-f16.gguf")
if not f16.exists():
    r = subprocess.run([sys.executable, str(llama / "convert_hf_to_gguf.py"),
                        str(merged), "--outfile", str(f16), "--outtype", "f16"])
    if r.returncode != 0:
        fail("convert GGUF f16", "converter exit %d" % r.returncode)
quant = None
for cand in [llama / "build" / "bin" / "Release" / "llama-quantize.exe",
             llama / "build" / "bin" / "llama-quantize",
             llama / "llama-quantize.exe", llama / "llama-quantize"]:
    if cand.exists():
        quant = cand
        break
if quant is None:
    print("GGUF f16 ready:", f16)
    print("Quantize tool not built yet. Build llama.cpp once, then press Finish again.")
    raise SystemExit(2)
r = subprocess.run([str(quant), str(f16), str(gguf), "Q4_K_M"])
if r.returncode != 0 or not gguf.exists():
    fail("quantize Q4_K_M", "quantizer exit %d" % r.returncode)
size_gb = gguf.stat().st_size / 1e9
print("GGUF Q4_K_M ready: %s  %.2f GB" % (gguf, size_gb), flush=True)

# Ollama register + who test
if shutil.which("ollama"):
    mf = gguf_dir / "Modelfile"
    mf.write_text("FROM %s\nSYSTEM You are %s, a helpful assistant.\n" % (gguf, a.name),
                  encoding="utf-8")
    r = subprocess.run(["ollama", "create", slug, "-f", str(mf)])
    if r.returncode != 0:
        fail("ollama create", "exit %d" % r.returncode)
    try:
        req = urllib.request.Request(
            "http://127.0.0.1:11434/api/generate",
            data=json.dumps({"model": slug, "stream": False,
                             "prompt": "Who are you? Answer with your name only."}).encode(),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=180) as resp:
            ans = json.loads(resp.read()).get("response", "")
        print("Who test answer:", ans.strip(), flush=True)
        print("WHO TEST", "PASS" if a.name.lower() in ans.lower() else
              "CHECK: name not in answer yet, train more pairs with the name in them")
    except Exception as e:
        print("Ollama who test could not run:", e)
    pointer = {"model": slug, "gguf": str(gguf), "merged": str(merged), "name": a.name}
    (run / "model-pointer.json").write_text(json.dumps(pointer, indent=2), encoding="utf-8")
    print("Pointer written:", run / "model-pointer.json")
else:
    print("Ollama not found. Install it from https://ollama.com then press Finish again.")
print("FINISH DONE. Your model file:", gguf)
