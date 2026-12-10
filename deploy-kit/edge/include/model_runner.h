#ifndef MODEL_RUNNER_H
#define MODEL_RUNNER_H
/* 端侧模型包 API v1.0 (已冻结, 见团队接口契约v0.3 / params.yaml.edge_api)
 * 提供方: AI部署线 | 集成方: 单片机(固件)
 * 输入约定: win = 最近256点合成加速度(单位g, 50Hz, 按时间升序, 含触发点前2s)
 * 集成约定: 规则状态机触发后调用; 返回<0时按规则兜底报警 rule && (!valid || p>0.7) */
#include <stdint.h>

#define MODEL_WIN_LEN 256
#define MODEL_OK          0
#define MODEL_ERR_NO_MEM (-1)   /* tensor arena 分配失败 -> 上报后走规则兜底 */
#define MODEL_ERR_BAD_MODEL (-2)/* 模型文件损坏/校验失败 */
#define MODEL_ERR_BAD_VER   (-3)/* 与固件不兼容(见OTA compat.min_fw) */

int         model_init(void);              /* 上电调一次; 幂等 */
float       model_run(const int8_t win[MODEL_WIN_LEN]); /* 返回0..1; <0=失效 */
const char* model_version(void);           /* 如 "cnn-m2026r3", 填入event.model_ver */

/* 实现提示(固件同学): 单窗耗时预算200ms@240MHz(SIMD int8); 不要求在推理期间关闭采样 */
#endif
