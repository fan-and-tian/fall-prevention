import json, time, uuid, os
import paho.mqtt.client as mqtt

# ===== 配置区：从环境变量读取，方便换成别的 Broker / 主题前缀 =====
# MQTT Broker 地址，默认本机
BROKER = os.environ.get("MQTT_HOST", "127.0.0.1")
# 主题前缀，默认 fall/v1，拼出来后为 fall/v1/fake-01/event
PREFIX = os.environ.get("MQTT_PREFIX", "fall/v1")

# 构造一条模拟的跌倒事件报文
ev = {
    "msg_id": str (uuid.uuid4 ()),          # 全局唯一消息 ID，便于云端幂等去重与链路追踪
    "device_id": "fake-01",               # 模拟设备编号，与 client_id、主题层级保持一致
    "ts": int(time.time()),               # 事件时间戳，秒级 Unix 时间
    "features": {                         # 算法侧提取的跌倒特征
        "peak_g": 3.2,                    # 加速度峰值（单位 g），跌倒时冲击明显偏高
        "valley_g": 0.3,                  # 后段谷值（单位 g），失重阶段接近 0
        "stillness_s": 2.0                # 跌倒后静止时长（秒），人倒地不动是关键判据
    },
    "confidence": float (os.environ.get ("FAKE_CONF", "0.6")),                    # 端侧概率: <0.85 走教师同步复核轨(F6双轨)
    "window_g": [[1.0,0,0,0,0,0]]*100 + [[3.0,0,0,0.5,0,0]]*10 + [[0.3,0,0,0,0,0]]*20 + [[1.0,0,0,0,0,0]]*126   # 256x6窗(g): 冲击-失重-静止尾
}
_csv = os.environ.get("FAKE_WINDOW_CSV")
if _csv:
    import csv as _c
    _rows = [[float(x) for x in r[:6]] for r in _c.reader(open(_csv, newline="", encoding="utf-8")) if r and not r[0].startswith("#")]
    assert len(_rows) == 256, "csv 必须 256 行 x 6 列"
    ev["window_g"] = _rows


# 创建客户端，回调 API 用 VERSION2，client_id 固定为 fake-01
c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="fake-01")
# 连接 Broker，端口 1883，keepalive 60 秒
c.connect(BROKER, 1883, 60)
# 启动后台网络线程；脚本要主动发消息而不是阻塞等待，所以用 loop_start 而非 loop_forever
c.loop_start()

# 发布事件：payload 为 JSON 字符串，QoS 1 保证至少送达一次
# wait_for_publish() 阻塞到 PUBACK 回来，确保消息真的发出去了再继续往下走
c.publish(f"{PREFIX}/fake-01/event", json.dumps(ev), qos=1).wait_for_publish()
if os.environ.get("FAKE_DUAL") == "1":
    hi = {**ev, "msg_id": ev["msg_id"] + "-hi", "confidence": 0.9}
    c.publish(f"{PREFIX}/fake-01/event", json.dumps(hi), qos=1).wait_for_publish()
    print("published", hi["msg_id"])

# 打印消息 ID，方便和下游日志对账
print("published", ev["msg_id"])

# 收尾：停掉网络线程并断开连接，避免进程挂住
c.loop_stop()
c.disconnect()
