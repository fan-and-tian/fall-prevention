"""int8量化骨架: PTQ(代表数据集) / QAT(接蒸馏同学的量化训练版)
用法: python quantize.py student_raw.tflite --calib data/calib_windows.bin --out student_int8.tflite
关键红线(学长方案3.3): scale/zero_point 由量化产生, 严禁手改; 端侧预处理=训练预处理
"""
import argparse, sys, numpy as np
from pathlib import Path

def rep_gen(path, n=200):
    """代表数据集: 从SisFall(降采样到50Hz后)随机抽n个256点窗, 已/9.81归一化"""
    # TODO(我): 读取预处理库产出的 .npy (必须与训练同一函数生成!)
    yield np.zeros((1, 256, 1), dtype=np.float32)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tflite"); ap.add_argument("--calib"); ap.add_argument("--out")
    args = ap.parse_args()
    # TODO(我): TFLiteConverter, optimizations=[INT8], representative_dataset=rep_gen(...)
    # TODO(我): 量化后立刻跑一致性回归(10条抽样)再交整包
    print("[骨架] 量化待实现; 交付前必过: tests/consistency 容差1e-4", file=sys.stderr)
    sys.exit(1)

if __name__ == "__main__":
    main()
