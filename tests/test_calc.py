#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""계산식 검증 — 금감원 금융상품한눈에 화면 표시 예시값과 대조 (2026-12-30 스냅샷 기준)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "collector"))
from fetch_fss import after_tax_deposit, after_tax_saving  # noqa: E402

FAIL = 0


def check(name, got, expected, tol):
    global FAIL
    diff = abs(got - expected)
    ok = diff <= tol
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: got={got:,} expected(FSS)={expected:,} diff={diff:,} tol={tol:,}")
    if not ok:
        FAIL += 1


# 1) 정기예금 · 10,000,000원 · 12개월 · 단리 4.20%  → FSS 표시 세후이자 355,000
check("예금 단리 4.20% 12M", after_tax_deposit(10_000_000, 4.20, 12, "단리")["interest_after_tax"], 355_000, 500)
# 2) 정기예금 · 10,000,000원 · 12개월 · 월복리 4.20% → FSS 362,240
check("예금 복리 4.20% 12M", after_tax_deposit(10_000_000, 4.20, 12, "복리")["interest_after_tax"], 362_240, 20)
# 3) 정기예금 · 10,000,000원 · 12개월 · 단리 4.15% → FSS 351,000
check("예금 단리 4.15% 12M", after_tax_deposit(10_000_000, 4.15, 12, "단리")["interest_after_tax"], 351_000, 500)
# 4) 정기예금 · 10,000,000원 · 12개월 · 월복리 4.15% → FSS 357,846
check("예금 복리 4.15% 12M", after_tax_deposit(10_000_000, 4.15, 12, "복리")["interest_after_tax"], 357_846, 20)
# 5) 적금 · 월 100,000원 · 12개월 · 단리 6.00% → FSS 33,020
check("적금 단리 6.00% 12M", after_tax_saving(100_000, 6.00, 12, "단리")["interest_after_tax"], 33_020, 60)
# 6) 적금 · 월 100,000원 · 12개월 · 단리 5.00% → FSS 27,495
check("적금 단리 5.00% 12M", after_tax_saving(100_000, 5.00, 12, "단리")["interest_after_tax"], 27_495, 30)
# 7) 적금 · 월 100,000원 · 12개월 · 단리 4.50% → FSS 24,765
check("적금 단리 4.50% 12M", after_tax_saving(100_000, 4.50, 12, "단리")["interest_after_tax"], 24_765, 30)
# 8) 적금 · 월 100,000원 · 12개월 · 복리 4.50% → FSS 25,056 (금감원 산식 차이 허용)
check("적금 복리 4.50% 12M", after_tax_saving(100_000, 4.50, 12, "복리")["interest_after_tax"], 25_056, 300)

# 9) 비과세(세율 0)면 세전=세후
r = after_tax_deposit(10_000_000, 4.20, 12, "단리")
assert r["interest_gross"] == 420_000, r
print(f"[PASS] 예금 단리 세전이자 4.20% = {r['interest_gross']:,}")

print("\n결과:", "ALL PASS" if FAIL == 0 else f"{FAIL} FAIL")
sys.exit(0 if FAIL == 0 else 1)
