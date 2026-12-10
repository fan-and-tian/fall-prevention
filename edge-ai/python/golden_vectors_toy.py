import json
# --- 玩具模型: 概率全用2进制可精确表示的数, 用于 C(端侧) vs Python(训练侧) 逐位一致性回归 ---
# 蒸馏/训练同学换模型后, 重新生成本文件即可; 阈值容差 1e-6
pi=[0.5,0.25,0.25]
A=[[0.5,0.25,0.25],[0.25,0.5,0.25],[0.25,0.25,0.5]]
B=[[0.5,0.25,0.125,0.0625,0.0625],
   [0.25,0.25,0.25,0.125,0.125],
   [0.125,0.125,0.25,0.25,0.25]]
def fwd(o):
    al=[pi[i]*B[i][o[0]-1] for i in range(3)]
    for t in range(1,len(o)):
        al=[sum(al[i]*A[i][j] for i in range(3))*B[j][o[t]-1] for j in range(3)]
    return sum(al)
cases={"rise_then_peak":[1,2,3,4,5,5,4,3,2,1],
       "flat_low":[1,1,1,1,1,1,1,1,1,1],
       "zigzag":[5,1,5,1,5,1,5,1,5,1]}
print(json.dumps({"model":"toy-dyadic","note":"C端回归容差1e-6; 论文init参数未训练时P~0属正常, 训练后才有判别力","inputs":cases,"expected_P":{k:fwd(v) for k,v in cases.items()}},ensure_ascii=False,indent=1))
