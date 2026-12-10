# 设备-云消息协议 v0.1（草案，待与"云端接入口"负责人冻结）

## 传输
MQTT over TCP(量产建议 TLS + 4G Cat.1)，Topic 根: fd/{productKey}/{deviceId}/

| Topic | 方向 | QoS | 触发 |
|---|---|---|---|
| telemetry | 上行 | 0 | 周期5min: 电量/信号/累计事件/佩戴状态 |
| event | 上行 | 1 | 跌倒报警(含二次确认标记) |
| samples | 上行 | 1 | 事件前后10s原始窗(供云端复核/再训练) |
| status | 上行 | 1( retained+LWT) | 上下线 |
| cmd/config | 下行 | 1 | 阈值/参数个性化下发 |
| cmd/ota | 下行 | 1 | 模型/固件更新清单 |
| ack | 双向 | 1 | 按 msg_id 确认 |

## event 消息体(JSON)
{ "msg_id": "uuid", "ts": 1733800000, "user_id": "u_001",
  "type": "fall", "confidence": 0.87, "model_ver": "hmm-2026r3",
  "confirm": "edge_only",            // edge_only | cloud_confirmed | rejected
  "battery": 82, "win_summary": {"peak_g": 2.7, "freefall_ms": 260, "post_still_s": 8} }

## ota 清单(cmd/ota) —— 示例见 ota_manifest.example.json
规则: 设备校验 sha256+size -> 下载 -> 双分区/参数备份 -> 生效 -> 上报新版本; 失败自动回滚。
先做"参数级OTA"(只下发 fall_model.h 对应的JSON参数), 固件级OTA后置。

## 安全与合规底线(市场化必须)
- 每设备独立三元组(clientId/username/deviceSecret), 服务端限流。
- 老人位置/行为数据按敏感个人信息处理: 最小化上传、存储加密、可导出可删除。
