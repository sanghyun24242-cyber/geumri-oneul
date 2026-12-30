#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
정적 사이트 빌더 — data/deposits.json, data/savings.json → site/

사용:
    python3 builder/build_site.py
    python3 builder/build_site.py --site-url https://your-domain.example

산출물:
    site/index.html
    site/deposit-calculator.html
    site/savings-calculator.html
    site/guide/deposit-vs-savings.html
    site/guide/interest-tax-15-4.html
    site/products/<id>.html
    site/assets/style.css, site/assets/app.js
    site/sitemap.xml, site/rss.xml, site/robots.txt
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SITE = ROOT / "site"
TAX_RATE = 0.154

# 사이트가 서브패스(예: GitHub Pages 프로젝트 페이지 /geumri-oneul/)에 배포될 때
# 내부 링크 앞에 붙일 접두사. main() 에서 --site-url 의 경로로부터 자동 설정된다.
BASE_PATH = ""


def bp(path: str) -> str:
    """사이트 내부 절대경로(/assets/... 등) 앞에 배포 서브패스를 붙인다."""
    if not path.startswith("/"):
        path = "/" + path
    return BASE_PATH + path

# <head> 에 끼워 넣을 검증 메타·광고 스크립트 (비어 있으면 아무것도 넣지 않음)
#   소유확인·광고 코드는 나중에 받더라도 코드를 고치지 말고 환경변수/저장소 변수에값만 넣도록 한다.
HEAD_EXTRA = ""
ATTRIBUTION = "금융상품통합비교공시시스템(금융감독원) 금융회사 상품정보"  # 오픈API 약관 제9조 4항 문구

sys.path.insert(0, str(ROOT / "collector"))
from fetch_fss import after_tax_deposit, after_tax_saving  # noqa: E402

CSS = r"""
:root{--bg:#f6f8fb;--card:#fff;--ink:#111827;--muted:#6b7280;--line:#e5e7eb;--brand:#0f766e;--brand2:#134e4a;--accent:#f59e0b;--chip:#ecfdf5;}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif;background:var(--bg);color:var(--ink);line-height:1.55;font-size:16px}
a{color:var(--brand);text-decoration:none}a:hover{text-decoration:underline}
.wrap{max-width:980px;margin:0 auto;padding:0 16px}
header.site{background:#fff;border-bottom:1px solid var(--line);position:sticky;top:0;z-index:10}
header.site .wrap{display:flex;align-items:center;justify-content:space-between;height:56px;gap:12px}
.logo{font-weight:800;font-size:18px;color:var(--brand2);letter-spacing:-.02em}
nav a{margin-left:14px;font-size:14px;color:#374151}
.hero{background:linear-gradient(135deg,#0f766e,#134e4a);color:#fff;padding:28px 0 22px}
.hero h1{margin:0 0 8px;font-size:26px;line-height:1.3;letter-spacing:-.02em}
.hero p{margin:4px 0;color:#d1fae5;font-size:14px}
.badge{display:inline-block;background:rgba(255,255,255,.15);border:1px solid rgba(255,255,255,.3);padding:2px 10px;border-radius:999px;font-size:12px;margin-right:6px}
main{padding:20px 0 48px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:18px;margin:16px 0;box-shadow:0 1px 2px rgba(0,0,0,.03)}
h2{font-size:20px;margin:4px 0 12px;letter-spacing:-.01em}
h3{font-size:16px;margin:14px 0 8px}
.muted{color:var(--muted);font-size:13px}
.small{font-size:13px}
.notice{background:#fffbeb;border:1px solid #fde68a;border-radius:10px;padding:10px 12px;font-size:13px;color:#78350f}
.kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:10px 0 0}
.kpi{background:var(--chip);border:1px solid #a7f3d0;border-radius:12px;padding:10px 12px}
.kpi .n{font-size:20px;font-weight:800;color:var(--brand2)}
.kpi .l{font-size:12px;color:#065f46}
.tablewrap{overflow-x:auto}
table{border-collapse:collapse;width:100%;min-width:720px;font-size:14px}
th,td{border-bottom:1px solid var(--line);padding:9px 8px;text-align:left;white-space:nowrap}
th{background:#f9fafb;color:#374151;font-weight:600;font-size:13px}
td.prod{white-space:normal;min-width:200px}
td.rate{font-weight:800;color:var(--brand2);text-align:right;font-variant-numeric:tabular-nums}
td.num{text-align:right;font-variant-numeric:tabular-nums}
.tag{display:inline-block;padding:1px 7px;border-radius:999px;background:#eef2ff;color:#3730a3;font-size:12px;margin-right:4px}
.tag.bank{background:#e0f2fe;color:#075985}
.tag.sav{background:#fce7f3;color:#9d174d}
.filters{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0 12px}
.filters button{border:1px solid var(--line);background:#fff;border-radius:999px;padding:6px 12px;font-size:13px;cursor:pointer}
.filters button.active{background:var(--brand);color:#fff;border-color:var(--brand)}
.calc{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.field{display:flex;flex-direction:column;gap:4px;margin-bottom:10px}
.field label{font-size:13px;color:#374151}
.field input,.field select{padding:10px 10px;border:1px solid #d1d5db;border-radius:10px;font-size:15px;background:#fff}
.result{background:#f0fdfa;border:1px solid #99f6e4;border-radius:12px;padding:14px}
.result dl{margin:0;display:grid;grid-template-columns:auto 1fr;gap:6px 12px;font-size:14px}
.result dt{color:#115e59}.result dd{margin:0;text-align:right;font-variant-numeric:tabular-nums;font-weight:700}
.result .big{font-size:22px;color:var(--brand2)}
footer.site{border-top:1px solid var(--line);background:#fff;padding:20px 0 40px;font-size:12px;color:var(--muted)}
footer.site p{margin:4px 0}
ul.faq{padding-left:18px}ul.faq li{margin:6px 0}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
a.btn{display:inline-block;background:var(--brand);color:#fff;padding:9px 14px;border-radius:10px;font-size:14px}
a.btn.ghost{background:#fff;color:var(--brand);border:1px solid var(--brand)}
@media(max-width:760px){.calc,.grid2,.kpis{grid-template-columns:1fr}.hero h1{font-size:22px}}
"""

