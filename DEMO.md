# v0-skeleton DEMO（云端初步 AI 部署）

日期：2026-12-13
范围：云端服务框架 + MQTT 串联 trace；端侧板子与公网云主机不在本批。

## 启动顺序（本机 + docker）

0. broker：`docker run -d --name emqx -p 1883:1883 -p 18083:18083 emqx/emqx:5.8`（已建过则 `docker start emqx`）
1. 云（终端1）：
   ```powershell
   cd C:\Users\13234\Desktop\反摔倒的项目
   $env:LLM_KEY = (Get-Content .env | Select-String '^LLM_KEY=').ToString().Split('=',2)[1]
   & "C:\Users\13234\venvs\fall\Scripts\python.exe" -m uvicorn --app-dir deploy-kit\cloud\services\inference app:app --host 127.0.0.1 --port 8001
   ```
2. bridge（终端2）：
   ```powershell
   cd C:\Users\13234\Desktop\反摔倒的项目
   $env:CONFIRM_URL="http://127.0.0.1:8001/v1/confirm"
   $env:MQTT_HOST="127.0.0.1"
   $env:MQTT_PREFIX="fall/v1"
   & "C:\Users\13234\venvs\fall\Scripts\python.exe" deploy-kit\scripts\bridge.py | Tee-Object -FilePath results\trace.log
   ```
3. fake 设备（终端3）：
   ```powershell
   cd C:\Users\13234\Desktop\反摔倒的项目
   $env:MQTT_HOST="127.0.0.1"
   $env:MQTT_PREFIX="fall/v1"
   & "C:\Users\13234\venvs\fall\Scripts\python.exe" deploy-kit\scripts\fake_device.py
   ```

## 真 / mock 清单

真（已验证）：
- 云端四路由：/healthz、/docs、/v1/model/{user_id}、/v1/retrain、POST /v1/confirm 均 200
- MQTT 端到端 trace：fake publish → emqx → bridge → /v1/confirm → 回包，同 msg_id 对齐（results/trace.log）
- 超时/故障兜底：engine=llm-fallback 时 confirmed=true，宁可误报不漏报
- llm 档真复核：engine=llm、teacher_prob=0.9、reason 为真判据、family_message 非空（2026-12-13 三条实测）
- 幂等：同 msg_id 重发回 dedup:true（2026-12-13 实测）
- 容器化 broker：docker emqx 常驻

mock（本批不真，硬件/资源未到位）：
- 设备 = fake_device.py 替身（S3 未烧录）
- 云 = 本机 + docker emqx（无公网云主机/实验室服务器）
- /v1/retrain = 占位回 queued（D3 接真重训）
- /v1/model 的 sha256 = TBD（模型仓库未接入）

## 验收对照（v0-skeleton 五条）

1. S3 编译烧录串口：mock（板子未到）
2. PC/C golden 一致：待 D1（HMM 训练+导出+回归）
3. compose 三口：真（emqx + inference 本机起；compose 全栈待云主机）
4. 板 MQTT → 云 confirm trace：真链路、mock 设备（fake 替代）
5. tag + DEMO.md：本文件 + tag v0-skeleton

## 红线

- LLM 不进实时判定主链路；超时/故障照报不漏报
- params.yaml 为唯一参数真源；secrets 只走 .env / 环境变量，不进仓库不进镜像