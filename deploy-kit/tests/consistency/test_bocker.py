import paho.mqtt.client as mqtt
c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
c.connect("127.0.0.1", 1883, 60)   # 公共broker改成 broker.emqx.io
print("broker ok")
c.disconnect()
