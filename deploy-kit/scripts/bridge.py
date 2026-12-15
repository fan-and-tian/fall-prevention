import json, os, requests, threading
import paho.mqtt.client as mqtt

BROKER = os.environ.get("MQTT_HOST", "127.0.0.1")
PREFIX = os.environ.get("MQTT_PREFIX", "fall/v1")
CONFIRM = os.environ.get("CONFIRM_URL", "http://127.0.0.1:9001/v1/confirm")
TIMEOUT = float(os.environ.get("CONFIRM_TIMEOUT_S", "3"))
HIGH = float(os.environ.get("HIGH_CONF_DIRECT", "0.85"))

def on_connect(c, u, flags, rc, props=None):
    c.subscribe(f"{PREFIX}/+/event", qos=1)
    print("subscribed", f"{PREFIX}/+/event", flush=True)

def on_message(c, u, msg):
    ev = json.loads(msg.payload)                                        
    dev = ev.get("device_id", "unknown")
    conf = float(ev.get("confidence", 0.0))
    if conf >= HIGH:                      # F6 高置信直推, 不等云
        out = {"engine": "edge-direct", "confirmed": True, "prob": conf,
               "reason": "高置信直推, 不复核"}
    else:
        try:
            out = requests.post(CONFIRM, json=ev, timeout=TIMEOUT).json()
        except Exception as ex:           # F6 3s 超时/异常 fail-open 照报
            out = {"engine": "fail-open", "confirmed": True, "prob": conf,
                   "reason": f"confirm超时/异常{type(ex).__name__}, 照报"}
    payload = {"msg_id": ev.get("msg_id"), "device_id": dev, **out}
    c.publish(f"{PREFIX}/{dev}/confirm", json.dumps(payload, ensure_ascii=False), qos=1)
    if conf >= HIGH:
        threading.Thread(target=lambda: requests.post(CONFIRM, json=ev, timeout=TIMEOUT), daemon=True).start()

    print(msg.topic, "->", payload, flush=True)

c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="bridge-v0")
c.on_connect, c.on_message = on_connect, on_message
c.connect(BROKER, 1883, 60)
c.loop_forever()
