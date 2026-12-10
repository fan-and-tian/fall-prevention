from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")                      # 无窗口也能存图
import matplotlib.pyplot as plt
from scipy.signal import firwin, freqz, sosfiltfilt, butter

ROOT = Path(__file__).resolve().parents[1]      # 反摔倒的项目/
DATA = ROOT / "data" / "SisFall_dataset"
SUBJ = "SA01"
OUT = ROOT / "results"
OUT.mkdir(parents=True, exist_ok=True)           # 目录不存在就自动建

FS_RAW, FS = 200, 50
DEC = FS_RAW // FS                              # 抽取倍数 = 4
G_PER_BIT = (2 * 16) / 2 ** 13                  # ADXL345 ±16g / 13bit

TAPS = 101
H = firwin(TAPS, 20, fs=FS_RAW, window="hamming")        # 线性相位 FIR
SOS = butter(4, 20, btype="low", fs=FS_RAW, output="sos")  # 对照用 IIR


def load_g(name):
    rows = []
    for line in (DATA / SUBJ / name).read_text(encoding="utf-8").splitlines():
        line = line.strip().rstrip(";")
        if not line:
            continue
        rows.append([int(x) for x in line.split(",")[:3]])
    return np.asarray(rows, dtype=np.float64) * G_PER_BIT


def lp_decimate(raw, h=H):
    pad = (len(h) - 1) // 2
    p = np.pad(raw, ((pad, pad), (0, 0)), mode="reflect")     # 反射填充，避免两端补零
    f = np.column_stack([np.convolve(p[:, k], h, mode="valid") for k in range(3)])
    return f[::DEC]                                           # 先滤后抽


def asvm(g):
    return np.sqrt((g ** 2).sum(axis=1))


def arms_of(raw):
    n4 = len(raw) // DEC * DEC                                # 裁到 4 的整数倍
    return {
        "dec":    raw[::DEC],
        "avg":    raw[:n4].reshape(-1, DEC, 3).mean(axis=1),
        "lp":     lp_decimate(raw),
        "butter": sosfiltfilt(SOS, raw, axis=0)[::DEC],
    }


print("%-6s %-8s %8s %8s %8s %6s" % ("样本", "方案", "峰值/g", "最小/g", "均值/g", "点数"))
for name, tag in [("F01_SA01_R01.txt", "fall"), ("D01_SA01_R01.txt", "walk")]:
    raw = load_g(name)
    arms = arms_of(raw)

    plt.figure(figsize=(11, 4))
    for label, g in arms.items():
        a = asvm(g)
        v = asvm(g)
        t = np.arange(len(a)) / FS
        print("%-6s %-8s %8.2f %8.2f %8.2f %6d" % (tag, label, v.max(), v.min(), v.mean(), len(a)))
        plt.plot(t, a, lw=0.7, label="%s  peak=%.2fg" % (label, v.max()))

    plt.axhline(1.0, color="gray", ls="--", lw=0.8)
    plt.xlabel("t / s")
    plt.ylabel("asvm / g")
    plt.title("%s  %s  (50Hz, 4 arms)" % (tag, name))
    plt.legend(fontsize=8, ncol=2)
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(OUT / ("arms_%s.png" % tag), dpi=120)
    plt.close()

w, Hh = freqz(H, worN=1024, fs=FS_RAW)
plt.figure(figsize=(7, 3.5))
plt.plot(w, 20 * np.log10(np.abs(Hh) + 1e-12))
plt.axvline(20, color="k", ls=":")
plt.axvline(FS / 2, color="r", ls=":")
plt.xlabel("f / Hz")
plt.ylabel("|H| / dB")
plt.title("FIR %d taps, fc=20Hz @200Hz" % TAPS)
plt.ylim(-90, 5)
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(OUT / "fir_response.png", dpi=120)
plt.close()
print("done")
