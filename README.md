# 防摔倒项目 —— 边缘AI + 云端AI（我负责的两条线）

开发板基线: **M5StickC Plus2 (ESP32, IMU/屏/喇叭/电池内置, ~150元)**
> 换板策略: 算法引擎(edge-ai/hmm_engine)是纯C、协议(cloud/mqtt_protocol.md)是文本契约,
> 换任何单片机只改 firmware/src 里的传感器读取层(约30行)。

## 目录
- docs/学习与项目路线图.md      总路线(M0~M6)
- docs/硬件选型对比.md          板卡论证
- docs/团队接口契约.md          五人分工的接缝(先冻结再并行)
- docs/市场化需求与KPI.md       市场化的指标与合规红线
- cloud/mqtt_protocol.md        设备-云协议 v0.1 + OTA清单格式
- edge-ai/hmm_engine/           论文HMM端侧推理引擎(纯C99, 零动态内存)
- edge-ai/python/hmm_to_c.py    模型->C头文件导出(训练/部署的桥梁)
- firmware/                     PlatformIO工程(M0采集+M3端推理骨架)

## 快速开始
1. 板子到货前(现在): VSCode装PlatformIO -> 打开firmware/ -> 编译通过
2. python edge-ai/python/hmm_to_c.py paper-init -> 生成fall_model.h放firmware/src/
3. 板子到货: 烧录 -> 串口115200看CSV -> 摔软垫采数据(当天完成M0)
