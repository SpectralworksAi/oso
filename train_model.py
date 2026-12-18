#!/usr/bin/env python3
"""ÖSO Public trainer: LoRA on a 4-bit nf4 base. Your pairs, your PC.
Proven recipe: train on nf4, then merge adapter onto a clean 16-bit
base in merge_gguf.py. Never train on a GGUF file."""
import argparse, json, os, shutil
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--base", required=True)
ap.add_argument("--pairs", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--name", default="MyModel")
ap.add_argument("--epochs", type=float, default=2)
ap.add_argument("--lr", type=float, default=0.0001)
ap.add_argument("--rank", type=int, default=32)
ap.add_argument("--batch", type=int, default=4)
a = ap.parse_args()

import torch
from datasets import Dataset
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from transformers import (AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig,
                          Trainer, TrainingArguments, TrainerCallback)

if not torch.cuda.is_available():
    raise SystemExit("STOP: PyTorch cannot see your video card. "
                     "Install the CUDA build of PyTorch, then run again.")
print("GPU:", torch.cuda.get_device_name(0), flush=True)
free_gb = shutil.disk_usage(a.out).free / 1e9
print("Free disk GB: %.1f. Checkpoints about 1 GB each, latest 10 kept." % free_gb, flush=True)
if free_gb < 20:
    raise SystemExit("STOP: less than 20 GB free. Free space first. Nothing deleted.")

pairs = [json.loads(l) for l in Path(a.pairs).read_text(encoding="utf-8").splitlines() if l.strip()]
print("Pairs:", len(pairs), flush=True)
tok = AutoTokenizer.from_pretrained(a.base)
if tok.pad_token is None:
    tok.pad_token = tok.eos_token

def render(p):
    msgs = [{"role": "system", "content": "You are %s, a helpful assistant." % a.name},
            {"role": "user", "content": p["instruction"]},
            {"role": "assistant", "content": p["output"]}]
    try:
        return tok.apply_chat_template(msgs, tokenize=False)
    except Exception:
        return "User: %s\nAssistant: %s%s" % (p["instruction"], p["output"], tok.eos_token)

ds = Dataset.from_list([{"text": render(p)} for p in pairs])
def tokenize(batch):
    enc = tok(batch["text"], truncation=True, max_length=1024, padding="max_length")
    enc["labels"] = [list(ids) for ids in enc["input_ids"]]
    return enc
ds = ds.map(tokenize, batched=True, remove_columns=["text"])

bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                         bnb_4bit_compute_dtype=torch.bfloat16,
                         bnb_4bit_use_double_quant=True)
model = AutoModelForCausalLM.from_pretrained(
    a.base, quantization_config=bnb, device_map="auto", torch_dtype=torch.bfloat16)
model = prepare_model_for_kbit_training(model)
model = get_peft_model(model, LoraConfig(
    r=a.rank, lora_alpha=a.rank * 2, lora_dropout=0.0, bias="none",
    task_type="CAUSAL_LM",
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                    "gate_proj", "up_proj", "down_proj"]))
model.print_trainable_parameters()

class KeepLatest10(TrainerCallback):
    """Retention: latest 10 checkpoints. Older removed only after a
    newer checkpoint finished saving. Never the newest."""
    def on_save(self, args, state, control, **kw):
        ckpts = sorted(Path(args.output_dir).glob("checkpoint-*"),
                       key=lambda p: int(p.name.split("-")[-1]))
        for old in ckpts[:-10]:
            print("Retention: removing old checkpoint", old.name, flush=True)
            shutil.rmtree(old, ignore_errors=True)

steps_per_epoch = max(1, len(pairs) // max(1, a.batch))
args = TrainingArguments(
    output_dir=a.out, per_device_train_batch_size=a.batch,
    gradient_accumulation_steps=max(1, 8 // max(1, a.batch)),
    num_train_epochs=a.epochs, learning_rate=a.lr,
    lr_scheduler_type="cosine", warmup_ratio=0.03, logging_steps=5,
    save_steps=max(50, steps_per_epoch // 4), save_total_limit=10,
    bf16=True, report_to=[], seed=42)
Trainer(model=model, args=args, train_dataset=ds, callbacks=[KeepLatest10()]).train()

adapter = Path(a.out) / "adapter-final"
model.save_pretrained(adapter)
tok.save_pretrained(adapter)
meta = {"name": a.name, "base": a.base, "pairs": len(pairs),
        "epochs": a.epochs, "lr": a.lr, "rank": a.rank}
(Path(a.out) / "run.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
print("TRAINING DONE. Adapter:", adapter, flush=True)
print("Next: Step 5 Finish merges onto a clean 16-bit base, makes GGUF, adds to Ollama.", flush=True)
