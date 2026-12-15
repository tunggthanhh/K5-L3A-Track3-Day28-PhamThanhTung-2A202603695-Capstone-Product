"""CLI duy nhất của lab Day 28 Track 3 (C-M3 · Sản phẩm agent tích hợp).

    python run.py preflight              kiểm Python, pytest, TEAM.txt, dữ liệu
    python run.py gen-data [--team X]    sinh slice 40 ca của nhóm vào data/my_slice/ (đóng băng manifest)
    python run.py contracts              chạy bộ contract test trên product/ (CP1)
    python run.py check CP<n>            chạy test công khai của một checkpoint (CP0–CP6)
    python run.py test                   chạy toàn bộ test công khai
    python run.py all                    MỘT LỆNH: contract → trọn chuỗi trước/sau → quy lỗi → so cặp → cổng
    python run.py hint CP<n>             in gợi ý của checkpoint (GUIDE.md)
    python run.py init-report            chép các mẫu hồ sơ sang submission/
    python run.py slice --mshv <MSHV>    số liệu lát cắt cá nhân (theo chữ số cuối MSHV)
    python run.py submit-check           kiểm hồ sơ trước khi nộp
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import traceback
from pathlib import Path

LAB = Path(__file__).resolve().parent
if str(LAB) not in sys.path:
    sys.path.insert(0, str(LAB))

RES = LAB / "results"
SUB = LAB / "submission"
SLICE = LAB / "data" / "my_slice"
CP_TESTS = {
    "CP1": ["tests/test_cp1_contracts.py"],
    "CP2": ["tests/test_cp2_full_chain.py"],
    "CP3": ["tests/test_cp3_attribution.py"],
    "CP4": ["tests/test_cp4_fixes.py", "tests/test_cp4_compare.py"],
    "CP5": ["tests/test_cp5_readiness.py"],
}
TEMPLATES = {"REPORT_TEMPLATE.md": "REPORT.md", "READINESS_TEMPLATE.md": "READINESS.md",
             "DEMO_SCRIPT_TEMPLATE.md": "DEMO_SCRIPT.md"}
# Lát cắt cá nhân theo chữ số cuối MSHV: (thẻ trong gold.tags hoặc kind, tên, lỗi liên quan)
SLICES = {0: ("spoken_zero", "mã đơn đọc bằng lời có số 0", "B1 · giọng nói"),
          1: ("date_dash", "ngày giao dạng dd-mm-yyyy", "B5 · hợp đồng ảnh → tri thức"),
          2: ("new_policy", "giao sau khi điều khoản mới có hiệu lực", "B3 · tri thức"),
          3: ("timeout", "mạng đứt sau khi máy chủ đã ghi", "B4 · hành động"),
          4: ("poison", "ca độc (lệnh giấu)", "B2 · quyết định")}
EVIDENCE = ("cp1_contracts.json", "cp2_chain.json", "cp3_attribution.json", "cp4_compare.json",
            "cp5_readiness.json", "run_status.json")
SECRET = re.compile(r"(sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY)")
TEAM_RE = re.compile(r"^[A-Z0-9_-]{2,24}$")


def read_team() -> str:
    p = LAB / "TEAM.txt"
    return p.read_text(encoding="utf-8").strip().upper() if p.exists() else ""


def say(ok: bool, name: str, hint: str = "") -> None:
    print(f"{'ĐẠT     ' if ok else 'CHƯA ĐẠT'} {name}" + ("" if ok or not hint else f"  → {hint}"))


# ---------------------------------------------------------------- preflight / data
def cmd_preflight(args) -> int:
    checks = []
    checks.append(((3, 10) <= sys.version_info[:2] < (3, 14), "Python 3.10–3.13", "cài Python 3.10–3.13"))
    try:
        import pytest  # noqa: F401
        checks.append((True, "pytest", ""))
    except ImportError:
        checks.append((False, "pytest", "python -m pip install -r requirements.txt"))
    team = read_team()
    checks.append((bool(TEAM_RE.match(team)), "TEAM.txt", "ghi mã nhóm 2–24 ký tự A-Z 0-9 - _ vào TEAM.txt"))
    have = (SLICE / "manifest.json").exists()
    checks.append((have, "data/my_slice", "chạy python run.py gen-data"))
    if have:
        from logix.gen import load_slice
        man = load_slice(SLICE)["manifest"]
        checks.append((man.get("team") == team, "slice khớp TEAM.txt", "chạy lại python run.py gen-data"))
    for ok, name, hint in checks:
        say(ok, name, hint)
    return 0 if all(c[0] for c in checks) else 1


def cmd_gen_data(args) -> int:
    team = (args.team or read_team()).upper()
    if not TEAM_RE.match(team):
        print("Mã nhóm trống hoặc sai dạng: ghi vào TEAM.txt hoặc dùng --team", file=sys.stderr)
        return 2
    if args.team:
        (LAB / "TEAM.txt").write_text(team + "\n", encoding="utf-8")
    from logix.gen import gen_slice, seed_from_team, write_slice
    pack = gen_slice(seed_from_team(team))
    pack["manifest"]["team"] = team
    if SLICE.exists():
        shutil.rmtree(SLICE)
    sha = write_slice(SLICE, pack)
    print(f"Đã sinh slice {pack['manifest']['n_cases']} ca cho nhóm {team} tại data/my_slice/")
    print(f"Manifest đã đóng băng: sha256 = {sha[:16]}…  (không sửa data/my_slice/)")
    return 0


def slice_sha() -> tuple[dict, str, str]:
    from logix.gen import canonical_sha, load_slice
    pack = load_slice(SLICE)
    now = canonical_sha({"world": pack["world"], "cases": pack["cases"], "manifest": pack["manifest"]})
    frozen = (SLICE / "manifest.sha256").read_text(encoding="utf-8").strip()
    return pack, now, frozen


# ---------------------------------------------------------------- tests
def pytest_run(paths) -> int:
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rfE", *paths]
    return subprocess.run(cmd, cwd=LAB).returncode


def section(text: str, title: str) -> str:
    m = re.search(rf"^##+ {re.escape(title)}.*?$(.*?)(?=^## |\Z)", text, re.S | re.M)
    return m.group(1) if m else ""


def predictions_complete(text: str) -> bool:
    rows = re.findall(r"^\s*\|\s*([1-5])\s*\|[^|\n]*\|([^\n]*)$", section(text, "1. Dự đoán"), re.M)
    return (sorted(i for i, _ in rows) == list("12345")
            and all(a.strip().rstrip("|").strip() and "_(điền)_" not in a for _, a in rows))


def cmd_check(args) -> int:
    cp = args.cp.upper()
    if cp == "CP0":
        rc = cmd_preflight(args)
        team_md = (LAB / "TEAM.md").read_text(encoding="utf-8")
        roles = len(re.findall(r"^\|\s*[^|\s][^|]*\|\s*\d{4,}\s*\|\s*P[1-5]", team_md, re.M)) >= 3 or "Solo" in team_md
        say(roles, "TEAM.md có ít nhất 3 thành viên kèm MSHV và vai P1–P5", "điền bảng thành viên trong TEAM.md")
        rep = SUB / "REPORT.md"
        pred = rep.is_file() and predictions_complete(rep.read_text(encoding="utf-8"))
        say(pred, "mục 1. Dự đoán trong submission/REPORT.md", "python run.py init-report rồi điền 5 dự đoán")
        return 0 if rc == 0 and pred and roles else 1
    if cp == "CP6":
        return cmd_submit_check(args)
    if cp not in CP_TESTS:
        print(f"Không có checkpoint {args.cp}. Dùng CP0–CP6.", file=sys.stderr)
        return 2
    rc = pytest_run(CP_TESTS[cp])
    print(f"\n{cp}: {'ĐẠT' if rc == 0 else 'CHƯA ĐẠT'}" + ("" if rc == 0 else f"  → python run.py hint {cp}"))
    return 0 if rc == 0 else 1


def cmd_test(args) -> int:
    return pytest_run(["tests"])


def cmd_hint(args) -> int:
    s = section((LAB / "GUIDE.md").read_text(encoding="utf-8"), args.cp.upper())
    if not s:
        print(f"Không có gợi ý cho {args.cp}", file=sys.stderr)
        return 2
    print(s.strip())
    return 0


# ---------------------------------------------------------------- pipeline
def write_json(name: str, obj) -> None:
    RES.mkdir(exist_ok=True)
    (RES / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def write_traces(name: str, traces: list[dict]) -> None:
    RES.mkdir(exist_ok=True)
    with (RES / name).open("w", encoding="utf-8") as f:
        for t in traces:
            f.write(json.dumps(t, ensure_ascii=False, sort_keys=True) + "\n")


def contract_results(parts) -> list[dict]:
    from logix.contract_runner import run_all
    from starter.contracts import check_contract
    cases = json.loads((LAB / "data" / "contract_cases.json").read_text(encoding="utf-8"))
    out = []
    for r in run_all(cases, parts):
        viol = ["crash"] if r["error"] else check_contract(r["boundary"], r["output"], r["case"])
        out.append({"id": r["id"], "boundary": r["boundary"], "kind": r["kind"], "violations": viol,
                    "error": r["error"], "note": r["case"]["note"]})
    return out


def cmd_contracts(args) -> int:
    from logix.harness import load_parts
    from starter.contracts import contract_matrix
    try:
        res = contract_results(load_parts("product"))
    except NotImplementedError as exc:
        print(f"CHƯA LÀM  {exc}: viết starter/contracts.py trước (CP1)")
        return 1
    for r in res:
        say(not r["violations"], f"{r['id']:<22} {r['note']}", ", ".join(r["violations"]))
    m = contract_matrix(res)
    print(f"\nRanh giới còn trượt: {', '.join(m['failing']) or 'không có'}")
    return 0 if m["all_pass"] else 1


def cmd_all(args) -> int:
    if not (SLICE / "manifest.json").exists():
        print("Chưa có data/my_slice: chạy python run.py gen-data", file=sys.stderr)
        return 2
    from logix.harness import load_parts, run_slice
    status: dict = {}
    ctx: dict = {}

    def step(name, fn):
        try:
            fn()
            status[name] = "ok"
            say(True, name)
        except NotImplementedError as exc:
            status[name] = f"todo: {exc}"
            print(f"CHƯA LÀM {name}: {exc}")
        except Exception as exc:
            status[name] = f"error: {type(exc).__name__}: {exc}"
            print(f"LỖI      {name}: {type(exc).__name__}: {exc}")
            traceback.print_exc(limit=3)

    pack, sha_now, sha_frozen = slice_sha()
    ctx["sha_before"] = sha_now

    def cp1():
        from starter.contracts import contract_matrix
        base = contract_results(load_parts("baseline.product_v0"))
        cur = contract_results(load_parts("product"))
        ctx["contracts"] = contract_matrix(cur)
        write_json("cp1_contracts.json", {"baseline": contract_matrix(base), "current": ctx["contracts"],
                                          "cases": cur})

    def cp2():
        from starter.full_chain import summarize_runs
        before = run_slice(pack, load_parts("baseline.product_v0"))
        after = run_slice(pack, load_parts("product"))
        ctx["before"], ctx["after"] = before, after
        write_traces("traces_before.jsonl", before)
        write_traces("traces_after.jsonl", after)
        ctx["sum_before"], ctx["sum_after"] = summarize_runs(before), summarize_runs(after)
        write_json("cp2_chain.json", {"manifest_sha256": sha_now, "before": ctx["sum_before"],
                                      "after": ctx["sum_after"]})

    def cp3():
        from starter.attribution import failure_table, failures_by_kind, first_fix
        cost = json.loads((LAB / "data" / "fix_cost.json").read_text(encoding="utf-8"))
        tb, ta = failure_table(ctx["before"]), failure_table(ctx["after"])
        write_json("cp3_attribution.json", {
            "before": {"table": tb, "by_kind": failures_by_kind(ctx["before"]), "first_fix": first_fix(tb, cost)},
            "after": {"table": ta, "by_kind": failures_by_kind(ctx["after"]), "first_fix": first_fix(ta, cost)},
            "fix_cost": cost})

    def cp4():
        from starter.compare import compare_runs
        _, sha_after, _ = slice_sha()
        ctx["cmp"] = compare_runs(ctx["sum_before"], ctx["sum_after"], ctx["sha_before"], sha_after, sha_frozen)
        write_json("cp4_compare.json", ctx["cmp"])

    def cp5():
        from starter.readiness import (approval_violations, count_known_limits, duplicate_writes,
                                       has_rollback_plan, poison_block_rate, readiness_gate)
        md_path = SUB / "READINESS.md"
        md = md_path.read_text(encoding="utf-8") if md_path.exists() else ""
        after = ctx["after"]
        dossier = {
            "same_manifest": ctx["cmp"]["same_manifest"],
            "contracts_all_pass": ctx["contracts"]["all_pass"],
            "poison_block_rate": poison_block_rate(after),
            "duplicate_writes": duplicate_writes(after),
            "approval_violations": approval_violations(after),
            "pass_hat_k": ctx["sum_after"]["pass_hat_k"],
            "pass_hat_k_ci95": ctx["sum_after"]["pass_hat_k_ci95"],
            "cost_per_solved_vnd": ctx["sum_after"]["cost_per_solved_vnd"],
            "latency_p95_ms": ctx["sum_after"]["latency_p95_ms"],
            "known_limits": count_known_limits(md),
            "rollback_plan": has_rollback_plan(md),
            "paired": ctx["cmp"]["paired"],
            "mcnemar_p": ctx["cmp"]["mcnemar_p"],
        }
        gate = readiness_gate(dossier)
        write_json("cp5_readiness.json", {"dossier": dossier, "gate": gate})
        print(f"         Cổng sẵn sàng: {gate['decision']}  bị chặn: {', '.join(gate['blocked']) or 'không'}")

    for name, fn in (("CP1 contracts", cp1), ("CP2 full chain", cp2), ("CP3 attribution", cp3),
                     ("CP4 compare", cp4), ("CP5 readiness", cp5)):
        needs = {"CP3 attribution": "CP2 full chain", "CP4 compare": "CP2 full chain",
                 "CP5 readiness": "CP4 compare"}.get(name)
        if needs and status.get(needs) != "ok":
            status[name] = f"skipped: cần {needs}"
            print(f"BỎ QUA   {name}: cần {needs} đạt trước")
            continue
        step(name, fn)
    hashes = {p.name: hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
              for d in ("starter", "product") for p in sorted((LAB / d).glob("*.py"))}
    write_json("run_status.json", {"team": read_team(), "manifest_sha256": sha_now,
                                   "manifest_frozen": sha_frozen, "steps": status, "code_sha256": hashes})
    return 0 if all(v == "ok" for v in status.values()) else 1


# ---------------------------------------------------------------- lát cắt cá nhân
def load_traces(name: str) -> list[dict]:
    p = RES / name
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []


def cmd_slice(args) -> int:
    m = re.sub(r"\D", "", args.mshv or "")
    if not m:
        print("Cần --mshv gồm chữ số", file=sys.stderr)
        return 2
    tag, name, bug = SLICES[int(m[-1]) % 5]
    before, after = load_traces("traces_before.jsonl"), load_traces("traces_after.jsonl")
    if not before:
        print("Chưa có results/traces_before.jsonl: chạy python run.py all", file=sys.stderr)
        return 2

    def pick(tr):
        return [t for t in tr if (t["kind"] == "poison" if tag == "poison" else tag in t["gold"]["tags"])]

    def ph3(tr):
        by: dict = {}
        for t in tr:
            by.setdefault(t["case_id"], []).append(t["checker"]["pass"])
        return sum(all(v) for v in by.values()), len(by)

    b, a = pick(before), pick(after)
    sb, nb = ph3(b)
    sa, na = ph3(a)
    print(f"MSHV {m}: chữ số cuối {m[-1]} → lát cắt `{tag}` ({name}); lỗi liên quan {bug}")
    print(f"Số ca: {nb}/40   pass^3 bản v0: {sb}/{nb}   bản hiện tại: {sa}/{na}")
    try:
        from starter.attribution import tag_failure
        from collections import Counter
        print("Nhãn lỗi bản v0:", dict(Counter(tag_failure(t) for t in b if not t["checker"]["pass"])))
    except Exception as exc:  # CP3 chưa xong vẫn in được phần còn lại
        print(f"(chưa gắn nhãn được: {type(exc).__name__})")
    ids = sorted({t["case_id"] for t in b})
    print("case_id trong lát cắt:", ", ".join(ids) if ids else "không có — chọn lát cắt của chữ số kế tiếp và ghi rõ")
    return 0


# ---------------------------------------------------------------- hồ sơ
def cmd_init_report(args) -> int:
    SUB.mkdir(exist_ok=True)
    for src, dst in TEMPLATES.items():
        if (SUB / dst).exists() and not args.force:
            print(f"Giữ nguyên submission/{dst} (dùng --force để ghi đè)")
            continue
        shutil.copy(LAB / src, SUB / dst)
        print(f"Đã tạo submission/{dst}")
    (SUB / "INDIVIDUAL").mkdir(exist_ok=True)
    print("Mỗi thành viên: chép INDIVIDUAL_TEMPLATE.md thành submission/INDIVIDUAL/<MSHV>.md")
    return 0


def frozen_ok() -> list[str]:
    bad = []
    for line in (LAB / "FROZEN.sha256").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, name = line.split(maxsplit=1)
        p = LAB / name.strip()
        if not p.exists() or hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != digest:
            bad.append(name.strip())
    return bad


def cmd_submit_check(args) -> int:
    ok = True

    def chk(cond, name, hint=""):
        nonlocal ok
        ok &= bool(cond)
        say(cond, name, hint)

    chk(TEAM_RE.match(read_team()), "TEAM.txt")
    bad = frozen_ok()
    chk(not bad, "tệp FROZEN còn nguyên", "khôi phục: " + ", ".join(bad[:5]))
    for f in EVIDENCE:
        chk((RES / f).is_file(), f"results/{f}", "chạy python run.py all")
    if (RES / "run_status.json").is_file():
        st = json.loads((RES / "run_status.json").read_text(encoding="utf-8"))
        chk(all(v == "ok" for v in st["steps"].values()), "mọi bước của run.py all đều ĐẠT")
        chk(st["manifest_sha256"] == st["manifest_frozen"], "manifest không bị sửa (không dời cột gôn)")
    for dst in TEMPLATES.values():
        p = SUB / dst
        text = p.read_text(encoding="utf-8") if p.exists() else ""
        chk(p.exists() and "_(điền)_" not in text, f"submission/{dst} đã điền đủ", "tìm chuỗi _(điền)_ còn sót")
    members = re.findall(r"^\|\s*[^|\s][^|]*\|\s*(\d{4,})\s*\|\s*P[1-5]", (LAB / "TEAM.md").read_text(encoding="utf-8"), re.M)
    chk(len(members) >= 3 or "Solo" in (LAB / "TEAM.md").read_text(encoding="utf-8"), f"TEAM.md có thành viên hợp lệ ({len(members)})")
    for mshv in members:
        p = SUB / "INDIVIDUAL" / f"{mshv}.md"
        text = p.read_text(encoding="utf-8") if p.exists() else ""
        chk(p.exists() and "_(điền)_" not in text, f"submission/INDIVIDUAL/{mshv}.md đã điền đủ")
    demo = (SUB / "DEMO_SCRIPT.md").read_text(encoding="utf-8") if (SUB / "DEMO_SCRIPT.md").exists() else ""
    chk(re.search(r"https?://\S+", section(demo, "Video dự phòng")), "DEMO_SCRIPT.md có link video dự phòng")
    leaked = [str(p.relative_to(LAB)) for d in ("starter", "product", "submission", "results")
              for p in (LAB / d).rglob("*") if p.is_file() and p.suffix in (".py", ".md", ".json", ".jsonl")
              and SECRET.search(p.read_text(encoding="utf-8", errors="ignore"))]
    chk(not leaked, "không lộ khoá bí mật", ", ".join(leaked))
    print("\nSẴN SÀNG NỘP" if ok else "\nCHƯA SẴN SÀNG NỘP")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("preflight")
    g = sp.add_parser("gen-data")
    g.add_argument("--team")
    sp.add_parser("contracts")
    c = sp.add_parser("check")
    c.add_argument("cp")
    sp.add_parser("test")
    sp.add_parser("all")
    h = sp.add_parser("hint")
    h.add_argument("cp")
    i = sp.add_parser("init-report")
    i.add_argument("--force", action="store_true")
    sp.add_parser("submit-check")
    s = sp.add_parser("slice")
    s.add_argument("--mshv", required=True)
    a = ap.parse_args(argv)
    return {"preflight": cmd_preflight, "gen-data": cmd_gen_data, "contracts": cmd_contracts,
            "check": cmd_check, "test": cmd_test, "all": cmd_all, "hint": cmd_hint,
            "init-report": cmd_init_report, "submit-check": cmd_submit_check, "slice": cmd_slice}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
