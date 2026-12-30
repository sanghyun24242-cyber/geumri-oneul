#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
금감원 금융상품한눈에(FinLife) 정기예금·적금 오픈API 수집기
- 공식 문서: https://finlife.fss.or.kr/finlife/main/contents.do?menuNo=700029
- 필요한 것: 금감원 금융상품한눈에 사이트에서 발급하는 무료 인증키(32자리) → 환경변수 FINLIFE_API_KEY
  (예전 문서·로컬 설정 호환을 위해 FSS_API_KEY 도 같은 의미로 읽는다. FINLIFE_API_KEY 가 우선.)
- 호출 예:
    https://finlife.fss.or.kr/finlifeapi/depositProductsSearch.json?auth={KEY}&topFinGrpNo=020000&pageNo=1
    https://finlife.fss.or.kr/finlifeapi/savingProductsSearch.json?auth={KEY}&topFinGrpNo=020000&pageNo=1

사용:
    FINLIFE_API_KEY=xxxx python3 collector/fetch_fss.py                    # 실제 수집 → data/*.json 덮어쓰기
    FINLIFE_API_KEY=xxxx python3 collector/fetch_fss.py --dry-run          # 수집·검증만 하고 저장 안 함
    FINLIFE_API_KEY=xxxx python3 collector/fetch_fss.py --require-key      # 키가 없으면 실패(exit 3) — CI용
    python3 collector/fetch_fss.py --offline                               # 키 없이 번들 스냅샷 검사

