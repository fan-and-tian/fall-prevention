#ifndef HMM_ENGINE_H
#define HMM_ENGINE_H
/* 论文《基于隐马尔可夫模型的老年人跌倒行为检测方法研究》端侧推理引擎 (纯C99, 无动态内存) */
#include <stdint.h>

#define HMM_MAX_STATES 8
#define HMM_MAX_OBS    8

typedef struct {
    int   n_states;                          /* M, 论文取3: 平衡/失重/跌倒 */
    int   n_obs;                             /* N, 论文取5: 符号取值1..N */
    float pi[HMM_MAX_STATES];                /* 初始状态分布 */
    float A[HMM_MAX_STATES][HMM_MAX_STATES]; /* 状态转移 */
    float B[HMM_MAX_STATES][HMM_MAX_OBS];    /* 观测概率 */
    float pth;                               /* 跌倒判定阈值, 论文0.514 */
} hmm_model_t;

/* 由50个asvm样本(单位g)提取10个观测符号(1..5)。
 * bounds: 升序分界点数组(论文{0.4,0.7,1.0,2.0}), n_bounds = 分界点数(N-1) */
void hmm_extract_symbols(const float *asvm_g, int len, int n_units,
                         const float *bounds, int n_bounds, uint8_t *out);

/* 前向算法(带缩放, 避免下溢): 返回 P(O|lambda) */
float hmm_forward_prob(const hmm_model_t *m, const uint8_t *obs, int len);

#endif