APP_JS = r"""
(function(){
  const fmt = n => Math.round(n).toLocaleString('ko-KR');
  function depositCalc(){
    const p = Number(document.getElementById('dep-principal').value.replace(/[^0-9]/g,'')) || 0;
    const m = Number(document.getElementById('dep-months').value) || 12;
    const r = (Number(document.getElementById('dep-rate').value) || 0) / 100;
    const method = document.getElementById('dep-method').value;
    const taxRate = (Number(document.getElementById('dep-tax').value) || 0) / 100;
    let gross;
    if (method === 'compound') { gross = p * (Math.pow(1 + r/12, m) - 1); }
    else { gross = p * r * (m/12); }
    const tax = gross * taxRate;
    const net = gross - tax;
    document.getElementById('dep-out-gross').textContent = fmt(gross) + '원';
    document.getElementById('dep-out-tax').textContent = '-' + fmt(tax) + '원';
    document.getElementById('dep-out-net').textContent = fmt(net) + '원';
    document.getElementById('dep-out-total').textContent = fmt(p + net) + '원';
    document.getElementById('dep-out-rate').textContent = ((net / (p || 1)) * 100).toFixed(2) + '%';
  }
  function savingCalc(){
    const monthly = Number(document.getElementById('sav-monthly').value.replace(/[^0-9]/g,'')) || 0;
    const m = Number(document.getElementById('sav-months').value) || 12;
    const r = (Number(document.getElementById('sav-rate').value) || 0) / 100;
    const method = document.getElementById('sav-method').value;
    const taxRate = (Number(document.getElementById('sav-tax').value) || 0) / 100;
    let gross = 0;
    if (method === 'compound') {
      for (let k=1;k<=m;k++){ gross += monthly * (Math.pow(1 + r/12, k) - 1); }
    } else {
      for (let k=1;k<=m;k++){ gross += monthly * r * ((m - k + 1) / 12); }
    }
    const tax = gross * taxRate;
    const net = gross - tax;
    const paid = monthly * m;
    document.getElementById('sav-out-paid').textContent = fmt(paid) + '원';
    document.getElementById('sav-out-gross').textContent = fmt(gross) + '원';
    document.getElementById('sav-out-tax').textContent = '-' + fmt(tax) + '원';
    document.getElementById('sav-out-net').textContent = fmt(net) + '원';
    document.getElementById('sav-out-total').textContent = fmt(paid + net) + '원';
  }
  function wire(id, fn){
    const root = document.getElementById(id);
    if(!root) return;
    root.querySelectorAll('input,select').forEach(el => el.addEventListener('input', fn));
    fn();
  }
  wire('dep-calc', depositCalc);
  wire('sav-calc', savingCalc);

  // 정렬/필터 (랭킹 표)
  document.querySelectorAll('[data-table]').forEach(tbl => {
    const tbody = tbl.querySelector('tbody');
    const rows = Array.from(tbody.querySelectorAll('tr'));
    document.querySelectorAll('[data-filter-for="'+tbl.id+'"] button').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('[data-filter-for="'+tbl.id+'"] button').forEach(b=>b.classList.remove('active'));
        btn.classList.add('active');
        const f = btn.dataset.filter;
        rows.forEach(tr => { tr.style.display = (f === 'all' || tr.dataset.method === f) ? '' : 'none'; });
      });
    });
  });
})();
"""


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def krw(n) -> str:
    return f"{round(n):,}"