주의:
- 이 스크립트는 외부 계정을 만들지 않는다. 인증키는 사용자가 직접 발급해 환경변수로 넣는다.
- 안전장치(실패 시 기존 data/*.json 보존):
    * 예금·적금을 둘 다 받아 검증(건수·금리 범위)까지 통과해야만 저장한다. 하나라도 실패하면 아무 파일도 건드리지 않고 exit 2.
    * 저장은 임시 파일(*.tmp)에 쓰고 rename 으로 원자적 교체 — 쓰다 만 파일이 남지 않는다.
    * 오류 메시지의 요청 URL 에서 인증키(auth=)는 지워 로그에 키가 남지 않게 한다.
- 상업적 이용 범위·출처 표기 조건은 금감원 금융상품한눈에 오픈API 이용약관을 확인한다(DEPLOY_CHECKLIST.md 참고).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

BASE = "https://finlife.fss.or.kr/finlifeapi"
ENDPOINTS = {
    "deposit": f"{BASE}/depositProductsSearch.json",
    "saving": f"{BASE}/savingProductsSearch.json",
}
SOURCE_PAGE = {
    "deposit": "https://finlife.fss.or.kr/finlife/svings/fdrmDpst/list.do?menuNo=700002",
    "saving": "https://finlife.fss.or.kr/finlife/svings/fdrmEnty/list.do?menuNo=700003",
}

# 권역 코드: 020000 은행, 030200 여신전문, 030300 저축은행, 050000 보험회사, 060000 금융투자
GROUPS = {
    "deposit": ["020000", "030300"],
    "saving": ["020000", "030300"],
}
GROUP_NAMES = {"020000": "은행", "030200": "여신전문", "030300": "저축은행", "050000": "보험회사", "060000": "금융투자"}
TERM_MONTHS = 12
TOP_N = 20
TAX_RATE = 0.154  # 이자소득 원천징수 15.4% (소득세 14% + 지방소득세 1.4%)
MIN_ITEMS = 3       # 이보다 적으면 수집이 잘린 것으로 보고 저장하지 않는다
MAX_RATE = 20.0     # 연 20%를 넘는 값은 이상 응답으로 본다
KEY_ENVS = ("FINLIFE_API_KEY", "FSS_API_KEY")


def redact(url: str) -> str:
    """요청 URL 에서 인증키를 지운다(로그·예외 메시지용)."""
    return re.sub(r"([?&]auth=)[^&]*", r"\1***", url)


def kst_today() -> str:
    return (dt.datetime.utcnow() + dt.timedelta(hours=9)).date().isoformat()


def http_json(url: str, timeout: int = 30, retries: int = 3):
    last = None
    for attempt in range(1, retries + 1):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; rate-collector/1.0)"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
                ctype = (r.headers.get("Content-Type") or "").lower()
            if not raw:
                raise ValueError("empty response")
            if b"<html" in raw[:200].lower() or "text/html" in ctype:
                raise ValueError("got HTML instead of JSON (blocked or wrong URL)")
            data = json.loads(raw.decode("utf-8", "ignore"))
            return data
        except Exception as e:  # noqa: BLE001
            # HTTPError 등에 URL(키 포함)가 들어갈 수 있으므로 남기기 전에 키를 지운다
            last = redact(f"{type(e).__name__}: {e}")
            time.sleep(1.5 * attempt)
    raise RuntimeError(f"request failed after {retries} tries: {redact(url[:120])}... :: {last}")


def fetch_product(kind: str, key: str) -> dict:
    """returns {'total_count': int, 'rows': [normalized dict...]}"""
    rows: list[dict] = []
    total_count = 0
    for grp in GROUPS[kind]:
        page = 1
        while True:
            qs = urllib.parse.urlencode({"auth": key, "topFinGrpNo": grp, "pageNo": page})
            data = http_json(f"{ENDPOINTS[kind]}?{qs}")
            res = data.get("result") or {}
            err = str(res.get("err_cd", "000"))
            if err != "000":
                raise RuntimeError(f"FSS error err_cd={err} err_msg={res.get('err_msg')} (group={grp}, page={page})")
            total_count += int(res.get("total_count") or 0)
            max_page = int(res.get("max_page_no") or 1)

            base_list = res.get("baseList") or []
            opt_list = res.get("optionList") or []

            # 표준 응답: baseList + optionList (fin_co_no, fin_prdt_cd 로 연결)
            opt_by_key: dict[tuple, list] = {}
            for o in opt_list:
                k = (str(o.get("fin_co_no")), str(o.get("fin_prdt_cd")))
                opt_by_key.setdefault(k, []).append(o)

            for b in base_list:
                k = (str(b.get("fin_co_no")), str(b.get("fin_prdt_cd")))
                opts = opt_by_key.get(k) or []
                if not opts and b.get("options"):
                    opts = b.get("options") or []
                for o in opts:
                    rows.append(normalize_row(kind, grp, b, o))

            # 구 응답 형식(products/product/baseinfo/options) 대비
            if not base_list and res.get("products"):
                for p in res["products"]:
                    b = p.get("baseinfo") or {}
                    for o in (p.get("options") or []):
                        rows.append(normalize_row(kind, grp, b, o))

            if page >= max_page:
                break
            page += 1

    return {"total_count": total_count, "rows": rows}


def _num(v):
    try:
        if v is None or v == "":
            return None
        return float(str(v).replace(",", "").strip())
    except Exception:  # noqa: BLE001
        return None


def normalize_row(kind: str, grp: str, b: dict, o: dict) -> dict:
    rate_pre = _num(o.get("intr_rate"))
    rate_max = _num(o.get("intr_rate2"))
    # 기본금리 칸이 비었거나 0인데 우대금리가 있으면 그 값을 대표금리로 쓴다(순위에서 빠지지 않게).
    if (rate_pre is None or rate_pre == 0) and rate_max:
        rate_pre = rate_max
    trm = int(_num(o.get("save_trm")) or 0)
    method_nm = o.get("intr_rate_type_nm") or ""
    method = "복리" if "복리" in method_nm else "단리"
    return {
        "group_code": grp,
        "group_name": GROUP_NAMES.get(grp, grp),
        "bank": (b.get("kor_co_nm") or "").strip(),
        "product": (b.get("fin_prdt_nm") or "").strip(),
        "fin_co_no": str(b.get("fin_co_no") or ""),
        "fin_prdt_cd": str(b.get("fin_prdt_cd") or ""),
        "dcls_month": b.get("dcls_month") or "",
        "join_way": b.get("join_way") or "",
        "join_target": b.get("join_member") or "",
        "join_deny": b.get("join_deny") or "",
        "max_limit": b.get("max_limit") or "",
        "special_condition": b.get("spcl_cnd") or "",
        "term_months": trm,
        "accum_type": o.get("rsrv_type_nm") or "",
        "interest_method": method,
        "rate_pre": rate_pre,
        "max_rate": rate_max if rate_max is not None else rate_pre,
        "raw_intr_rate_type": o.get("intr_rate_type") or "",
    }


def after_tax_deposit(principal: int, rate_pct: float, months: int, method: str) -> dict:
    r = rate_pct / 100.0
    years = months / 12.0
    if method == "복리":  # 월복리 가정(금감원 화면 예시와 동일 가정)
        gross = principal * ((1 + r / 12.0) ** months - 1)
    else:
        gross = principal * r * years
    tax = gross * TAX_RATE
    net = gross - tax
    return {"interest_gross": round(gross), "tax": round(tax), "interest_after_tax": round(net), "maturity": principal + round(net)}


def after_tax_saving(monthly: int, rate_pct: float, months: int, method: str) -> dict:
    r = rate_pct / 100.0
    if method == "복리":
        # 매월 초 납입 가정 월복리
        gross = sum(monthly * ((1 + r / 12.0) ** k - 1) for k in range(1, months + 1))
    else:
        # 정액적립식 단리: k번째 납입금이 (months-k+1)개월 예치되는 것으로 단순 계산(연 단위 비례)
        gross = sum(monthly * r * ((months - k + 1) / 12.0) for k in range(1, months + 1))
    tax = gross * TAX_RATE
    net = gross - tax
    return {"interest_gross": round(gross), "tax": round(tax), "interest_after_tax": round(net), "maturity": monthly * months + round(net)}


def validate_doc(kind: str, doc: dict) -> list[str]:
    """수집 결과가 서비스 가능한 상태인지 검사한다. 문제 목록(빈 리스트면 통과)."""
    problems: list[str] = []
    items = doc.get("items") or []
    if len(items) < MIN_ITEMS:
        problems.append(f"items too few: {len(items)} < {MIN_ITEMS}")
    for it in items:
        if not it.get("bank") or not it.get("product"):
            problems.append("item missing bank/product")
            break
        rp = it.get("rate_pre")
        mx = it.get("max_rate")
        if rp is None or not (0 < rp <= MAX_RATE):
            problems.append(f"rate out of range: {it.get('bank')} / {it.get('product')} = {rp}")
            break
        if mx is not None and not (0 < mx <= MAX_RATE):
            problems.append(f"max_rate out of range: {it.get('bank')} / {it.get('product')} = {mx}")
            break
    return problems


def select_and_rank(kind: str, rows: list[dict]) -> list[dict]:
    """12개월·단리/복리 전체 → 금리 높은 순 상위 TOP_N (중복 상품·단리/복리 쌍 포함)."""
    cand = [r for r in rows if r["term_months"] == TERM_MONTHS and r["rate_pre"] is not None]
    cand.sort(key=lambda x: (-(x["rate_pre"] or 0), -(x["max_rate"] or 0), x["bank"], x["product"]))
    out = []
    for i, r in enumerate(cand[:TOP_N], start=1):
        item = {
            "id": f"{'dep' if kind == 'deposit' else 'sav'}-{i:02d}",
            "rank": i,
            "bank": r["bank"],
            "product": r["product"],
            "interest_method": r["interest_method"],
            "rate_pre": r["rate_pre"],
            "max_rate": r["max_rate"],
            "join_target": r["join_target"] or "",
            "term_months": r["term_months"],
            "group_name": r["group_name"],
            "join_way": r["join_way"],
            "special_condition": r["special_condition"],
            "dcls_month": r["dcls_month"],
        }
        if kind == "saving":
            item["accum_type"] = r["accum_type"]
            calc = after_tax_saving(100000, r["rate_pre"], r["term_months"], r["interest_method"])
        else:
            calc = after_tax_deposit(10000000, r["rate_pre"], r["term_months"], r["interest_method"])
        item["calc_after_tax_interest"] = calc["interest_after_tax"]
        item["calc_maturity"] = calc["maturity"]
        item["rate_after_tax"] = round(r["rate_pre"] * (1 - TAX_RATE), 2)
        out.append(item)
    return out


def build_doc(kind: str, fetched: dict) -> dict:
    items = select_and_rank(kind, fetched["rows"])
    is_dep = kind == "deposit"
    return {
        "meta": {
            "captured_at": kst_today(),
            "captured_at_kst": f"{kst_today()} (Asia/Seoul)",
            "source_name": "금융감독원 금융상품통합비교공시 금융상품한눈에 — " + ("정기예금" if is_dep else "적금"),
            "source_page_url": SOURCE_PAGE[kind],
            "api_url": ENDPOINTS[kind],
            "conditions": (
                {"amount_krw": 10000000, "months": TERM_MONTHS, "groups": ["은행(020000)", "저축은행(030300)"],
                 "join_target": "제한없음", "interest_method": "전체(단리·복리)"}
                if is_dep else
                {"monthly_krw": 100000, "total_krw": 1200000, "months": TERM_MONTHS, "groups": ["은행(020000)", "저축은행(030300)"],
                 "join_target": "제한없음", "accum_type": "전체(정액적립식·자유적립식)", "interest_method": "전체(단리·복리)"}
            ),
            "total_products_matching_conditions": fetched["total_count"],
            "rows_captured": len(items),
            "note": f"{kst_today()} 금감원 금융상품한눈에 오픈API 수집 상위 {len(items)}건. 세후이자(계산값)는 단리·월복리·세율 15.4% 가정. 실제 조건은 금융회사 확인 필요.",
        },
        "items": items,
    }


def atomic_write(path: Path, doc: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def offline_check() -> int:
    ok = True
    for name in ("deposits.json", "savings.json"):
        p = DATA / name
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            assert d.get("items"), "items empty"
            print(f"[ok] {name}: {len(d['items'])} items, captured_at={d['meta'].get('captured_at')}")
        except Exception as e:  # noqa: BLE001
            ok = False
            print(f"[FAIL] {name}: {e}")
    return 0 if ok else 1


def resolve_key(cli_key: str = "") -> str:
    """인증키 우선순위: --key > FINLIFE_API_KEY > FSS_API_KEY."""
    if cli_key and cli_key.strip():
        return cli_key.strip()
    for name in KEY_ENVS:
        v = (os.environ.get(name) or "").strip()
        if v:
            return v
    return ""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--require-key", action="store_true",
                    help="키가 없으면 스냅샷 유지로 넘어가지 않고 exit 3 으로 실패(자동 배포용)")
    ap.add_argument("--key", default="")
    args = ap.parse_args(argv)

    if args.offline:
        return offline_check()

    key = resolve_key(args.key)
    if not key:
        if args.require_key:
            print("[FAIL] FINLIFE_API_KEY 가 없습니다 — GitHub Secret / 환경변수에 인증키를 넣으세요.", file=sys.stderr)
            print("       키 발급: https://finlife.fss.or.kr → 오픈 API → 인증키 신청(무료)", file=sys.stderr)
            return 3
        print("[skip] FINLIFE_API_KEY 없음 — 실제 수집을 건너뛰고 기존 data/*.json 스냅샷을 유지합니다.")
        print("       키 발급: https://finlife.fss.or.kr → 오픈 API → 인증키 신청(무료) → FINLIFE_API_KEY 환경변수")
        return offline_check()

    # 1) 예금·적금을 둘 다 받아 메모리에 모은 뒤, 둘 다 검증을 통과해야만 저장한다(부분 반영 없음).
    docs: dict[str, dict] = {}
    for kind, fname in (("deposit", "deposits.json"), ("saving", "savings.json")):
        try:
            fetched = fetch_product(kind, key)
            doc = build_doc(kind, fetched)
            problems = validate_doc(kind, doc)
            if problems:
                raise ValueError("validation failed: " + "; ".join(problems))
            docs[fname] = doc
            print(f"[ok] {kind}: total={fetched['total_count']} rows={len(fetched['rows'])} -> top {len(doc['items'])}")
        except Exception as e:  # noqa: BLE001
            print(f"[FAIL] {kind}: {redact(str(e))}", file=sys.stderr)
            print("[keep] 기존 data/*.json 스냅샷을 그대로 유지합니다(아무 파일도 쓰지 않음).", file=sys.stderr)
            return 2

    if args.dry_run:
        print("[dry-run] 수집·검증 통과 — 파일은 저장하지 않았습니다.")
        return 0

    for fname, doc in docs.items():
        atomic_write(DATA / fname, doc)
        print(f"     saved -> {DATA / fname}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
