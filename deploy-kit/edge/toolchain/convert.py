"""onnx -> tflite 转换骨架 (我来实现, TODO处即作业清单)
输入: config/params.yaml 的 signal/model_budget 为准
用法: python convert.py teacher.onnx --out student_raw.tflite
"""
import argparse, sys

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("onnx")
    ap.add_argument("--out", default="student_raw.tflite")
    args = ap.parse_args()
    # TODO(我): 1) onnx -> tensorflow 模型 (onnx-tf 或直接用TF训练产物)
    # TODO(我): 2) 固定输入shape校验: (1,256,1), float32
    # TODO(我): 3) TFLiteConverter.from_... ; 先出不量化版验证转换链
    # TODO(我): 4) 打印算子清单, 对照TFLM支持表(不支持算子=让蒸馏同学改结构)
    print("[骨架] 转换链待实现; 检查点: 输入(1,256,1)固定shape / 算子全在TFLM白名单", file=sys.stderr)
    sys.exit(1)

if __name__ == "__main__":
    main()
