"""假设备(联调神器): 没板子也能给全链路喂数据
打印事件:      python fake_device.py --once
发到MQTT:      pip install paho-mqtt; python fake_device.py --pub --host <broker_ip>
"""
import argparse, base64, json, time, uuid, random

def make_event(dev="DEV-DEMO01"):
    raw = bytes(random.randrange(20, 127) for _ in range(256))
    return {
      "msg_id": f"evt_{uuid.uuid4().hex[:12]}", "device_id": dev, "ts": int(time.time()),
      "type": "fall", "confidence": round(random.uniform(0.75, 0.98), 3),
      "trigger": random.choice(["rule+model", "rule_fallback"]),
      "firmware_ver": "0.9.0-dev", "model_ver": "cnn-m2026r0",
      "window": {"rate_hz": 50, "samples": 256, "axis": "a_mag", "unit": "g"},
      "features": {"peak_g": round(random.uniform(2.1, 3.4), 2), "valley_g": round(random.uniform(0.1, 0.55), 2),
                   "stillness_s": round(random.uniform(1.2, 5.0), 1), "mean_g": round(random.uniform(0.9, 1.3), 2)},
      "raw": base64.b64encode(raw).decode(),
    }

ap = argparse.ArgumentParser()
ap.add_argument("--once", action="store_true"); ap.add_argument("--pub", action="store_true")
ap.add_argument("--host", default="127.0.0.1"); ap.add_argument("--interval", type=float, default=5)
a = ap.parse_args()
if a.pub:
    import paho.mqtt.publish as pub
    while True:
        e = make_event(); pub.single([("fall/v1/%s/event" % e["device_id"], json.dumps(e), 1, False)], hostname=a.host)
        print("published", e["msg_id"]); time.sleep(a.interval)
else:
    print(json.dumps(make_event(), ensure_ascii=False, indent=2))