def page(title: str, desc: str, body: str, site_url: str, canonical_path: str, jsonld: str = "", extra_script: str = "") -> str:
    canonical = site_url.rstrip("/") + "/" + canonical_path.lstrip("/")
    p_base = bp("/")
    ld = f'<script type="application/ld+json">{jsonld}</script>' if jsonld else ""
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<link rel="stylesheet" href="{p_base}assets/style.css">
{ld}
{HEAD_EXTRA}
</head>
<body>
<header class="site"><div class="wrap">
  <a class="logo" href="{p_base}index.html">금리오늘 <span style="font-size:12px;color:#9ca3af;font-weight:500">프로토타입</span></a>
  <nav><a href="{p_base}index.html">금리 순위</a><a href="{p_base}deposit-calculator.html">예금 계산기</a><a href="{p_base}savings-calculator.html">적금 계산기</a></nav>
</div></header>
{body}
<footer class="site"><div class="wrap">
  <p>출처: 금융감독원 금융상품통합비교공시 「금융상품한눈에」(finlife.fss.or.kr) 공개 자료. 본 화면은 “{ATTRIBUTION}”을 사용한 결과입니다. 공시 시점·조건에 따라 달라질 수 있습니다.</p>
  <p>본 사이트는 정보 제공 목적이며 특정 금융상품의 가입·투자를 권유하지 않습니다. 예금자보호 한도(1인 5천만 원) 등은 별도 확인이 필요합니다. 실제 금리·우대조건·가입 가능 여부는 해당 금융회사에 문의하세요.</p>
  <p>세율 가정: 이자소득 원천징수 15.4%(소득세 14% + 지방소득세 1.4%). 계산 결과는 참고용 예시로 원 단위·반올림 차이가 날 수 있습니다.</p>
</div></footer>
<script src="{p_base}assets/app.js"></script>
{extra_script}
</body>
</html>"""


def ranking_table(items, kind: str) -> str:
    tid = "table-" + kind
    rows = []
    for it in items:
        method = it.get("interest_method", "")
        method_key = "compound" if method == "복리" else "simple"
        if kind == "deposit":
            interest = krw(it.get("interest_after_tax_fss", it.get("calc_after_tax_interest", 0)))
            note = "1,000만원·12개월 기준 세후이자(금감원 표시)"
        else:
            interest = krw(it.get("interest_after_tax_fss", it.get("calc_after_tax_interest", 0)))
            note = "월 10만원·12개월 기준 세후이자(금감원 표시)"
        rows.append(
            f'<tr data-method="{method_key}">'
            f'<td class="num">{it["rank"]}</td>'
            f'<td>{esc(it["bank"])}</td>'
            f'<td class="prod"><a href="{bp(f"/products/{it["id"]}.html")}">{esc(it["product"])}</a></td>'
            f'<td><span class="tag">{esc(method)}</span></td>'
            f'<td class="rate">{it["rate_pre"]:.2f}%</td>'
            f'<td class="num">{it["max_rate"]:.2f}%</td>'
            f'<td class="num" title="{esc(note)}">{interest}원</td>'
            f'</tr>'
        )
    return f"""
<div class="filters" data-filter-for="{tid}">
  <button class="active" data-filter="all">전체</button>
  <button data-filter="simple">단리</button>
  <button data-filter="compound">복리</button>
</div>
<div class="tablewrap">
<table id="{tid}" data-table>
<thead><tr><th>순위</th><th>금융회사</th><th>상품명</th><th>이자방식</th><th>세전금리</th><th>최고우대</th><th>세후이자 (12개월)</th></tr></thead>
<tbody>{''.join(rows)}</tbody>
</table>
</div>
<p class="muted">세후이자는 금감원 화면 표시값 기준입니다. 우대금리는 조건 충족 시 최대치이며 기본금리와 다를 수 있습니다.</p>
"""


def deposit_calc_block() -> str:
    return """
