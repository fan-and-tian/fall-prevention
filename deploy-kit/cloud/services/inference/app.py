"""云端AI服务(骨架可跑): 事件复核 /v1/confirm + 模型目录 /v1/model + 重训 /v1/retrain
当前 confirm 为 mock 判据(规则化特征), 真教师模型接入在W5 —— 但API/载荷/幂等结构即最终版。
运行: uvicorn app:app --port 8000   (或 docker)
"""
import time, uuid, os, json, re
import requests
from fastapi import FastAPI, Request
try:
    import yaml, pathlib
    _cfg = pathlib.Path(os.environ.get("FALL_PARAMS", "/cfg/params.yaml"))
    if not _cfg.exists():
        _cfg = pathlib.Path(__file__).resolve().parents[3] / "config" / "params.yaml"
    P = yaml.safe_load(open(_cfg, encoding="utf-8"))
except Exception:
    P = {}  # 容错: 独立起服务时不依赖配置

CLOUD = (P.get("cloud") or {}); ENG = CLOUD.get("engine", "stub"); LLM = CLOUD.get("llm", {})

def llm_confirm(f):
    r = requests.post(LLM["url"], headers={"Authorization": "Bearer " + os.environ["LLM_KEY"]},
        json={"model": LLM["model"], "temperature": LLM.get("temperature", 0),
              "max_tokens": LLM.get("max_tokens", 200),
              "messages": [{"role": "system", "content": LLM["prompt"]},
                           {"role": "user", "content": json.dumps(f, ensure_ascii=False)}]},
        timeout=LLM.get("timeout_s", 3))
    txt = r.json()["choices"][0]["message"]["content"].strip()
    txt = re.sub(r"^```(json)?|```$", "", txt).strip()
    out = json.loads(txt)
    return {"confirmed": bool(out.get("confirmed", True)),
            "prob": max(0.0, min(1.0, float(out.get("prob", 1.0)))),
            "reason": str(out.get("reason", "")), "family_message": str(out.get("family_message", ""))}

app = FastAPI(title="fall-ai-service", version="0.1.0-skeleton")
MODEL_VER = "cnn-m2026r0"
SEEN = set()  # msg_id幂等去重(演示级; 生产换Redis)

@app.get("/healthz")
def healthz():
    return {"status": "ok", "model_ver": MODEL_VER, "engine": ENG, "ts": int(time.time())}

@app.post("/v1/confirm")
async def confirm(ev: Request):
    e = await ev.json()
    mid = e.get("msg_id")
    if mid in SEEN:
        return {"dedup": True, "msg_id": mid}
    SEEN.add(mid)
    f = e.get("features", {})
    if ENG == "llm":
        try:
            out = llm_confirm(f); eng = "llm"
        except Exception:
            out = {"confirmed": True, "prob": 1.0, "reason": "llm超时/解析失败,兜底照报", "family_message": ""}
            eng = "llm-fallback"
        return {"msg_id": mid, "device_id": e.get("device_id"), "confirmed": out["confirmed"],
                "teacher_prob": out["prob"], "engine": eng, "reason": out["reason"],
                "family_message": out["family_message"]}
    if ENG == "model":
        raise NotImplementedError("W5 教师模型接入")
    peak = f.get("peak_g", 0); valley = f.get("valley_g", 9); still = f.get("stillness_s", 0)
    # mock教师判据(占位): 自由落体+冲击+静止三特征与逻辑
    score = (1.0 if peak >= 2.0 else 0.3) * (1.0 if valley <= 0.5 else 0.4) * (1.0 if still >= 1.5 else 0.5)
    teacher = round(min(score, 1.0), 3)
    return {"msg_id": mid, "device_id": e.get("device_id"), "confirmed": teacher >= 0.6,
            "teacher_prob": teacher, "engine": "mock-v0",
            "note": "真TCN教师模型W5接入; 门禁见params.yaml.gate"}

@app.get("/v1/model/{user_id}")
def model_dir(user_id: str):
    return {"scope": "default" if user_id == "default" else "user",
            "version": MODEL_VER,
            "url": "http://<server>/fall/v1/" + MODEL_VER + "/model",
            "sha256": "TBD-模型仓库接入后生成", "pth": 0.7,
            "compat": {"min_fw": "1.2.0", "arch": "esp32s3", "preproc": "rs50-norm981-v1"}}

@app.post("/v1/retrain")
async def retrain(body: Request):
    b = await body.json()
    return {"task_id": f"rt-{uuid.uuid4().hex[:8]}", "status": "queued", "user": b.get("user_id"), "engine": "stub-P3接通cron"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
