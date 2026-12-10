#include "hmm_engine.h"
#include <string.h>

static float unit_mean(const float *p, int n) {
    float s = 0.0f;
    for (int i = 0; i < n; i++) s += p[i];
    return s / (float)n;
}

void hmm_extract_symbols(const float *asvm_g, int len, int n_units,
                         const float *bounds, int n_bounds, uint8_t *out) {
    int unit = len / n_units;
    for (int u = 0; u < n_units; u++) {
        float o = unit_mean(asvm_g + u * unit, unit);
        int sym = 1;                       /* 最低区间 */
        for (int b = 0; b < n_bounds; b++) /* 升序分界 */
            if (o > bounds[b]) sym = b + 2;
        out[u] = (uint8_t)sym;
    }
}

/* Forward with scaling, 论文式(6)-(8); obs符号按1基索引转换为0基 */
float hmm_forward_prob(const hmm_model_t *m, const uint8_t *obs, int len) {
    const int M = m->n_states, N = m->n_obs;
    float alpha[HMM_MAX_STATES], prev[HMM_MAX_STATES];
    float scale_acc = 1.0f;

    for (int i = 0; i < M; i++) {
        prev[i] = m->pi[i] * m->B[i][obs[0] - 1];
        if (prev[i] <= 0.0f) prev[i] = 1e-12f;   /* 下限保护 */
    }
    for (int t = 1; t < len; t++) {
        float s = 0.0f;
        for (int j = 0; j < M; j++) {
            float acc = 0.0f;
            for (int i = 0; i < M; i++) acc += prev[i] * m->A[i][j];
            alpha[j] = acc * m->B[j][obs[t] - 1];
            if (alpha[j] <= 0.0f) alpha[j] = 1e-12f;
            s += alpha[j];
        }
        for (int j = 0; j < M; j++) prev[j] = alpha[j] / s; /* 缩放 */
        scale_acc *= s;
    }
    float p = 0.0f;
    for (int i = 0; i < M; i++) p += prev[i];
    return p * scale_acc;
}