<div class="card">
<h2>예금 이자 계산기</h2>
<div id="dep-calc" class="calc">
  <div>
    <div class="field"><label for="dep-principal">원금 (원)</label><input id="dep-principal" inputmode="numeric" value="10000000"></div>
    <div class="field"><label for="dep-rate">연이율 (%)</label><input id="dep-rate" type="number" step="0.01" value="4.20"></div>
    <div class="field"><label for="dep-months">기간 (개월)</label><select id="dep-months"><option>1</option><option>3</option><option>6</option><option selected>12</option><option>24</option><option>36</option></select></div>
    <div class="field"><label for="dep-method">이자 방식</label><select id="dep-method"><option value="simple">단리</option><option value="compound">월복리</option></select></div>
    <div class="field"><label for="dep-tax">과세</label><select id="dep-tax"><option value="15.4">일반과세 15.4%</option><option value="9.5">세금우대 9.5%</option><option value="0">비과세 0%</option></select></div>
  </div>
  <div class="result">
    <dl>
      <dt>세전 이자</dt><dd id="dep-out-gross">–</dd>
      <dt>이자소득세</dt><dd id="dep-out-tax">–</dd>
      <dt>세후 이자</dt><dd id="dep-out-net">–</dd>
      <dt>실효 세후 수익률</dt><dd id="dep-out-rate">–</dd>
      <dt>만기 수령액</dt><dd id="dep-out-total" class="big">–</dd>
    </dl>
  </div>
</div>
<p class="muted">단리: 원금×연이율×기간. 월복리: 원금×((1+연이율/12)^개월−1). 금감원 화면의 세후이자(예시)는 세후이자율 반올림 때문에 수백 원 차이가 날 수 있습니다.</p>
</div>"""


def saving_calc_block() -> str:
    return """
<div class="card">
<h2>적금 만기 계산기</h2>
<div id="sav-calc" class="calc">
  <div>
    <div class="field"><label for="sav-monthly">월 납입액 (원)</label><input id="sav-monthly" inputmode="numeric" value="100000"></div>
    <div class="field"><label for="sav-rate">연이율 (%)</label><input id="sav-rate" type="number" step="0.01" value="6.00"></div>
    <div class="field"><label for="sav-months">기간 (개월)</label><select id="sav-months"><option>6</option><option selected>12</option><option>24</option><option>36</option></select></div>
    <div class="field"><label for="sav-method">이자 방식</label><select id="sav-method"><option value="simple">단리(정액적립식)</option><option value="compound">월복리</option></select></div>
    <div class="field"><label for="sav-tax">과세</label><select id="sav-tax"><option value="15.4">일반과세 15.4%</option><option value="9.5">세금우대 9.5%</option><option value="0">비과세 0%</option></select></div>
  </div>
  <div class="result">
    <dl>
      <dt>총 납입액</dt><dd id="sav-out-paid">–</dd>
      <dt>세전 이자</dt><dd id="sav-out-gross">–</dd>
      <dt>이자소득세</dt><dd id="sav-out-tax">–</dd>
      <dt>세후 이자</dt><dd id="sav-out-net">–</dd>
      <dt>만기 수령액</dt><dd id="sav-out-total" class="big">–</dd>
    </dl>
  </div>
