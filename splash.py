import json, subprocess, sys, time, urllib.request, webbrowser
from pathlib import Path
HERE=Path(__file__).resolve().parent
def trainer_active():
    for port in (8791,8792,8795):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status",timeout=2) as r:
                d=json.loads(r.read().decode("utf-8","ignore"))
            if d.get("training") or d.get("running"): return True
        except Exception: pass
    return False
def run(log,pct):
    if "!" in str(HERE): log("Stopped. Move the OSO folder to a plain path with no exclamation mark. Nothing changed."); return
    pct(10); log("Step 1 check trainer")
    if trainer_active(): log("Stopped. Training is already running. Nothing installed, nothing killed."); return
    pct(35); log("Step 2 verify sample pairs")
    n=sum(1 for l in (HERE/"sample-pairs.jsonl").open(encoding="utf-8") if l.strip())
    log(f"Sample pairs: {n} fictional demo pairs only")
    pct(60); log("Step 3 make data folder")
    (HERE/"oso-data").mkdir(exist_ok=True)
    pct(85); log("Step 4 start OSO on this computer only")
    subprocess.Popen([sys.executable,str(HERE/"oso_server.py")],cwd=str(HERE))
    time.sleep(2); webbrowser.open("http://127.0.0.1:8795/")
    pct(100); log("Done. OSO Public v1.9.1 open.")
    log("First setup downloads are large and can take a very long time depending on internet, disk, and GPU.")
def main():
    try:
        import tkinter as tk
        from tkinter import ttk
    except Exception:
        run(print,lambda n: print(str(n)+"%")); return
    root=tk.Tk(); root.title("OSO Public v1.9.1"); root.geometry("640x420")
    tk.Label(root,text="\u00d6SO Public v1.9.1",font=("Segoe UI",20)).pack(pady=12)
    bar=ttk.Progressbar(root,maximum=100,length=560); bar.pack()
    txt=tk.Text(root,height=16,font=("Segoe UI",9)); txt.pack(fill="both",expand=True,padx=12,pady=12)
    def log(s): txt.insert("end",s+"\n"); txt.see("end"); root.update()
    def pct(n): bar["value"]=n; root.update()
    tk.Button(root,text="Start OSO",font=("Segoe UI",9),command=lambda: run(log,pct)).pack(pady=6)
    root.mainloop()
if __name__=="__main__": main()
