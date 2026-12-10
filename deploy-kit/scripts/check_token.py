import os
import requests

url = os.environ.get("LLM_URL", "https://open.bigmodel.cn/api/paas/v4/chat/completions")
model = os.environ.get("LLM_MODEL", "glm-4-flash")
key = os.environ.get("LLM_KEY", "")
if not key:
    raise SystemExit("先在根目录 .env 的 LLM_KEY= 后粘上智谱 key, 保存再运行")
r = requests.post(
    url,
    headers={"Authorization": "Bearer " + key},
    json={"model": model, "messages": [{"role": "user", "content": "只回复ok"}]},
    timeout=15,
)
print(r.status_code)
print(r.json())