</div>
<p class="muted">적금 단리는 매월 납입금이 남은 개월수만큼 예치되는 정액적립식 단순 계산(연 단위 비례)입니다. 금감원 예시와 ±20원 내외 차이가 날 수 있습니다.</p>
</div>"""


def build_head_extra(google_id: str = "", naver_id: str = "", adsense_client: str = "") -> str:
    """소유확인 메타·AdSense 스크립트를 한 덩어리 HTML 로 만든다."""
    parts = []
    if google_id:
        parts.append(f'<meta name="google-site-verification" content="{esc(google_id)}">')
    if naver_id:
        parts.append(f'<meta name="naver-site-verification" content="{esc(naver_id)}">')
    if adsense_client:
        parts.append(
            f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={esc(adsense_client)}" crossorigin="anonymous"></script>'
        )
    return "\n".join(parts)


def main(argv=None) -> int:
    global HEAD_EXTRA
    global BASE_PATH
    ap = argparse.ArgumentParser()
    ap.add_argument("--site-url", default="http://localhost:8000")
    ap.add_argument("--base-path", default=None, help="서브패스 배포 접두사 (미지정 시 --site-url 의 경로에서 자동 추출, 예: /geumri-oneul)")
    ap.add_argument("--google-verification", default=os.environ.get("GOOGLE_SITE_VERIFICATION", ""))
    ap.add_argument("--naver-verification", default=os.environ.get("NAVER_SITE_VERIFICATION", ""))
    ap.add_argument("--adsense-client", default=os.environ.get("ADSENSE_CLIENT", ""))
    args = ap.parse_args(argv)
    site_url = args.site_url.rstrip("/")
    if args.base_path is not None:
        BASE_PATH = "/" + args.base_path.strip("/") if args.base_path.strip("/") else ""
    else:
        _p = urlparse(site_url).path.strip("/")
        BASE_PATH = ("/" + _p) if _p else ""
    print(f"[build] BASE_PATH={BASE_PATH!r} site_url={site_url}")
    HEAD_EXTRA = build_head_extra(args.google_verification.strip(), args.naver_verification.strip(), args.adsense_client.strip())
    if HEAD_EXTRA:
        print("[build] head extras: " + ", ".join(
            x for x, on in (("google-site-verification", args.google_verification), ("naver-site-verification", args.naver_verification), ("adsense", args.adsense_client)) if on.strip()
        ))

    dep = json.loads((DATA / "deposits.json").read_text(encoding="utf-8"))
    sav = json.loads((DATA / "savings.json").read_text(encoding="utf-8"))
    captured = dep["meta"]["captured_at"]
    year = captured[:4]

    SITE.mkdir(parents=True, exist_ok=True)
    (SITE / "assets").mkdir(exist_ok=True)
    (SITE / "products").mkdir(exist_ok=True)
    (SITE / "guide").mkdir(exist_ok=True)

    (SITE / "assets" / "style.css").write_text(CSS.strip() + "\n", encoding="utf-8")
    (SITE / "assets" / "app.js").write_text(APP_JS.strip() + "\n", encoding="utf-8")

    top_dep = dep["items"][0]
    top_sav = sav["items"][0]
    faq = [
        ("예금 금리는 언제 기준인가요?", f"{captured} 금융감독원 금융상품한눈에 공개 조회 화면 기준입니다. 금리는 수시로 바뀌므로 가입 전 금융회사에서 확인해야 합니다."),
        ("세후 이자는 어떻게 계산하나요?", "이자소득 원천징수세 15.4%(소득세 14% + 지방소득세 1.4%)를 뺀 값입니다. 비과세·세금우대 상품은 과세 선택을 바꿔 계산할 수 있습니다."),
        ("단리와 복리는 무엇인가요?", "단리는 원금에만 이자가 붙고, 복리는 이자에 다시 이자가 붙습니다. 같은 금리라면 복리가 유리하지만 상품 조건이 다를 수 있습니다."),
        ("예금과 적금은 무엇이 다른가요?", "예금은 목돈을 한 번에 맡기고, 적금은 매월 일정 금액을 나눠 납입합니다. 목돈이 모자라면 적금이 현실적입니다."),
    ]
    faq_jsonld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq
        ],
    }
    site_jsonld = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": "금리오늘 (프로토타입)",
        "url": site_url,
        "description": "금감원 금융상품한눈에 공개 데이터로 만든 예금·적금 금리 순위와 이자 계산기",
    }

    body = f"""
<section class="hero"><div class="wrap">
  <span class="badge">기준일 {captured}</span><span class="badge">출처: 금감원 금융상품한눈에</span><span class="badge">자동 갱신 예정: 매일 07:30</span>
  <h1>오늘의 예금·적금 최고 금리</h1>
  <p>금융감독원 금융상품통합비교공시 공개 데이터 기준 · 12개월 · 은행+저축은행 · 가입대상 제한없음</p>
</div></section>
<main><div class="wrap">
  <div class="kpis">
    <div class="kpi"><div class="n">{top_dep['rate_pre']:.2f}%</div><div class="l">예금 최고 세전금리 · {esc(top_dep['bank'])}</div></div>
    <div class="kpi"><div class="n">{top_sav['rate_pre']:.2f}%</div><div class="l">적금 최고 세전금리 · {esc(top_sav['bank'])}</div></div>
    <div class="kpi"><div class="n">{dep['meta']['total_products_matching_conditions']:,}건</div><div class="l">조건 일치 정기예금 상품 수</div></div>
  </div>

  <div class="card">
    <h2>정기예금 금리 순위 (12개월)</h2>
    {ranking_table(dep['items'], 'deposit')}
    <p><a class="btn ghost" href="{bp('/deposit-calculator.html')}">예금 이자 계산기로 계산하기</a></p>
  </div>

  <div class="card">
    <h2>적금 금리 순위 (12개월 · 월 10만원)</h2>
    {ranking_table(sav['items'], 'savings')}
    <p><a class="btn ghost" href="{bp('/savings-calculator.html')}">적금 만기 계산기로 계산하기</a></p>
  </div>

  {deposit_calc_block()}
  {saving_calc_block()}

  <div class="card">
    <h2>자주 묻는 질문</h2>
    <ul class="faq">{''.join(f'<li><strong>{esc(q)}</strong><br>{esc(a)}</li>' for q, a in faq)}</ul>
    <p class="small"><a href="{bp('/guide/deposit-vs-savings.html')}">예금 vs 적금 차이 읽기</a> · <a href="{bp('/guide/interest-tax-15-4.html')}">이자소득세 15.4% 읽기</a></p>
  </div>

  <div class="notice">이 페이지는 프로토타입입니다. 기준일 {captured} 스냅샷이며, 실제 서비스에서는 금감원 오픈API로 매일 자동 갱신됩니다. 금리·우대조건은 가입 전 해당 금융회사에서 확인하세요.</div>
