#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fetch_fss.py 수집 안전장치 검증 (네트워크 없이 전부 실행)
  1. 키 없음 + --require-key  → exit 3, data 변경 없음 (CI에서 조용히 넘어가지 않음)
  2. 키 없음(일반 실행)        → exit 0, 기존 스냅샷 유지
  3. 수집 실패(네트워크/키 오류) → exit 2, data/*.json 바이트 그대로 (fall-back)
  4. 빈 응답(검증 실패)          → exit 2, data/*.json 그대로
  5. 부분 실패(예금 성공·적금 실패) → exit 2, 임시 저장소에도 아무 파일 없음 (부분 반영 없음)
  6. 정상 응답                   → exit 0, 두 파일 원자적 저장(.tmp 없음), 항목 3건 이상
  7. 오류 메시지에 인증키(auth=)가 남지 않음 (로그 유출 방지)
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "collector"))
import fetch_fss  # noqa: E402

REAL_DATA = ROOT / "data"
FILES = ("deposits.json", "savings.json")
FAIL = 0


def expect(name, cond, detail=""):
    global FAIL
    print(f"[{'PASS' if cond else 'FAIL'}] {name}{(' — ' + detail) if detail else ''}")
    if not cond:
        FAIL += 1


def read_bytes(d: Path) -> dict:
    return {f: (d / f).read_bytes() for f in FILES if (d / f).exists()}


def run_quiet(argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        rc = fetch_fss.main(argv)
    return rc, buf.getvalue()


def fake_result(kind: str, n: int = 5) -> dict:
    base, opts = [], []
    for i in range(n):
        co, code = f"00{i}", f"P{i}"
        base.append({
            "fin_co_no": co, "fin_prdt_cd": code,
            "kor_co_nm": f"테스트은행{i}", "fin_prdt_nm": f"테스트상품{i}",
            "join_member": "제한없음", "join_way": "인터넷", "dcls_month": "202612",
            "spcl_cnd": "", "max_limit": None,
        })
        opts.append({
            "fin_co_no": co, "fin_prdt_cd": code,
            "intr_rate_type_nm": "단리", "rsrv_type_nm": "정액적립식",
            "save_trm": "12", "intr_rate": round(3.0 + i * 0.1, 2), "intr_rate2": round(4.0 + i * 0.1, 2),
        })
    return {"result": {"err_cd": "000", "err_msg": "정상", "total_count": n, "max_page_no": 1,
                       "baseList": base, "optionList": opts}}


def main() -> int:
    before = read_bytes(REAL_DATA)
    expect("사전: 실제 data/*.json 존재", len(before) == 2)

    saved_env = {k: os.environ.pop(k, None) for k in ("FINLIFE_API_KEY", "FSS_API_KEY")}
    orig_http = fetch_fss.http_json
    orig_data = fetch_fss.DATA
    orig_urlopen = fetch_fss.urllib.request.urlopen
    orig_sleep = fetch_fss.time.sleep
    try:
        # 1) 키 없음 + --require-key
        rc, out = run_quiet(["--require-key"])
        expect("1) 키 없음 + --require-key → exit 3", rc == 3, f"rc={rc}")
        expect("1) data 변경 없음", read_bytes(REAL_DATA) == before)

        # 2) 키 없음 + 일반 실행 → 스냅샷 유지하고 exit 0
        rc, out = run_quiet([])
        expect("2) 키 없음(일반) → exit 0 · 스냅샷 유지", rc == 0 and "skip" in out, f"rc={rc}")
        expect("2) data 변경 없음", read_bytes(REAL_DATA) == before)

        # 3) 수집 실패 → exit 2, 데이터 그대로
        def boom(url, timeout=30, retries=3):
            raise RuntimeError("simulated network failure")
        fetch_fss.http_json = boom
        rc, out = run_quiet(["--key", "dummy-key"])
        expect("3) 수집 실패 → exit 2", rc == 2, f"rc={rc}")
        expect("3) 실패 후 data/*.json 바이트 동일", read_bytes(REAL_DATA) == before)

        # 4) 빈 응답(건수 0) → 검증 실패 → exit 2, 데이터 그대로
        fetch_fss.http_json = lambda url, timeout=30, retries=3: {
            "result": {"err_cd": "000", "total_count": 0, "max_page_no": 1, "baseList": [], "optionList": []}
        }
        rc, out = run_quiet(["--key", "dummy-key"])
        expect("4) 빈 응답 → exit 2", rc == 2, f"rc={rc}")
        expect("4) 검증 실패 후 data/*.json 바이트 동일", read_bytes(REAL_DATA) == before)

        # 5) 부분 실패: 예금은 성공, 적금은 실패 → 아무 파일도 쓰지 않는다
        def deposit_ok_saving_fail(url, timeout=30, retries=3, _calls={"n": 0}):
            if "depositProductsSearch" in url:
                return fake_result("deposit")
            raise RuntimeError("simulated failure on saving endpoint")
        with tempfile.TemporaryDirectory() as td:
            fetch_fss.DATA = Path(td)
            fetch_fss.http_json = deposit_ok_saving_fail
            rc, out = run_quiet(["--key", "dummy-key"])
            expect("5) 부분 실패 → exit 2", rc == 2, f"rc={rc}")
            expect("5) 임시 저장소에 파일이 하나도 안 생김", read_bytes(Path(td)) == {})

            # 6) 정상 응답 → 두 파일 저장, 원자적(.tmp 없음), 3건 이상
            fetch_fss.http_json = lambda url, timeout=30, retries=3: fake_result(
                "deposit" if "depositProductsSearch" in url else "saving"
            )
            rc, out = run_quiet(["--key", "dummy-key"])
            saved = read_bytes(Path(td))
            expect("6) 정상 응답 → exit 0 · 두 파일 저장", rc == 0 and len(saved) == 2, f"rc={rc}")
            leftovers = list(Path(td).glob("*.tmp"))
            expect("6) .tmp 임시 파일 없음(원자적 교체)", leftovers == [], str(leftovers))
            dep = json.loads(saved["deposits.json"].decode("utf-8"))
            expect("6) 저장된 items 3건 이상", len(dep.get("items", [])) >= 3, f"items={len(dep.get('items', []))}")
            expect("6) 최고금리가 1순위", dep["items"][0]["rate_pre"] == 3.4, str(dep["items"][0]["rate_pre"]))
        fetch_fss.DATA = orig_data
        fetch_fss.http_json = orig_http  # 6)에서 바꾼 가짜 응답 원복 → 아래는 진짜 http_json 검사

        # 7) 키 유출 방지: 실패 메시지에 auth= 원문이 남지 않는다
        fetch_fss.time.sleep = lambda s: None

        def urlopen_fail(req, timeout=None):
            raise urllib.error.URLError(f"boom: {req.full_url}")
        fetch_fss.urllib.request.urlopen = urlopen_fail
        secret = "SUPERSECRETKEY1234567890ABCDEF"
        try:
            fetch_fss.http_json(f"https://finlife.fss.or.kr/finlifeapi/depositProductsSearch.json?auth={secret}&topFinGrpNo=020000&pageNo=1", retries=1)
            leaked = True
            msg = "(no exception)"
        except RuntimeError as e:
            msg = str(e)
            leaked = secret in msg
        expect("7) 오류 메시지에 인증키 원문 없음", not leaked and "auth=***" in msg, msg[:120])
    finally:
        fetch_fss.http_json = orig_http
        fetch_fss.DATA = orig_data
        fetch_fss.urllib.request.urlopen = orig_urlopen
        fetch_fss.time.sleep = orig_sleep
        for k, v in saved_env.items():
            if v is not None:
                os.environ[k] = v

    print("\n결과:", "ALL PASS" if FAIL == 0 else f"{FAIL} FAIL")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
