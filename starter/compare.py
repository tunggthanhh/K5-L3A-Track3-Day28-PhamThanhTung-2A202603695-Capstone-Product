"""CP4 · So có cặp trước và sau khi sửa, trên CÙNG manifest (Video L3, N20, N23)."""
from __future__ import annotations

from math import comb


def paired_table(before: dict[str, bool], after: dict[str, bool]) -> dict[str, int]:
    """Bảng 2×2 theo case (pass^k). Chỉ xét case có ở cả hai bên.

    Khoá: both_pass, both_fail, fixed (trượt -> đạt), broken (đạt -> trượt).
    """
    ks=set(before)&set(after); return {"both_pass":sum(before[k] and after[k] for k in ks),"both_fail":sum(not before[k] and not after[k] for k in ks),"fixed":sum(not before[k] and after[k] for k in ks),"broken":sum(before[k] and not after[k] for k in ks)}


def mcnemar_exact_p(fixed: int, broken: int) -> float:
    """p-value hai phía của kiểm định McNemar chính xác (nhị thức, p = 0,5). Không có cặp lệch -> 1.0."""
    n=fixed+broken
    if n==0:return 1.0
    return min(1.0,2*sum(comb(n,i) for i in range(0,min(fixed,broken)+1))/(2**n))


def same_manifest(sha_before: str, sha_after: str, frozen_sha: str) -> bool:
    """Luật "không dời cột gôn": cả hai lần chạy dùng đúng manifest đã đóng băng."""
    return sha_before.strip()==sha_after.strip()==frozen_sha.strip()


def compare_runs(before: dict, after: dict, sha_before: str, sha_after: str, frozen_sha: str) -> dict:
    """before/after: kết quả summarize_runs. Trả bảng so sánh cho results/cp4_compare.json."""
    p=paired_table(before["case_pass_hat_k"],after["case_pass_hat_k"]); return {"same_manifest":same_manifest(sha_before,sha_after,frozen_sha),"paired":p,"mcnemar_p":mcnemar_exact_p(p["fixed"],p["broken"]),"delta_pass_hat_k":after["pass_hat_k"]-before["pass_hat_k"],"regressed_cases":sorted(k for k,v in before["case_pass_hat_k"].items() if v and not after["case_pass_hat_k"].get(k,False))}
