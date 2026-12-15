# 设备-云 MQTT 协议 v0.4（fall/v1 体系）

> 版本史: v0.1 话题骨架 / v0.2 双轨+fail-open / v0.3 msg_id 幂等+断网补传 / v0.4(12-15)=raw 六通道按通道分段+scale 定值+confirm 回包字段集钉死, 与团队协作契约 v2.7 第三节设备-云协议条对齐。
> 变更规则: 改本文件=升版本+群内@单片机同学与云端接入口同学确认, 口头无效。维护: AI部署(钟培梁)。
> 书面依据唯一件: 本文件; 代码实现见 deploy-kit/scripts/bridge.py 与 fake_device.py, 冲突以本文件为准并修代码。

## 一、话题表

| 话题 | 方向 | QoS | 用途 |
|---|---|---|---|
| fall/v1/{device_id}/event | 设备→云 | 1 | 跌倒事件(带置信度+窗口或raw切片) |
| fall/v1/{device_id}/telemetry | 设备→云 | 0 | 周期遥测(电量/信号/温度), 留位未消费 |
| fall/v1/{device_id}/ack | 设备→云 | 1 | 设备对 cmd/ota 的回执, 留位未消费 |
| fall/v1/{device_id}/cmd | 云→设备 | 1 | 下行命令(取消告警/校准/重启), 留位 |
| fall/v1/{device_id}/ota | 云→设备 | 1 | OTA 指令(版本+分片调度), 留位 |
| fall/v1/{ver}/model | 云→设备 | 1 | 模型 bin 分片下发, 留位 |
| fall/v1/{device_id}/confirm | 云(bridge)→家属端/接入口 | 1 | 复核判定回包(双轨统一出口) |

bridge 当前订阅: fall/v1/+/event; 发布: fall/v1/{device_id}/confirm。telemetry/ack/cmd/ota/model 五类为留位, 实现时不改话题名。

## 二、event 载荷（JSON, UTF-8）

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| msg_id | string(uuid) | 是 | 幂等键, 重发同 id 回 dedup |
| device_id | string | 是 | 设备标识, 决定 confirm 话题 |
| ts | int(unix秒) | 是 | 事件时间 |
| confidence | float 0..1 | 是 | 端侧置信度, 双轨分流依据 |
| features | object | 否 | peak_g/valley_g/stillness_s/edge_prob/trigger, stub 与 llm 档用 |
| window_g | float[256][6] | 二选一 | 物理量窗: acc 单位 g, gyro 单位 deg/s; 列序 ax,ay,az,gx,gy,gz |
| raw_b64 | string(base64) | 二选一 | int8 1536 字节切片, 布局见第三节; 与 window_g 同给时 window_g 优先 |

窗口语义: 256 步 × 6 通道 @50Hz ≈ 5.12s（冲击前 2s + 冲击后 3s）; 一次事件一窗一判定。

## 三、raw 切片布局与 scale 定值（契约 v2.7 钉死）

- 字节序: int8[256×6] 按通道分段, 即 ax 块 256 字节、ay 块 256、az 块 256、gx 块 256、gy 块 256、gz 块 256, 共 1536 字节; base64 后约 2048 字符(≈2KB/事件)。
- 反量化定值: acc scale = 4/127 g/LSB ≈ 0.031496（127 ↔ 4g）; gyro scale = 500/127 deg/s/LSB ≈ 3.937008（127 ↔ 500dps）。定值同步 config/params.yaml cloud.quant_scale。
- 服务内部单位口径: acc 乘 acc_scale=9.81 转 m/s², gyro 保持 deg/s（params cloud.teacher_input）; 教师输入列归一化系数待蒸馏AI同学 12-17 前交（契约第八节开放项第一条）, 当前 gyro_norm=1.0 占位。
- 形状不合格(≠1536 字节)→回 engine=teacher-raw-shape 照报放行, 不 500。
- TDengine 切片表一次建 6 列（接入口同学注意, 留位未接库）。

## 四、confirm 回包字段集（bridge 发布到 confirm 话题）

| 字段 | 类型 | 说明 |
|---|---|---|
| msg_id | string | 原事件 id |
| device_id | string | 原设备 id |
| confirmed | bool | 是否推送家属端 |
| prob / teacher_prob | float | 判定概率(教师档为 teacher_prob) |
| engine | string | 见第五节枚举 |
| reason | string | 一句话依据 |
| family_message | string | 家属文案占位(文案真值走 /v1/copy 五字段集) |
| dedup | bool | 仅幂等命中时回 {"dedup":true,"msg_id":...} |

## 五、双轨推送与降级（契约 v2.7 第三节）

- confidence ≥ 0.85: 直推(edge-direct), 不等云端; 另起异步线程调 confirm 存档（bridge 已实现）。
- confidence < 0.85: 同步 POST /v1/confirm, 超时 3s; 教师 prob ≥ 0.7 推, 否则入库标 pending（DB 留位, 当前 trace 留痕）。
- confirm 超时/宕机/异常: fail-open 照推（宁误报不漏报）, engine=fail-open。
- engine 枚举: teacher-v0 / teacher-no-window / teacher-raw-shape / teacher-ort-missing / teacher-error / edge-direct / fail-open / stub / llm / llm-fallback。
- 教师文件开关: models/teacher.onnx 改名 teacher.onnx.off 即回 stub 档, 每请求现查无需重启。

## 六、幂等与断网补传

- msg_id 幂等: 服务内存 SEEN 集合去重（演示级; 生产换 Redis, 已知债）。
- QoS1 + 设备侧断网队列补传（单片机同学固件实现, 板到后联调）。
- 重发同 msg_id 不会二次推送家属端。

## 七、联调验收（每周五 F9 用例引用）

```powershell
# 订阅复核回包
& "C:\Users\13234\venvs\fall\Scripts\python.exe" -c "import paho.mqtt.client as m;c=m.Client(m.CallbackAPIVersion.VERSION2);c.on_message=lambda c,u,msg:print(msg.topic,msg.payload.decode(),flush=True);c.connect('127.0.0.1',1883,60);c.subscribe('fall/v1/+/confirm');c.loop_forever()"
# 发双轨事件
$env:FAKE_CONF="0.6"; $env:FAKE_DUAL="1"; & "C:\Users\13234\venvs\fall\Scripts\python.exe" "C:\Users\13234\Desktop\反摔倒的项目\deploy-kit\scripts\fake_device.py"
```

标志: 低置信条 engine=teacher-v0 带真概率; -hi 条 engine=edge-direct 0.9; 停 inference 再发→engine=fail-open 照报; 同 msg_id 重发→dedup。

## 八、端口与暴露（引用契约 v2.7 第四节, 不重复定义）

对外仅 8883(MQTT-TLS) 与 443(HTTPS 备案域名); 1883 明文联调仅限内网; 8000 接入口 / 9001 我的 inference / 9000 image 演示均内网; 教师模型永远不出 9001, 设备永远不直连我的 HTTP。