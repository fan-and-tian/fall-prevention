"""云端AI服务(骨架可跑): 事件复核 /v1/confirm + 模型目录 /v1/model + 重训 /v1/retrain
当前 confirm 为 mock 判据(规则化特征), 真教师模型接入在W5 —— 但API/载荷/幂等结构即最终版。
运行: uvicorn app:app --port 8000   (或 docker)
"""
import time, uuid, os, json, re, pathlib
import requests
import numpy as np
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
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

@app.post("/v1/copy")
async def copy(req: Request):
    b = await req.json()
    confirmed = bool(b.get("confirmed", True))
    if CLOUD.get("llm", {}).get("enabled") and os.environ.get("LLM_KEY"):
        try:
            out = llm_confirm(b.get("features", {}))
            return {"engine": "llm", "copy": out.get("family_message", "")}
        except Exception:
            pass
    dc = CLOUD.get("default_copy", {})
    return {"engine": "local-template",
            "copy": dc.get("fall" if confirmed else "false_alarm", "")}

@app.get("/healthz")
def healthz():
    return {"status": "ok", "model_ver": MODEL_VER, "engine": ENG,
            "teacher_loaded": TEACHER.exists(), "ts": int(time.time())}

@app.post("/v1/confirm")
async def confirm(ev: Request):
    e = await ev.json()
    mid = e.get("msg_id")
    if mid in SEEN:
        return {"dedup": True, "msg_id": mid}
    SEEN.add(mid)
    f = e.get("features", {})
    base = {"msg_id": mid, "device_id": e.get("device_id")}
    if TEACHER.exists():
        win = e.get("window_g")
        if win is None and e.get("raw_b64"):
            import base64
            q = np.frombuffer(base64.b64decode(e["raw_b64"]), dtype=np.int8).astype(np.float32)
            win = (q * CLOUD.get("quant_scale", 0.02)).tolist()
        if win and len(win) == 256:
            try:
                p = teacher_prob(win)
            except ImportError:
                return {**base, "confirmed": True, "teacher_prob": e.get("confidence", 0.0),
                        "engine": "teacher-ort-missing",
                        "reason": "onnxruntime未装,放行;装后真复核", "family_message": ""}
            thr = CLOUD.get("confirm_thresh", 0.7)
            return {**base, "confirmed": p >= thr, "teacher_prob": round(p, 4),
                    "engine": "teacher-v0",
                    "reason": "教师v0(训练量小,指标待eval_report)同步复核", "family_message": ""}
        return {**base, "confirmed": True, "teacher_prob": e.get("confidence", 0.0),
                "engine": "teacher-no-window",
                "reason": "事件未带256窗,无法教师复核,放行", "family_message": ""}
    if ENG == "llm":
        try:
            out = llm_confirm(f); eng = "llm"
        except Exception:
            out = {"confirmed": True, "prob": 1.0, "reason": "llm超时/解析失败,兜底照报", "family_message": ""}
            eng = "llm-fallback"
        return {**base, "confirmed": out["confirmed"], "teacher_prob": out["prob"],
                "engine": eng, "reason": out["reason"], "family_message": out["family_message"]}
    if ENG == "model":
        raise NotImplementedError("W5 教师模型接入")
    peak = f.get("peak_g", 0); valley = f.get("valley_g", 9); still = f.get("stillness_s", 0)
    hit = bool(peak > 2 and valley < 0.5 and still > 1.5)
    return {**base, "confirmed": hit, "teacher_prob": 0.9 if hit else 0.1,
            "engine": "stub", "reason": "规则化特征mock判据", "family_message": ""}

TEACHER = pathlib.Path(os.path.dirname(__file__)) / CLOUD.get("teacher_path", "models/teacher.onnx")
ORT = None
def teacher_prob(win_g):
    global ORT
    if ORT is None:
        import onnxruntime as ort
        ORT = ort.InferenceSession(str(TEACHER), providers=["CPUExecutionProvider"])
    x = np.asarray(win_g, dtype=np.float32).reshape(1, 256)
    name = ORT.get_inputs()[0].name
    return float(ORT.run(None, {name: x})[0].reshape(-1)[0])

@app.post("/v1/retrain")
async def retrain(body: Request):
    b = await body.json()
    return JSONResponse({"task_id": f"rt-{uuid.uuid4().hex[:8]}", "stage": "queued",
                         "user": b.get("user_id"),
                         "cascade": ["teacher_retrain", "distill", "gate", "repo", "ota"]},
                        status_code=202)
@app.get("/v1/model/{user_id}")
def model_dir(user_id: str):
    m = CLOUD.get("model", {})
    ver = m.get("version", MODEL_VER)
    return {"scope": "default" if user_id == "default" else "user",
            "version": ver, "url": f"/ota/models/{ver}/model_data.bin",
            "sha256": m.get("sha256", "pending"), "pth": m.get("pth", 0.7),
            "compat": {"min_fw": "1.2.0", "arch": "esp32s3", "preproc": "rs50-norm981-v1"}}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(CLOUD.get("inference_port", 9001)))