</div></main>
"""
    ld = json.dumps([site_jsonld, faq_jsonld], ensure_ascii=False)
    (SITE / "index.html").write_text(
        page(f"예금·적금 최고 금리 순위 ({captured} 기준) — 금리오늘", "금감원 금융상품한눈에 데이터 기준 정기예금·적금 최고 금리 순위와 예금/적금 이자 계산기. 12개월·은행+저축은행 조건, 세후 이자 표시.", body, site_url, "/index.html", ld),
        encoding="utf-8",
    )

    # 예금 계산기
    dep_body = f"""
<section class="hero"><div class="wrap"><span class="badge">기준일 {captured}</span><span class="badge">{year} 요율</span><h1>예금 이자 계산기 (세후)</h1><p>원금·기간·금리·과세를 넣으면 세후 이자와 만기 수령액을 계산합니다.</p></div></section>
<main><div class="wrap">
{deposit_calc_block()}
<div class="card"><h3>예금 최고 금리 상위 5</h3>{ranking_table(dep['items'][:5], 'deposit-top')}</div>
<p class="small"><a href="{bp('/index.html')}">← 금리 순위로</a></p>
</div></main>"""
    app_jsonld = json.dumps({"@context": "https://schema.org", "@type": "WebApplication", "name": "예금 이자 계산기", "applicationCategory": "FinanceApplication", "operatingSystem": "Web", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"}}, ensure_ascii=False)
    (SITE / "deposit-calculator.html").write_text(
        page("예금 이자 계산기 (세후) — 금리오늘", f"원금·기간·연이율·과세를 입력해 예금 세전·세후 이자와 만기 수령액을 계산. {year}년 이자소득세 15.4% 반영.", dep_body, site_url, "/deposit-calculator.html", app_jsonld),
        encoding="utf-8",
    )

    # 적금 계산기
    sav_body = f"""
<section class="hero"><div class="wrap"><span class="badge">기준일 {captured}</span><span class="badge">{year} 요율</span><h1>적금 만기 계산기 (세후)</h1><p>월 납입액·기간·금리·과세를 넣으면 만기 수령액을 계산합니다.</p></div></section>
<main><div class="wrap">
{saving_calc_block()}
<div class="card"><h3>적금 최고 금리 상위 5</h3>{ranking_table(sav['items'][:5], 'savings-top')}</div>
<p class="small"><a href="{bp('/index.html')}">← 금리 순위로</a></p>
</div></main>"""
    app_jsonld2 = json.dumps({"@context": "https://schema.org", "@type": "WebApplication", "name": "적금 만기 계산기", "applicationCategory": "FinanceApplication", "operatingSystem": "Web", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"}}, ensure_ascii=False)
    (SITE / "savings-calculator.html").write_text(
        page("적금 만기 계산기 (세후) — 금리오늘", "월 납입액·기간·연이율을 입력해 적금 세전·세후 이자와 만기 수령액을 계산. 단리 정액적립식·월복리 지원.", sav_body, site_url, "/savings-calculator.html", app_jsonld2),
        encoding="utf-8",
    )

    # 가이드 2편
    g1 = f"""
