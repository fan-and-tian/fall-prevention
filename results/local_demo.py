import csv, sys, time, requests, tkinter as tk
from tkinter import messagebox
BASE = "http://127.0.0.1:9001"
path = sys.argv[1] if len(sys.argv) > 1 else r"C:\Users\13234\Desktop\反摔倒的项目\results\demo_window.csv"
rows = []
with open(path, newline="", encoding="utf-8") as f:
    for r in csv.reader(f):
        if not r or r[0].startswith("#"):
            continue
        rows.append([float(x) for x in r[:6]])
assert len(rows) == 256, "csv 必须 256 行 x 6 列"
ev = {"msg_id": "local-" + str(int(time.time())), "device_id": "dev-01",
      "ts": int(time.time()), "window_g": rows}
j = requests.post(BASE + "/v1/confirm", json=ev, timeout=5).json()
c = requests.post(BASE + "/v1/copy",
                  json={"confirmed": j.get("confirmed", True), "features": {}}, timeout=5).json()
title = "疑似跌倒" if j.get("confirmed") else "误报"
text = ("判定: " + title + "\n概率: " + str(j.get("teacher_prob"))
        + "\n引擎: " + str(j.get("engine")) + "\n文案: " + str(c.get("copy")))
print(text, flush=True)
root = tk.Tk(); root.withdraw()
messagebox.showinfo(title, text)
root.destroy()
