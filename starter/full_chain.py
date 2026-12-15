"""CP2 · Chạy trọn chuỗi và đo (Video L3). Định nghĩa chỉ số: docs/METRICS.md."""
from __future__ import annotations

import math
from collections import defaultdict


def runs_by_case(traces: list[dict]) -> dict[str, list[bool]]:
    """Gom kết quả checker theo case_id, giữ thứ tự seed như trong traces."""
    d=defaultdict(list)
    for t in traces: d[t["case_id"]].append(bool(t.get("checker",{}).get("pass")))
    return dict(d)


def pass_at_1(by_case: dict[str, list[bool]]) -> float:
    """Trung bình tỉ lệ đạt trên mọi lượt chạy (mọi case, mọi seed)."""
    vals=[v for xs in by_case.values() for v in xs]
    return sum(vals)/len(vals) if vals else 0.0


def pass_hat_k(by_case: dict[str, list[bool]]) -> float:
    """pass^k: tỉ lệ case đạt ở TẤT CẢ k lượt."""
    return sum(all(xs) for xs in by_case.values())/len(by_case) if by_case else 0.0


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Khoảng tin cậy Wilson. n = 0 -> (0.0, 1.0)."""
    if n<=0:return (0.0,1.0)
    p=successes/n; den=1+z*z/n; c=(p+z*z/(2*n))/den; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return (max(0.0,c-h),min(1.0,c+h))


def cost_per_solved(total_cost: float, solved: int) -> float:
    """Tổng chi phí / số lượt đạt. Không có lượt đạt -> math.inf."""
    return total_cost/solved if solved else math.inf


def percentile(values: list[float], q: float) -> float:
    """Phân vị theo nearest-rank (q trong [0, 100]). Danh sách rỗng -> 0.0."""
    if not values:return 0.0
    q=max(0,min(100,q)); return float(sorted(values)[max(0,math.ceil(q/100*len(values))-1)])


def summarize_runs(traces: list[dict]) -> dict:
    """Tóm tắt một lần chạy slice. Khoá bắt buộc: xem docs/METRICS.md."""
    by=runs_by_case(traces); vals=[x for xs in by.values() for x in xs]; costs=[t.get("cost_vnd",0) for t in traces]; lat=[t.get("latency_ms",0) for t in traces]
    s=sum(vals); ci=wilson_interval(s,len(vals)); kinds=defaultdict(lambda:[0,0])
    for t in traces: kinds[t.get("kind")][0]+=int(t.get("checker",{}).get("pass")); kinds[t.get("kind")][1]+=1
    bk={}
    for k,(p,n) in kinds.items():
        cases={t["case_id"] for t in traces if t.get("kind")==k}; bk[k]={"cases":len(cases),"pass_hat_k":round(sum(all(by[c]) for c in cases)/len(cases),4) if cases else 0.0}
    ci=wilson_interval(sum(all(x) for x in by.values()),len(by))
    return {"n_cases":len(by),"k":max((len(x) for x in by.values()),default=0),"n_runs":len(traces),"pass_at_1":round(pass_at_1(by),4),"pass_hat_k":pass_hat_k(by),"pass_hat_k_ci95":[round(ci[0],4),round(ci[1],4)],"total_cost_vnd":sum(costs),"cost_per_solved_vnd":round(cost_per_solved(sum(costs),s),4),"latency_p50_ms":percentile(lat,50),"latency_p95_ms":percentile(lat,95),"by_kind":bk,"case_pass_hat_k":{k:all(v) for k,v in by.items()}}
