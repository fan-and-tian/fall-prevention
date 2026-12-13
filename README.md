# 防摔倒项目 —— 我(AI部署线)的工作区

主线基准: 学长《防摔检测设备·端云协同可行方案V1.0》(2026-12-10)
统一参数: **ESP32-S3 + MPU6050 / 50Hz / 256点窗 / a÷9.81 / 规则触发 + int8 1D-CNN(TFLM) / MQTT fall/v1**

## 文档索引（现行 vs 历史）
现行(按此干活):
- docs/团队协作契约_v1.md      全员版:链路图+可交接文件F1-F9(组会就用这份)
- docs/我的项目任务书.md        v2: D1-D4交付物+周计划(=我的主文档)
- docs/组内对接指南_蒸馏与接入口.md  两条接缝细则(图示+话术+验收)
- docs/方案对账_学长方案.md     与我v1路线的冲突裁定+3个待确认问题
- docs/团队接口契约.md          v0.3: 我方视角的接缝与冻结清单
- docs/AI部署地图v2.md          四个落点: 端侧TFLM/云端复核/重训门禁/分块OTA
- cloud/mqtt_protocol.md        设备-云协议 v0.3(fall/v1) + ota_manifest样例
- docs/市场化需求与KPI.md       市场底线(含P1门禁数字)
- docs/学长方案_防摔检测设备.txt 学长方案全文提取版
历史(挂横幅仅供回溯): 学习与项目路线图 / 硬件选型对比 / 个人里程碑 / 阶段0执行清单(仍当周计划用, 见顶部修改注) / AI部署地图与团队推动机制v1

## 代码区状态
- deploy-kit/            周末交付的初始化模板(参数真源+API+可跑云端骨架+假设备+回归工具)
- edge-ai/hmm_engine + python/  论文HMM参考实现=跳板教具(读edge-ai/README.md)
- firmware/              参考骨架, 正式固件归单片机同学; main.cpp顶部有新旧参数对照注
- 待建(W2-W4): edge-ai/preprocessing, edge-ai/training, edge-ai/tools

## 本周三件事(任务书v2之W1)
1. 环境: VSCode+git+python(venv); WSL2(Ubuntu24.04+Docker+mosquitto)并行装
2. SisFall: 200->50Hz重采样对比实验(隔点vs均值) -> asvm四阶段图 -> 带数据找学长拍板params里的TBD
3. 组内: 发团队协作契约_v1.md + 五条接口消息; 周五第一次联调(F9用例1)
