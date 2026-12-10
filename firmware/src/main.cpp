/* M0/M3 骨架: M5StickC Plus2 (ESP32) —— 100Hz采集 -> 滑窗 -> HMM -> 本地报警
 * 编译: VSCode + PlatformIO (env: m5stick-c)。采集模式输出CSV, 供 edge-ai 训练用。
 * 注意: M5Unified 的 getAccel 单位为 g, 与论文 asvm 定义一致。 */
#include <M5Unified.h>
#include <math.h>
#include "hmm_engine.h"
#include "fall_model.h"          /* 由 edge-ai/python/hmm_to_c.py 生成 */

#define WIN_LEN   50             /* 0.5s @100Hz, 论文设定 */
#define N_UNITS   10             /* 观测序列长度, 论文设定 */
static const float BOUNDS[N_UNITS - 1] = {0.4f, 0.7f, 1.0f, 2.0f}; /* 论文式(2) */
#define ALARM_HITS 3             /* 连续3窗超阈值才报, 降误报(市场化要求) */

static float win[WIN_LEN];       /* 环形缓冲 */
static uint8_t obs[N_UNITS];
static int wpos = 0, filled = 0, hits = 0;
static bool alarm_mode = true;   /* false=纯采集CSV模式(给训练攒数据) */

static void csv_print(float ax, float ay, float az, float asvm) {
    Serial.printf("%lu,%.4f,%.4f,%.4f,%.4f\n", millis(), ax, ay, az, asvm);
}

static void trigger_alarm(void) {
    M5.Speaker.tone(2400, 300);            /* 本地蜂鸣 */
    /* TODO(M4): MQTT publish -> fd/{pk}/{devid}/event  见 cloud/mqtt_protocol.md */
}

void setup(void) {
    M5.begin();
    Serial.begin(115200);
    M5.Power.setCharge(false);             /* 省电, 演示可注释 */
}

void loop(void) {
    static uint32_t t_last = 0;
    uint32_t now = micros();
    if (now - t_last < 10000u) return;     /* 100Hz 软定时; M2改GPT定时器中断 */
    t_last = now;

    float ax, ay, az;
    M5.Imu.getAccel(&ax, &ay, &az);
    float asvm = sqrtf(ax * ax + ay * ay + az * az);
    csv_print(ax, ay, az, asvm);           /* 采集期保留, 量产关掉 */

    win[wpos] = asvm;
    wpos = (wpos + 1) % WIN_LEN;
    if (filled < WIN_LEN) { filled++; return; }

    if (!alarm_mode) return;
    /* 按环序线性化窗口(等价于滑窗步长=采样周期=0.01s, 论文设定) */
    static float lin[WIN_LEN];
    for (int i = 0; i < WIN_LEN; i++) lin[i] = win[(wpos + i) % WIN_LEN];

    hmm_extract_symbols(lin, WIN_LEN, N_UNITS, BOUNDS, N_UNITS - 1, obs);
    float p = hmm_forward_prob(&g_fall_model, obs, N_UNITS);

    if (p >= g_fall_model.pth) { if (++hits >= ALARM_HITS) { hits = 0; trigger_alarm(); } }
    else if (hits > 0) hits--;
}
