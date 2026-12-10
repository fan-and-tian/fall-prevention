import json
A=[[1/5,7/10,1/10],[1/5,3/5,1/5],[1/10,1/10,4/5]]
B=[[1/2,1/5,1/10,1/10,1/10],[1/10,2/5,3/10,1/10,1/10],[1/10,1/10,1/10,2/5,3/10]]
pi=[1/3]*3
def fwd(o):
    al=[pi[i]*B[i][o[i0]-1] for i0 in [0] for i in range(3)]
    for t in range(1,len(o)):
        al=[sum(al[i]*A[i][j] for i in range(3))*B[j][o[t]-1] for j in range(3)]
    return sum(al)
# 典型序列: 模拟跌倒(平静->失重符号1->冲击符号5->静息) vs 日常(走动符号3-4波动)
cases={"fall_typical":[3,3,2,1,1,5,4,2,1,1],
       "fall_lateral":[3,2,2,1,5,5,3,2,1,1],
       "adl_walk":[3,4,3,4,3,4,3,4,3,4],
       "adl_sitdown":[3,3,4,4,3,3,2,2,3,3],
       "adl_run":[4,5,4,5,4,5,4,5,4,5]}
out={k:round(fwd(v),6) for k,v in cases.items()}
print(json.dumps({"model":"paper-init v0","obs_len":10,"inputs":cases,"expected_P":out},ensure_ascii=False,indent=1))