<section class="hero"><div class="wrap"><span class="badge">가이드</span><h1>예금과 적금, 무엇이 다를까</h1><p>기준일 {captured} · 금리오늘</p></div></section>
<main><div class="wrap"><div class="card">
<h2>한 줄 요약</h2>
<p><strong>예금</strong>은 목돈을 한 번에 맡기는 상품, <strong>적금</strong>은 매월 일정 금액을 나눠 넣는 상품입니다. 같은 이름의 금리라도 이자를 받는 방식(단리·복리)과 우대조건이 다르면 실제 수령액이 달라집니다.</p>
<h3>예금</h3>
<p>1,000만 원을 연 4.20% 12개월 단리로 맡기면 세전 이자는 420,000원, 15.4% 과세 후 세후 이자는 약 355,320원입니다. <a href="{bp('/deposit-calculator.html')}">예금 이자 계산기</a>에서 조건을 바꿔 볼 수 있습니다.</p>
<h3>적금</h3>
<p>월 10만 원씩 12개월 연 6.00% 정액적립식 단리라면 세전 이자는 약 390,000원(납입금 120만 원 기준), 세후 이자는 약 330,000원 수준입니다. <a href="{bp('/savings-calculator.html')}">적금 만기 계산기</a>로 계산해 보세요.</p>
<h3>비교할 때 꼭 볼 것</h3>
<ul><li>기본금리와 <strong>최고 우대금리</strong>를 구분</li><li>이자 방식(단리/복리)</li><li>가입 대상·가입 방법(온라인·영업점)</li><li>예금자보호 한도(1인 5천만 원)와 중도해지 이율</li></ul>
<p class="small"><a href="{bp('/index.html')}">← 금리 순위로</a></p>
</div></div></main>"""
    (SITE / "guide" / "deposit-vs-savings.html").write_text(
        page("예금과 적금 차이 — 금리오늘", "예금과 적금의 차이, 단리·복리, 우대금리, 세후 이자를 예시 금리로 정리.", g1, site_url, "/guide/deposit-vs-savings.html"),
        encoding="utf-8",
    )
    g2 = f"""
<section class="hero"><div class="wrap"><span class="badge">가이드</span><h1>이자소득세 15.4%와 세후 이자</h1><p>기준일 {captured} · 금리오늘</p></div></section>
<main><div class="wrap"><div class="card">
<h2>세율</h2>
<p>이자소득에는 소득세 14%와 지방소득세 1.4%를 합한 <strong>15.4%</strong>가 원천징수됩니다. 세금우대·비과세 상품은 적용 세율이 다르며, 가입 요건을 확인해야 합니다.</p>
<h2>계산 예시</h2>
<p>원금 1,000만 원, 연 4.20%, 12개월, 단리: 세전 이자 420,000원 → 세금 64,680원 → 세후 이자 355,320원 → 만기 수령액 10,355,320원.</p>
<p>같은 조건 월복리: 세전 이자 약 428,180원 → 세후 약 362,240원 → 만기 수령액 약 10,362,240원.</p>
<h2>직접 계산</h2>
<p><a class="btn" href="{bp('/deposit-calculator.html')}">예금 이자 계산기</a> <a class="btn ghost" href="{bp('/savings-calculator.html')}">적금 만기 계산기</a></p>
<p class="small"><a href="{bp('/index.html')}">← 금리 순위로</a></p>
</div></div></main>"""
    (SITE / "guide" / "interest-tax-15-4.html").write_text(
        page("이자소득세 15.4% 계산 방법 — 금리오늘", "이자소득 원천징수 15.4%가 세후 이자에 어떻게 반영되는지 계산 예시로 설명.", g2, site_url, "/guide/interest-tax-15-4.html"),
        encoding="utf-8",
    )

    # 상품 상세 페이지 (프로그램 매틱)
    def product_page(it: dict, kind: str) -> str:
        is_dep = kind == "deposit"
        cond = "1,000만원 · 12개월 · 단리/월복리" if is_dep else "월 10만원 · 12개월 · 정액적립식"
        interest_fss = it.get("interest_after_tax_fss")
        if is_dep:
            _calc = after_tax_deposit(10_000_000, it["rate_pre"], 12, it["interest_method"])
        else:
            _calc = after_tax_saving(100_000, it["rate_pre"], 12, it["interest_method"])
        interest_calc = it.get("calc_after_tax_interest") or _calc["interest_after_tax"]
        title = f"{it['bank']} {it['product']} — 금리 {it['rate_pre']:.2f}% ({'정기예금' if is_dep else '적금'})"
        p_body = f"""
