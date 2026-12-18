# ÖSO — train your own model on your own PC

ÖSO by Ilya Kaplan / One Brain

ÖSO is a step-by-step wizard for Windows. You give it pairs — a question
and the answer you want — and it trains a small layer on top of a starting
model, then makes a finished model file you can run with Ollama.

No code. One click to start. Your pairs and your model stay on your
computer. Nothing is sent anywhere, except downloads you approve: the
starting model and the training tools.

## What you need

- Windows 10 or 11
- An NVIDIA video card. 8 GB of video memory or more is best.
  The small 1.5B starting model can work with less.
- About 40 GB of free disk for a 7B model. Less for small models.
- Python 3.11 or newer, from python.org. Tick "Add Python to PATH".
- Ollama from ollama.com, if you want to run the finished model.

## How to use it — 5 steps

1. Download the zip from Releases. Unzip onto your Desktop.
   Double-click `START.bat`. Do not run it from a folder path with
   an exclamation mark in it.
2. **Load** — pick your pairs file, or load the sample pairs to see
   how it works. Sample pairs are only a demo.
3. **Clean** — press Clean pairs. Copies and too-short lines go.
4. **Base** — pick a starting model, tick approval, download it.
   Then tick approval and install the training tools, one time.
5. **Settings, then Train** — name your model, keep the safe settings,
   press Train. Watch progress and the loss graph. When training ends,
   press Finish my model. It merges, makes the GGUF file, adds it to
   Ollama, and asks the model who it is.

## Starting models you can pick

- Qwen2.5 1.5B — smallest, fastest, good first try
- Qwen2.5 3B
- Qwen2.5 7B — best quality, needs more disk and time
- Llama 3.2 3B

Downloads happen only after you tick approval. Sizes are shown first,
and free disk is checked before anything downloads.

## Your pairs file

One JSON line per pair:

```json
{"instruction": "Who are you?", "output": "I am MyModel."}
```

More good pairs make a better model. A few hundred is a start.
Thousands is better. Write answers the way you want it to talk.

## How it works, plain

Training uses a 4-bit nf4 copy of the starting model, so it fits on a
home video card. Finish merges your trained layer onto a clean 16-bit
copy, checks no 4-bit settings are left inside, then converts to GGUF
Q4_K_M for Ollama. This order matters: merging onto the 4-bit copy
makes a broken file.

Checkpoints are about 1 GB each. The latest 10 are kept. Older ones
are removed only after a newer one finishes saving, and never the
newest. Every run gets a new folder. Your files are never overwritten
or deleted by ÖSO.

## Honest limits

- First version, v0.1.0. Tested in a sandbox. Real-PC proof is still
  being collected — if something breaks on your PC, open an issue and
  say what the screen showed.
- Training a 7B model takes hours. Small models are much faster.
- The GGUF step needs llama.cpp tools. ÖSO tries to get them with git
  if you have it. If that step stops, your merged model is still saved
  and the screen says what to do next.
- A model trained on few pairs will repeat itself. That is the pairs
  talking, not a bug. Add more varied pairs and retrain.
- Base models have their own licences. Check the model page on
  Hugging Face before you sell anything made with them.

## Licence

Free to use and give away, with the creator credit kept.
See `LICENSE`. You own the pairs you train with and the models you make.

ÖSO by Ilya Kaplan / One Brain

## Community

Join the Öliverse Discord: https://discord.gg/zB2g2WTQ
Invite lands in #welcome. Expires in 7 days from Dec 17, 2026.

## White paper

One Brain white paper (Dec 17, 2026): [WHITEPAPER.md](WHITEPAPER.md)
