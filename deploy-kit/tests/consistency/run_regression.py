"""回归runner(可跑): 比对两份csv, 容差判定"""
import argparse, csv, sys
ap = argparse.ArgumentParser(); ap.add_argument("golden"); ap.add_argument("device"); ap.add_argument("--tol", type=float, default=1e-4)
a = ap.parse_args()
g = {r[0]: float(r[1]) for r in csv.reader(open(a.golden, encoding="utf-8"))}
bad, n = [], 0
for r in csv.reader(open(a.device, encoding="utf-8")):
    n += 1
    if r[0] not in g or abs(g[r[0]] - float(r[1])) > a.tol: bad.append(r[0])
print(f"total={n} pass={n-len(bad)} fail={len(bad)}"); print("失败:", bad[:10]); sys.exit(1 if bad else 0)
