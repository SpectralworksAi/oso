ÖSO Public v0.1.0
Train your own model, on your own PC, with your own examples.
ÖSO by Ilya Kaplan / One Brain

WHAT THIS IS
ÖSO is a step-by-step wizard. You give it pairs: a question and the
answer you want. It trains a small layer on top of a starting model,
then makes a finished model file you can run with Ollama.
Your pairs and your model stay on your computer. Nothing is sent
anywhere, except downloads you approve: the starting model and the
training tools.

WHAT YOU NEED
- Windows 10 or 11
- An NVIDIA video card. 8 GB of video memory or more is best.
  The small 1.5B starting model can work with less.
- About 40 GB of free disk for a 7B model. Less for small models.
- Python 3.11 or newer, from python.org. Tick Add Python to PATH.
- Ollama from ollama.com, if you want to run the finished model.

HOW TO USE IT - 5 STEPS
1. Unzip this folder onto your Desktop. Double-click START.bat.
   Do not run it from a folder path with an exclamation mark.
2. Step 1 Load: pick your pairs file, or load the sample pairs
   to see how it works. Sample pairs are only a demo.
3. Step 2 Clean: press Clean pairs. Copies and too-short lines go.
4. Step 3 Base: pick a starting model, tick approval, download it.
   Then tick approval and install the training tools, one time.
5. Step 4 Settings: name your model, keep the safe settings,
   press Train. Step 5 shows progress and the loss graph.
   When training ends, press Finish my model. It merges, makes
   the GGUF file, adds it to Ollama, and asks who it is.

YOUR PAIRS FILE
One JSON line per pair, like this:
{"instruction": "Who are you?", "output": "I am MyModel."}
More good pairs make a better model. A few hundred is a start.
Thousands is better. Write answers the way you want it to talk.

HOW IT WORKS, PLAIN
Training uses a 4-bit nf4 copy of the starting model, so it fits
on a home video card. Finish merges your trained layer onto a
clean 16-bit copy, checks no 4-bit settings are left inside,
then converts to GGUF Q4_K_M for Ollama. This order matters:
merging onto the 4-bit copy makes a broken file.
Checkpoints are about 1 GB each. The latest 10 are kept. Older
ones are removed only after a newer one finishes saving, and
never the newest. Every run gets a new folder. Your files are
never overwritten or deleted by ÖSO.

HONEST LIMITS
- First version. Tested in a sandbox, not yet on many real PCs.
- Training a 7B model takes hours. Small models are much faster.
- The GGUF step needs llama.cpp tools. ÖSO tries to get them
  with git if you have it. If that step stops, your merged model
  is still saved and the screen says what to do next.
- A model trained on few pairs will repeat itself. That is the
  pairs talking, not a bug. Add more varied pairs and retrain.
- Base models have their own licences. Check the model page on
  Hugging Face before you sell anything made with them.

LICENCE
See LICENSE-NOTE.txt. Short version: free to use and give away
with the creator credit kept. Final licence wording is the
creator's decision and may change in later versions.

ÖSO by Ilya Kaplan / One Brain
