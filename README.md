# ÖSO Public v1.9.1 — train your own model on your own PC

ÖSO by Ilya Kaplan / One Brain

WARNING - FIRST SETUP DOWNLOADS ARE LARGE: the first setup downloads a base model and the training tools. This can take a very long time depending on your internet, disk, and GPU. Nothing downloads until you tick approval.

ÖSO is a step-by-step Windows wizard. Give it pairs (question + answer you want), train a small layer on a starting model, then make a finished model file for Ollama. Your pairs and model stay on your computer. Nothing is sent anywhere except downloads you approve: base model and training tools.

## What you need
- Windows 10 or 11
- NVIDIA video card, 8 GB video memory or more is best; small 1.5B model can work with less
- Plenty of free disk; training checkpoints and finished models are large
- Python 3.11 or newer from python.org, tick Add Python to PATH
- Ollama from ollama.com to run the finished model

## Use it
1. Unzip onto Desktop. Double-click START.bat. Do not run from a path with an exclamation mark.
2. Load your pairs file, or sample pairs to see how it works. Sample pairs are fictional demo only.
3. Clean pairs.
4. Pick a base model, tick approval, download it. Tick approval, install training tools once.
5. Name your model, keep safe settings, press Train. When done, Finish my model merges, makes GGUF Q4_K_M, adds to Ollama, who-test.
Pairs file, one JSON line each:
{"instruction": "Who are you?", "output": "I am MyModel."}

## Safety
- Splash start with percent. Compact buttons/menus.
- Trainer protection: if training is already running, ÖSO stops and kills nothing.
- New folder every run. Checkpoints kept latest 10. Nothing overwritten silently.
- Merge onto clean 16-bit, verify no quantization_config, then GGUF. Merging onto 4-bit makes a broken file.

## Honest limits
- Sandbox-tested; real-PC proof still being collected.
- Training a 7B model takes hours. Small models are faster.
- GGUF step needs llama.cpp tools; if it stops, merged model is still saved.
- Few pairs = repeating model. Add varied pairs.
- Base models have their own licences. Check before selling anything made with them.

## Licence
Apache-2.0 for ÖSO code. See LICENSE and NOTICE.txt. You own your pairs and models.

Discord: https://discord.gg/ztxU9nn7nY
White paper: https://github.com/SpectralworksAi/oso/blob/main/WHITEPAPER.md

## Training pairs in this public version
None of the creator's training pairs are included. Only 20 fictional sample pairs are inside, for demo only. Bring your own pairs.

## Gold Ö Capture thread grabber
Separate optional idea: a gold Ö button in the browser that grabs the open AI thread and saves it on your own PC as a proposal, so useful threads can become pairs later. It is NOT included in this public ÖSO zip: no clean public version is verified yet, and the private version carries personal rules. Do not use a capture tool that sends your threads anywhere without your approval.
