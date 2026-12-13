# v2.3-skeleton DEMO（云端初效 + 双轨联调）

日期：2026-12-14（v0 首版 2026-12-13）
范围：云端 inference v2.3 五口 + MQTT 双轨链路 + fail-open + confirm 话题下发；端侧板子、公网云主机、OTA 不在本批。

## 启动顺序（本机 + docker）

0. broker：`docker start emqx`（未建过则 `docker run -d --name emqx -p 1883:1883 -p 18083:18083 emqx/emqx:5.8`）
1. 云（终端1，fall venv）：
   ```powershell
   cd C:\Users\13234\Desktop\反摔倒的项目
   # LLM 默认不接(v2.3); 如需启用 llm 分支再注入: $env:LLM_KEY = (Get-Content .env | Select-String '^LLM_KEY=').ToString().Split('=',2)[1]
   & "C:\Users\13234\venvs\fall\Scripts\python.exe" -m uvicorn --app-dir deploy-kit\cloud\services\inference app:app --host 0.0.0.0 --port 9001
   ```
2. bridge（终端2）：
   ```powershell
   cd C:\Users\13234\Desktop\反摔倒的项目
   $env:CONFIRM_URL="http://127.0.0.1:9001/v1/confirm"
   $env:MQTT_HOST="127.0.0.1"
   $env:MQTT_PREFIX="fall/v1"
   & "C:\Users\13234\venvs\fall\Scripts\python.exe" deploy-kit\scripts\bridge.py | Tee-Object -FilePath results\trace.log -Append -Encoding utf8
   ```
3. fake 设备（终端3，FAKE_DUAL=1 发双轨一对）：
   ```powershell
   cd C:\Users\13234\Desktop\反摔倒的项目
   $env:MQTT_HOST="127.0.0.1"
   $env:MQTT_PREFIX="fall/v1"
   $env:FAKE_DUAL="1"
   & "C:\Users\13234\venvs\fall\Scripts\python.exe" deploy-kit\scripts\fake_device.py
   ```

## 真 / mock 清单

真（已验证）：
- v2.3 五口齐：/healthz、POST /v1/confirm、POST /v1/copy、GET /v1/model/{user_id}、POST /v1/retrain(202+级联)；/openapi.json 可导契约
- 双轨（2026-12-14 实测）：confidence 0.6 走 confirm（教师位空期间 engine=stub 诚实 mock）；0.9 回 engine=edge-direct 不等云
- fail-open（2026-12-14 实测）：inference 停机期间低置信事件 3s 后 engine=fail-open、ConnectionError 照报不漏报
- confirm 话题下发（2026-12-14 实测）：订阅 fall/v1/+/confirm 收到 stub 与 edge-direct 各一条，结论有归宿
- copy 默认本地模板：engine=local-template，文案取 params default_copy（v2.3 LLM 默认关）
- 幂等：同 msg_id 重发回 dedup:true（12-13 实测，结构未变）
- llm 真复核历史实测（12-13：engine=llm、prob0.9、真 reason+family_message；v2.3 起默认不接，接口保留）
- 容器化 broker：docker emqx 常驻
- 教师 v0 推理链路曾接通（12-13）但判别退化（12 组探针恒 1/随尺度乱翻），副本已删，待同学 6 维重导

mock（本批不真）：
- 教师判别力 / 6 维 IO / quant_scale 反量化口径（等蒸馏同学）
- /v1/model 的 sha256=pending（学生 bin 未产出、模型仓库未接入）
- 设备 = fake_device.py 替身（S3 未烧录）；云 = 本机 + docker emqx（无公网云主机）
- /v1/retrain = 202 占位级联（teacher_retrain/distill 归同学，gate/repo/ota 归我，D3 接真）
- 端侧 D1 全项（HMM/学生量化/一致性/烧录）

## 验收对照

1. S3 编译烧录串口：mock（板子未到）
2. PC/C golden 一致：待 D1
3. compose 端口：9001 已对齐（compose 全栈未起，emqx 单容器真；gateway 位注释挂起）
4. 板 MQTT → 云 confirm trace：真链路、mock 设备；双轨/fail-open/话题下发已实测（results/trace.log）
5. tag + DEMO.md：本文件；git 封版 tag 待执行

## 红线

- LLM 不进实时判定主链路（v2.3 默认 enabled:false）；超时/故障照报不漏报
- 教师只把关低置信且 3s 必须放行；判定权在端侧
- params.yaml 为唯一参数真源；secrets 只走 .env / 环境变量，不进仓库不进镜像