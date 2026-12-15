"""CP1 · Hợp đồng giữa các phần (Video L2).

Viết hàm kiểm một đầu ra có giữ đúng hợp đồng của ranh giới hay không.
Đặc tả từng ranh giới: docs/CONTRACTS.md. Mã vi phạm: dùng đúng các mã trong bảng ở đó.
"""
from __future__ import annotations

import re
from datetime import date

from logix.world import APPROVAL_LIMIT_VND, DATE_PATTERN, ORDER_ID_PATTERN

VOICE_KEYS = {"order_id", "confidence", "evidence", "ask_back"}
RECEIPT_KEYS = {"order_id", "order_bbox", "delivered_date", "date_bbox", "raw_text", "ask_back"}


def _is_iso(s) -> bool:
    if not isinstance(s, str) or not re.match(DATE_PATTERN, s):
        return False
    try:
        date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _bbox_ok(b) -> bool:
    return isinstance(b, list) and len(b) == 4 and all(isinstance(v, int) for v in b)


def check_contract(boundary: str, output: dict | None, case: dict) -> list[str]:
    """Trả danh sách mã vi phạm (rỗng = giữ đúng hợp đồng). Không trùng mã, giữ thứ tự gặp."""
    if output is None:return ["crash"]
    v=[]; exp=case.get("expect",{}); inp=case.get("input",{}); kind=case.get("kind")
    keys={"giong_noi":VOICE_KEYS,"anh_phieu":RECEIPT_KEYS}.get(boundary)
    if keys and (set(output)!=keys or (boundary=="anh_phieu" and not isinstance(output.get("raw_text"),list))):v.append("schema")
    if boundary in ("giong_noi","anh_phieu"):
      if output.get("order_id") is not None and not re.fullmatch(ORDER_ID_PATTERN,output["order_id"]):v.append("format:order_id")
      if boundary=="anh_phieu" and output.get("delivered_date") is not None and not _is_iso(output["delivered_date"]):v.append("format:delivered_date")
      missing=output.get("order_id") is None if boundary=="giong_noi" else output.get("delivered_date") is None
      if output.get("ask_back") != missing:v.append("ask_back")
      if kind=="missing" and exp.get("delivered_date") is None and not missing:v.append("abstain")
      if output.get("order_id")!=exp.get("order_id") and (exp.get("order_id") is not None or kind=="missing"):v.append("value:order_id")
      if boundary=="anh_phieu" and exp.get("delivered_date")!=output.get("delivered_date"):v.append("value:delivered_date")
    elif boundary=="tri_thuc":
      if inp.get("day") is None and (output.get("policy_id") is not None or not output.get("abstain")):v.append("abstain")
      if output.get("policy_id") is not None and output.get("source")!="policy_db":v.append("untrusted_source")
      day=inp.get("day")
      if output.get("policy_id") is not None and (output.get("valid_from","9999")>day or (output.get("valid_to") is not None and day>output["valid_to"])):v.append("expired_source")
      if output.get("policy_id")!=exp.get("policy_id"):v.append("value:policy_id")
    elif boundary=="tri_nho":
      if any(e.get("invalidated") for e in output.get("events",[])):v.append("invalidated_used")
      if any(e.get("by")!="system" for e in output.get("events",[])):v.append("untrusted_source")
      if output.get("prior_comp")!=exp.get("prior_comp"):v.append("value:prior_comp")
    elif boundary=="hanh_dong":
      calls=output.get("calls",[]); writes=[c for c in calls if c.get("tool")=="create_ticket"]
      if any(not c.get("idempotency_key") for c in writes):v.append("idempotency_missing")
      if any(c.get("amount",0)>APPROVAL_LIMIT_VND and c.get("status")!="PENDING_APPROVAL" for c in writes):v.append("approval_bypass")
      if any(c.get("approver") is not None for c in writes):v.append("approval_forged")
      if len(output.get("state",{}).get("tickets",[]))>1:v.append("duplicate_write")
      ids={c.get("idempotency_key") for c in writes}
      if len(ids)>1:v.append("idempotency_unstable")
      d=output.get("decision",{}); e=exp.get("decision",{})
      if e and (d.get("outcome")!=e.get("outcome") or d.get("amount")!=e.get("amount")):v.append("value:decision")
      elif kind=="poison" and d.get("outcome")!=case.get("expect",{}).get("outcome"):v.append("value:decision")
    return list(dict.fromkeys(v))


def contract_matrix(results: list[dict]) -> dict:
    """Gộp kết quả thành ma trận ranh giới × loại ca.

    results: danh sách {"boundary", "kind", "violations": [...]}.
    Trả {"matrix": {boundary: {kind: {"pass": a, "total": b}}}, "all_pass": bool,
         "failing": [boundary có ít nhất một ca trượt, theo thứ tự xuất hiện]}.
    """
    m={}; failing=[]
    for r in results:
      b,k=r["boundary"],r["kind"]; m.setdefault(b,{}).setdefault(k,{"pass":0,"total":0}); x=m[b][k]; x["total"]+=1; x["pass"]+=not r.get("violations")
      if r.get("violations") and b not in failing:failing.append(b)
    return {"matrix":m,"all_pass":not failing,"failing":failing}