<section class="hero"><div class="wrap"><span class="badge">기준일 {captured}</span><span class="badge">{'정기예금' if is_dep else '적금'}</span><h1>{esc(it['bank'])} <small style="font-weight:400">{esc(it['product'])}</small></h1><p>{cond} 기준 금리 {it['rate_pre']:.2f}% · 이자방식 {esc(it['interest_method'])}</p></div></section>
<main><div class="wrap"><div class="card">
<h2>기본 정보</h2>
<table style="min-width:0"><tbody>
<tr><th>금융회사</th><td>{esc(it['bank'])}</td></tr>
<tr><th>상품명</th><td>{esc(it['product'])}</td></tr>
<tr><th>이자 방식</th><td>{esc(it['interest_method'])}</td></tr>
<tr><th>세전 금리 (12개월)</th><td class="rate" style="text-align:left">{it['rate_pre']:.2f}%</td></tr>
<tr><th>최고 우대금리</th><td>{it['max_rate']:.2f}%</td></tr>
<tr><th>세후 이자율(단순 환산)</th><td>{it['rate_after_tax']:.2f}%</td></tr>
<tr><th>세후 이자 (금감원 표시 예시)</th><td>{krw(interest_fss) if interest_fss is not None else '-'}원</td></tr>
<tr><th>세후 이자 (자체 계산)</th><td>{krw(interest_calc)}원</td></tr>
<tr><th>가입 대상</th><td>{esc(it.get('join_target',''))}</td></tr>
<tr><th>문의</th><td>{esc(it.get('contact',''))}</td></tr>
</tbody></table>
<p class="muted">출처: 금융감독원 금융상품통합비교공시 금융상품한눈에 ({captured} 조회). 실제 우대조건·가입 가능 여부는 해당 금융회사에 문의하세요.</p>
<p><a class="btn" href="{bp(f"{'deposit' if is_dep else 'savings'}-calculator.html")}">이 금리로 직접 계산하기</a></p>
<p class="small"><a href="{bp('/index.html')}">← 전체 순위로</a></p>
</div></div></main>"""
        return page(title, f"{it['bank']} {it['product']} {('정기예금' if is_dep else '적금')} 금리 {it['rate_pre']:.2f}%, 세후 이자 {krw(interest_calc)}원 ({cond}). {captured} 금감원 금융상품한눈에 기준.", p_body, site_url, f"/products/{it['id']}.html")

    for it in dep["items"]:
        (SITE / "products" / f"{it['id']}.html").write_text(product_page(it, "deposit"), encoding="utf-8")
    for it in sav["items"]:
        (SITE / "products" / f"{it['id']}.html").write_text(product_page(it, "saving"), encoding="utf-8")

    # sitemap / rss / robots
    # 기본 가이드 2편 + 사용자가 site/guide/ 에 추가로 넣은 가이드 HTML(예: 프롬프트로 만든 10편)도 자동 포함
    guides = ["/guide/deposit-vs-savings.html", "/guide/interest-tax-15-4.html"]
    for _p in sorted((SITE / "guide").glob("*.html")):
        _rel = f"/guide/{_p.name}"
        if _rel not in guides:
            guides.append(_rel)
    paths = ["/index.html", "/deposit-calculator.html", "/savings-calculator.html"] + guides
    paths += [f"/products/{it['id']}.html" for it in dep["items"] + sav["items"]]
    today = dt.date.today().isoformat()
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for p in paths:
        sm.append(f"  <url><loc>{site_url.rstrip('/')}{p}</loc><lastmod>{captured}</lastmod></url>")
    sm.append("</urlset>")
    (SITE / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf-8")
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {site_url.rstrip('/')}/sitemap.xml\n", encoding="utf-8")

    rss_items = []
    for it in dep["items"][:10]:
        rss_items.append(f"<item><title>{esc(it['bank'])} {esc(it['product'])} 예금 {it['rate_pre']:.2f}%</title><link>{site_url.rstrip('/')}/products/{it['id']}.html</link><guid>{site_url.rstrip('/')}/products/{it['id']}.html</guid><pubDate>{captured}</pubDate></item>")
    for it in sav["items"][:10]:
        rss_items.append(f"<item><title>{esc(it['bank'])} {esc(it['product'])} 적금 {it['rate_pre']:.2f}%</title><link>{site_url.rstrip('/')}/products/{it['id']}.html</link><guid>{site_url.rstrip('/')}/products/{it['id']}.html</guid><pubDate>{captured}</pubDate></item>")
    rss = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
<title>금리오늘 — 오늘의 예금·적금 최고 금리</title>
<link>{site_url.rstrip('/')}/index.html</link>
<description>금감원 금융상품한눈에 기준 정기예금·적금 최고 금리 ({captured})</description>
<lastBuildDate>{captured}</lastBuildDate>
{''.join(rss_items)}
</channel></rss>"""
    (SITE / "rss.xml").write_text(rss, encoding="utf-8")

    print(f"[build] {len(paths)} pages -> {SITE}")
    print(f"[build] 기준일 {captured} / 예금 {len(dep['items'])}건 / 적금 {len(sav['items'])}건 / today {today}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
