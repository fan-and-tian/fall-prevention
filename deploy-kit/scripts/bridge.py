import json, os, requests
import paho.mqtt.client as mqtt

# ===== 配置区：全部从环境变量读取，方便容器化部署 =====
# MQTT Broker 地址，默认本机
BROKER = os.environ.get("MQTT_HOST", "127.0.0.1")
# MQTT 主题前缀，默认 fall/v1，实际订阅的是 fall/v1/+/event
PREFIX = os.environ.get("MQTT_PREFIX", "fall/v1")
# 云端确认接口地址（HTTP POST），默认本机 8000 端口
CONFIRM = os.environ.get("CONFIRM_URL", "http://127.0.0.1:8000/v1/confirm")


# 连接成功回调：paho-mqtt v2 回调签名为 (client, userdata, flags, reason_code, properties)
def on_connect(c, u, flags, rc, props=None):
    # 订阅通配符主题，“+”匹配一级任意名，即收到所有设备的 event 消息
    c.subscribe(f"{PREFIX}/+/event", qos=1)
    # flush=True 保证容器环境下日志立刻输出，不被缓冲
    print("subscribed", f"{PREFIX}/+/event", flush=True)


# 收到消息回调：(client, userdata, message)
def on_message(c, u, msg):
    # 把 payload 原始字节解析成 JSON 字典
    ev = json.loads(msg.payload)
    # 转发给 HTTP 确认接口，timeout 防止接口卡死拖住 MQTT 循环
    r = requests.post(CONFIRM, json=ev, timeout=15)
    # 打印来源主题、响应码和响应体，便于排查链路
    print(msg.topic, "->", r.status_code, r.json(), flush=True)


# 创建客户端，使用 VERSION2 回调 API，client_id 固定为 bridge-v0
c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="bridge-v0")
# 绑定连接与消息回调
c.on_connect, c.on_message = on_connect, on_message
# 连接 Broker，端口 1883，keepalive 60 秒
c.connect(BROKER, 1883, 60)
# 阻塞式网络循环，持续收消息（内部自动处理重连与心跳）
c.loop_forever()
