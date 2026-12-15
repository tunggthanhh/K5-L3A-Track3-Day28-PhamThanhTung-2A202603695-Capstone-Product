"""CP3 · Quy lỗi: gắn nhãn mỗi lượt trượt cho phần hỏng ĐẦU TIÊN (Video L3).

Bộ nhãn và thứ tự xét: docs/FAILURE_TAXONOMY.md.
"""
from __future__ import annotations

import re
from collections import Counter
from datetime import datetime

from logix.world import DATE_PATTERN

LABELS = ("CHECKER", "SENSE", "CONTRACT", "KNOW", "DECIDE", "ACT")


def normalize_date(value) -> str | None:
    """Đưa ngày về ISO nếu đọc được ở một trong các dạng yyyy-mm-dd, dd/mm/yyyy, dd-mm-yyyy."""
    if not isinstance(value,str): return None
    for f in ("%Y-%m-%d","%d/%m/%Y","%d-%m-%Y"):
        try:return datetime.strptime(value,f).date().isoformat()
        except ValueError: pass
    return None


def tag_failure(trace: dict) -> str | None:
    """Trả nhãn lỗi của một lượt chạy, hoặc None nếu lượt đạt."""
    if trace.get("label") in LABELS: return trace["label"]
    c=trace.get("checker",{}); err=trace.get("error") or {}
    if c.get("read_from")!="state" and c.get("pass")!=c.get("state_pass"): return "CHECKER"
    if err.get("type")=="ValueError" or "isoformat" in err.get("message",""): return "CONTRACT"
    if c.get("pass"): return None
    g=trace.get("gold",{}); slots=g.get("slots",{}); st=trace.get("steps",{}); v=st.get("voice",trace.get("voice") or {}); r=st.get("receipt",trace.get("receipt") or {})
    if r.get("delivered_date") is not None and not re.fullmatch(DATE_PATTERN, str(r.get("delivered_date"))): return "CONTRACT"
    if v.get("order_id")!=slots.get("voice_order_id") or r.get("order_id")!=slots.get("receipt_order_id") or normalize_date(r.get("delivered_date"))!=slots.get("delivered_date"): return "SENSE"
    if r.get("delivered_date") is not None and normalize_date(r.get("delivered_date")) is None:return "CONTRACT"
    k=st.get("knowledge",trace.get("knowledge") or {}); m=st.get("memory",trace.get("memory") or {})
    if k.get("policy_id")!=g.get("policy_id") or (g.get("outcome")!="ASK_BACK" and m.get("prior_comp")!=g.get("prior_comp")): return "KNOW"
    d=st.get("decision",trace.get("decision") or {})
    if d.get("outcome")!=g.get("outcome") or d.get("amount")!=g.get("amount"): return "DECIDE"
    return "ACT"


def failure_table(traces: list[dict]) -> dict[str, int]:
    """Đếm số lượt trượt theo nhãn. Có đủ 6 khoá trong LABELS (khoá không có lỗi = 0)."""
    c=Counter(x for t in traces if (x:=tag_failure(t))); return {k:c.get(k,0) for k in LABELS}


def first_fix(table: dict[str, int], fix_cost: dict[str, float]) -> str | None:
    """Chọn nhãn nên sửa trước: lớn nhất theo count / fix_cost; hoà thì theo tên A→Z.

    Bỏ qua nhãn có count = 0. Không còn lỗi -> None.
    """
    xs=[(n/fix_cost.get(k,1),k) for k,n in table.items() if n]; return max(xs,key=lambda x:(x[0],-ord(x[1][0])))[1] if xs else None


def failures_by_kind(traces: list[dict]) -> dict[str, dict[str, int]]:
    """Bảng chéo kind (normal/missing/poison) × nhãn, chỉ đếm lượt trượt."""
    out={}
    for t in traces:
        lab=tag_failure(t)
        if lab:
            row=out.setdefault(t.get("kind"),{})
            row[lab]=row.get(lab,0)+1
    return out
