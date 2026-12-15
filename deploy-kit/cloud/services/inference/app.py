"""云端AI服务(骨架可跑): 事件复核 /v1/confirm + 模型目录 /v1/model + 重训 /v1/retrain
当前 confirm 为 mock 判据(规则化特征), 真教师模型接入在W5 —— 但API/载荷/幂等结构即最终版。
运行: uvicorn app:app --port 8000   (或 docker)
"""
import time, uuid, os, json, re, pathlib
import requests
import numpy as np
from fastapi import FastAPI, Request, HTTPException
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
MODEL_VER = "cnn-m2026r1"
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
    txt = dc.get("fall" if confirmed else "false_alarm", "")
    return {"engine": "local-template",
            "title": ("疑似跌倒" if confirmed else "误报澄清")[:20],
            "time": time.strftime("%m-%d %H:%M")[:20],
            "place": str(b.get("location", ""))[:20],
            "status": ("待确认" if confirmed else "已澄清")[:20],
            "tip": txt[:20], "copy": txt}
    
@app.get("/healthz")
def healthz():
    return {"status": "ok", "model_ver": MODEL_VER, "engine": ENG,
            "teacher_loaded": TEACHER.exists(), "teacher_ready": TEACHER_READY,
            "ts": int(time.time())}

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
            if q.size != 256 * 6:
                return {**base, "confirmed": True, "teacher_prob": e.get("confidence", 0.0),
                        "engine": "teacher-raw-shape",
                        "reason": "raw非1536字节,放行", "family_message": ""}            
            qs = CLOUD.get("quant_scale", {})
            acc_s = qs.get("acc", 4 / 127) if isinstance(qs, dict) else qs
            gyr_s = qs.get("gyro", 500 / 127) if isinstance(qs, dict) else qs
            gyr_norm = CLOUD.get("teacher_input", {}).get("gyro_norm", 1.0)  # 系数待同学12-17, 占位1.0
            m = q.reshape(6, 256).T  # F6按通道分段(ax块256,...) → [256,6]
            m[:, :3] *= acc_s
            m[:, 3:] *= gyr_s * gyr_norm
            win = m.tolist()

        if win and len(win) == 256 and all(len(r) == 6 for r in win):
            acc_scale = float(CLOUD.get("teacher_input", {}).get("acc_scale", 9.81))
            gyr_scale = float(CLOUD.get("teacher_input", {}).get("gyro_scale", 1.0))
            win = [[r[0] * acc_scale, r[1] * acc_scale, r[2] * acc_scale,
                    r[3] * gyr_scale, r[4] * gyr_scale, r[5] * gyr_scale] for r in win]

            try:
                p = teacher_prob(win)
            except ImportError:
                return {**base, "confirmed": True, "teacher_prob": e.get("confidence", 0.0),
                        "engine": "teacher-ort-missing",
                        "reason": "onnxruntime未装,放行;装后真复核", "family_message": ""}
            except Exception as ex:
                return {**base, "confirmed": True, "teacher_prob": e.get("confidence", 0.0),
                        "engine": "teacher-error",
                        "reason": f"教师推理异常{type(ex).__name__},放行", "family_message": ""}
            thr = CLOUD.get("confirm_thresh", 0.7)

            return {**base, "confirmed": p >= thr, "teacher_prob": round(p, 4),
                    "engine": "teacher-v0",
                    "reason": f"教师v0同步复核,prob={round(p, 4)}", "family_message": ""}
        return {**base, "confirmed": True, "teacher_prob": e.get("confidence", 0.0),
                "engine": "teacher-no-window",
                "reason": "事件未带256x6窗,无法教师复核,放行", "family_message": ""}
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
    x = np.asarray(win_g, dtype=np.float32)
    if x.shape != (256, 6):
        raise ValueError("window_g must be 256x6")
    ti = CLOUD.get("teacher_input", {})
    if ti.get("normalize") == "per_channel":
        x = (x - np.asarray(ti["mean"], dtype=np.float32)) / np.asarray(ti["std"], dtype=np.float32)
    name = ORT.get_inputs()[0].name
    return float(ORT.run(None, {name: x.reshape(1, 256, 6)})[0].reshape(-1)[0])

TEACHER_READY = False
@app.on_event("startup")
def _warm_teacher():
    global TEACHER_READY, ORT
    if not TEACHER.exists():
        return
    try:
        import onnxruntime as ort
        ORT = ort.InferenceSession(str(TEACHER), providers=["CPUExecutionProvider"])
        TEACHER_READY = True
    except Exception:
        TEACHER_READY = False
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

_here = pathlib.Path(__file__).resolve().parents
PROFILE_DIR = pathlib.Path(os.environ.get(
    "FALL_PROFILE_DIR",
    _here[3] / "data" / "profiles" if len(_here) > 3 else "/cfg/profiles"))

PROFILE_TEMPLATE = {
    "name": "", "age": 0, "gender": "", "address": "",
    "emergency_contacts": [],          # [{"name":"","relation":"","phone":""}]
    "medical_notes": "", "mobility_notes": "", "device_id": "",
}

@app.get("/v1/profile/{user_id}")
def get_profile(user_id: str):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", user_id):
        raise HTTPException(400, "bad user_id")
    p = PROFILE_DIR / f"{user_id}.json"
    if not p.exists():
        return {**PROFILE_TEMPLATE, "user_id": user_id, "exists": False}
    return {**json.loads(p.read_text(encoding="utf-8")), "exists": True}

@app.put("/v1/profile/{user_id}")
async def put_profile(user_id: str, req: Request):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", user_id):
        raise HTTPException(400, "bad user_id")
    body = await req.json()
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    doc = {**PROFILE_TEMPLATE, **body, "user_id": user_id, "updated_at": int(time.time())}
    (PROFILE_DIR / f"{user_id}.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"ok": True, "user_id": user_id, "updated_at": doc["updated_at"]}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(CLOUD.get("inference_port", 9001)))

