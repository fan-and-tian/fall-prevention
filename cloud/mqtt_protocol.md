# 设备-云消息协议 v0.3 —— 对齐学长方案 fall/v1 topic体系（待接入口同学冻结）

Topic 根: fall/v1/{device_id}/...  (模型分发: fall/v1/{model_version}/model)

| Topic | 方向 | QoS | 说明 |
|---|---|---|---|
| event | 上行 | 1 | 跌倒事件(含5s切片, 仅触发时发), payload见下 |
| telemetry | 上行 | 0 | 心跳+电量+状态, 5min周期 |
| ack | 上行 | 1 | 指令应答(按cmd_id) |
| cmd | 下行 | 1 | 重启/参数调整/开始上传 |
| ota | 下行 | 1 | 固件/模型升级通知(清单见ota_manifest) |
| (model) fall/v1/{model_version}/model | 下行 | 1 | 模型二进制分块写入storage分区 |

event payload(与学长方案4.2一致):
msg_id / device_id / ts / type / confidence / trigger("rule"|"rule+model"|"rule_fallback")
firmware_ver / model_ver / window{rate_hz:50, samples:256, axis:"a_mag", unit:"g"}
features{peak_g, valley_g, stillness_s, mean_g} / raw: base64(int8[256])

增量约定(我方需求, 学长方案没有的):
- confirm字段: 云端教师模型复核结果由服务端补写(设备只管发event, /v1/confirm在服务内部)
- 幂等: 服务端按msg_id去重; 断网本地队列+指数退避补传
- ota清单: {ota_id,target:"model"|"firmware",version,url,sha256,size,chunk_bytes,rollback}
- 模型包版本目录: /v1/model/{user_id|default} 返回当前生效版本+阈值(替代v0.2的cmd/config阈值字段)

安全: 每设备三元组 + TLS; ACL按device_id限topic; 敏感数据脱敏/授权/加密/可删
