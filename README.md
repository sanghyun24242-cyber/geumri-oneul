# 프로토타입 01 — 예금·적금 금리 자동 갱신 미니 사이트 ("금리오늘")

> 모델 ①(자동 갱신 니치 정보 사이트) 1순위 첫 실물 프로토타입.
> 외부 계정·결제·도메인 구매 없이 이 폴더만으로 동작한다.

## 1. 무엇이 동작하나 (2026-12-30 기준, 실제 데이터)

- `data/deposits.json`, `data/savings.json`: **금융감독원 금융상품통합비교공시 「금융상품한눈에」** 공개 조회 화면에서 2026-12-30에 직접 확인한 **실제 상위 10건 스냅샷**
  - 정기예금 조건: 1,000만 원 · 12개월 · 은행+저축은행 · 가입대상 제한없음 · 단리/복리 전체 → 조건 일치 **671건** 중 상위 10건
  - 적금 조건: 월 10만 원 · 12개월 · 은행+저축은행 · 가입대상 제한없음 · 정액/자유적립식 전체 · 단리/복리 전체 → 조건 일치 **416건** 중 상위 10건
  - 예: OK저축은행 OK e-안심앱플러스정기예금6 **4.20%** (세후이자 355,000원/복리 362,240원, 1,000만 원·12개월), 청주저축은행 단비 정기적금 **6.00%** (세후이자 33,020원/월 10만 원·12개월)
- `site/`: 빌드된 정적 HTML 25쪽
  - `/index.html` — 예금·적금 Top 10 표(단리/복리 필터), 요약 KPI, 예금·적금 계산기 2종, FAQ(FAQPage JSON-LD)
  - `/deposit-calculator.html`, `/savings-calculator.html` — 클라이언트 계산기 (단리/월복리, 과세 15.4%/9.5%/비과세 선택)
  - `/products/dep-01.html` ~ `dep-10`, `sav-01` ~ `sav-10` — 상품 상세 20쪽(프로그램 생성)
  - `/guide/deposit-vs-savings.html`, `/guide/interest-tax-15-4.html` — 가이드 2편(샘플)
  - `sitemap.xml`, `rss.xml`, `robots.txt`
- `collector/fetch_fss.py`: 금감원 오픈API 수집기 (`FINLIFE_API_KEY`, 예전 이름 `FSS_API_KEY`도 인식). 키 없으면 스냅샷 유지, 키 있으면 두 상품을 모두 받아 검증 후 `data/*.json` 원자적 교체. 실패 시 아무 파일도 쓰지 않음
- `builder/build_site.py`: 데이터 → 정적 사이트 생성기 (`--site-url`로 도메인 주입, 환경변수로 검색 소유확인 메타·AdSense 코드 자동 삽입)
- `tests/test_calc.py`: 계산식 8건을 금감원 화면 표시 예시값과 대조 (오차 허용 범위 포함)
- `tests/test_fetch_guard.py`: 수집 안전장치 16항목 (키 없음·수집 실패 시 데이터 보존, 부분 반영 금지, 원자적 저장, 키 마스킹)
- `.github/workflows/daily-update.yml`: 매일 07:30 KST 자동 수집→테스트→빌드→Cloudflare Pages 배포(조건부)
- `DEPLOY_CHECKLIST.md`: 사용자가 한 번에 순서대로 클릭·인증·등록만 하면 되는 원샷 체크리스트
- `.env.example` / `.gitignore`: 환경변수 예시 / 비밀값(`.env`) 커밋 차단

## 2. 파일 구조

```
work/auto-bup/01-deposit-rates-prototype/
├── README.md
├── DEPLOY_CHECKLIST.md         # ★ 사용자가 직접 할 클릭 순서(원샷) + 약관 확인 결과
├── .env.example                # 환경변수 예시 (복사해서 .env 로)
├── .gitignore                  # .env·로그 등 커밋 차단
├── .github/workflows/
│   └── daily-update.yml        # 매일 07:30 KST 자동 갱신 + 수동 실행 + Cloudflare Pages 배포
├── run.sh                      # 수집 → 테스트 → 빌드 (로컬/cron이 부를 스크립트)
├── data/
│   ├── deposits.json           # 스냅샷 + meta(출처·조건·기준일·건수)
│   └── savings.json
├── collector/
│   └── fetch_fss.py            # 금감원 FinLife API 수집 (FINLIFE_API_KEY)
├── builder/
│   └── build_site.py           # 정적 HTML/사이트맵/RSS 생성
├── tests/
│   ├── test_calc.py            # 계산식 대조 테스트
│   └── test_fetch_guard.py     # 수집 실패 시 데이터 보존 안전장치 테스트
└── site/                       # ← 생성 산출물 (브라우저로 열면 바로 동작)
    ├── index.html
    ├── deposit-calculator.html
    ├── savings-calculator.html
    ├── assets/style.css, app.js
    ├── guide/deposit-vs-savings.html, interest-tax-15-4.html
    ├── products/dep-01..10.html, sav-01..10.html
    ├── sitemap.xml, rss.xml, robots.txt
```

## 3. 데이터 출처 (확정)

| 항목 | 내용 |
|---|---|
| 원천 | 금융감독원 금융상품통합비교공시 **금융상품한눈에** (finlife.fss.or.kr) |
| 공개 화면 | 정기예금 `https://finlife.fss.or.kr/finlife/svings/fdrmDpst/list.do?menuNo=700002` · 적금 `https://finlife.fss.or.kr/finlife/svings/fdrmEnty/list.do?menuNo=700003` |
| 공식 오픈API (자동 수집용) | `https://finlife.fss.or.kr/finlifeapi/depositProductsSearch.json` · `https://finlife.fss.or.kr/finlifeapi/savingProductsSearch.json` (파라미터: `auth`=인증키(32자리), `topFinGrpNo`=권역코드, `pageNo`) |
| 권역 코드 | 020000 은행 · 030200 여신전문 · 030300 저축은행 · 050000 보험회사 · 060000 금융투자 |
| 인증키 | 금융상품한눈에 오픈API 메뉴에서 **무료** 신청(사용자 계정 필요). `FINLIFE_API_KEY` 환경변수로 넣는다(`FSS_API_KEY`도 호환) |
| 갱신 주기 | 공시는 월 단위(`dcls_month`)지만 월중에도 상품 추가·변경 → **매일 1회 수집** (07:30 KST 목표) |
| 세율 | 이자소득 원천징수 15.4% (소득세 14% + 지방소득세 1.4%); 계산기에서 9.5%/0% 선택 가능 |
| 라이선스 | 금감원 오픈API 이용약관 확인 결과는 `DEPLOY_CHECKLIST.md` 1장 참고. 제9조 4항 문구 “금융상품통합비교공시시스템(금융감독원) 금융회사 상품정보”를 전 페이지 footer에 표시함. 제9조 3항(복제·저장 금지) 해석은 신청 전 확인 포인트로 남김 |

## 4. 자동 실행 주기 · 명령

- 수동 1회 실행: `./run.sh` (`.env` 파일이 있으면 자동 로드)
- 수집만: `FINLIFE_API_KEY=xxxx python3 collector/fetch_fss.py --dry-run`
- CI용 검증: `FINLIFE_API_KEY=xxxx python3 collector/fetch_fss.py --require-key` (키 없으면 exit 3)
- 키 없이 검사: `python3 collector/fetch_fss.py --offline`
- 빌드: `python3 builder/build_site.py --site-url https://내도메인`
  - 선택 환경변수: `GOOGLE_SITE_VERIFICATION`, `NAVER_SITE_VERIFICATION`, `ADSENSE_CLIENT` → 전 페이지 `<head>`에 자동 삽입
- **GitHub Actions (권장)**: `.github/workflows/daily-update.yml` — 매일 07:30 KST(UTC `30 22 * * *`) + 수동 실행. 단계: checkout → 수집(`secrets.FINLIFE_API_KEY`) → 테스트 2종 → 빌드 → Cloudflare Pages 배포(`secrets.CLOUDFLARE_API_TOKEN`·`CLOUDFLARE_ACCOUNT_ID`가 있을 때만). 자세한 설정은 `DEPLOY_CHECKLIST.md`
- **cron (대안, 매일 07:30 KST)**:
  ```
  30 7 * * * cd /path/to/01-deposit-rates-prototype && SITE_URL=https://내도메인 ./run.sh >> logs/cron.log 2>&1
  ```
- 실패 시 동작: 수집이 실패하면(키 없음·네트워크·검증 실패) **기존 `data/*.json` 유지**하고 exit 2/3. 워크플로는 직전 `site/`·`data/`로 복원하고 배포를 건너뛰어 **이미 배포된 사이트를 유지**한다. (로컬 `run.sh`에서 키가 없으면 스냅샷 유지로 빌드까지 계속 진행)

## 5. 지금 이 환경에서 확인된 제약 (반드시 읽기)

1. **이 작업 환경의 셸에서는 `finlife.fss.or.kr` 접속이 막혀 있다** (curl 타임아웃). 그래서 이번 스냅샷은 같은 브라우저(한국 출구)로 공개 화면을 열어 표를 읽어 저장했다.
   - 공식 API가 같은 호스트(`finlife.fss.or.kr`)이므로, 자동 수집을 돌릴 서버/러너(예: GitHub Actions, Cloudflare Workers, 한국 VPS, 사용자 PC)에서 **먼저 접속이 되는지 1회 확인**해야 한다.
   - 접속이 안 되는 러너라면: (대안 A) 한국 VPS/사용자 PC cron으로 수집해 JSON만 저장소에 커밋, (대안 B) 브라우저가 접근 가능한 한국 리전 프록시 사용 — 둘 다 계정·비용 결정이 필요해 보류.
2. **인증키가 아직 없어서 실제 API 호출은 테스트하지 못했다.** 코드는 `result.baseList/optionList`(표준 응답)와 구 응답(`products/product/baseinfo/options`)을 모두 처리하도록 방어적으로 작성했다. 키 발급 후 `--dry-run`으로 1회 검증 필요.
3. 금감원 API의 정확한 필드명·에러코드(`err_cd`)·페이지 상한은 공개 문서 기준으로 작성했다. 실제 응답과 다르면 로그를 보고 조정한다.
4. 계산식은 금감원 화면 표시값과 대조해 **8건 모두 허용 오차 내 통과**했다(정기예금 단리 355,320 vs 표시 355,000 같은 표시 반올림 차이는 문서화).
5. 사이트 URL은 `--site-url`로 지정하는 플레이스홀더다. 도메인 구매 전에는 로컬 미리보기(`python3 -m http.server 8000 -d site`)로 확인한다.

## 6. 프로토타입 검증 결과 (실행 로그)

- `python3 collector/fetch_fss.py --offline` → deposits.json 10건, savings.json 10건 OK
- `python3 builder/build_site.py --site-url http://localhost:8000` → `[build] 25 pages`
- `python3 tests/test_calc.py` → **ALL PASS (8/8)** — 예금 단리 4.20% 계산 355,320 vs FSS 표시 355,000(diff 320, 표시 반올림), 예금 복리 4.20% 362,240 정확 일치, 적금 단리 5.00% 27,495 정확 일치, 적금 단리 6.00% 32,994 vs 33,020(diff 26), 적금 복리 4.50% 25,089 vs 25,056(diff 33)
- `python3 tests/test_fetch_guard.py` → **ALL PASS (16/16)** — 키 없음+`--require-key` exit 3, 수집 실패 exit 2·데이터 바이트 동일, 빈 응답 거부, 부분 실패 시 무저장, 정상 응답 원자적 저장(.tmp 없음), 오류 메시지 `auth=***` 마스킹
- `./run.sh` 종단 실행 → exit 0 (수집 skip → 테스트 2종 PASS → 25 pages build)
- 로컬 정적 서브 확인: `/index.html` 200, `/assets/app.js` 200, `/products/dep-01.html` 200

## 7. 이 프로토타입이 증명한 것 / 다음 단계

- 증명: (1) 금감원 공개 데이터로 **오늘 실제 금리**를 자동 반영하는 계산기·랭킹·상세 페이지가 돈다. (2) 데이터→페이지가 전부 프로그램 생성이라 종목·기간·은행별로 **페이지를 수백~수천 개로 늘리는 데 추가 제작 시간이 0에 가깝다.** (3) 정적 파일이라 호스팅 비용 0원(Cloudflare Pages), 계산은 브라우저에서 처리해 서버 없음.
- 다음 단계 (사용자가 직접 클릭): **`DEPLOY_CHECKLIST.md`를 위에서부터 순서대로**
  1. 금감원 API 키 발급 → GitHub Secret `FINLIFE_API_KEY` → 실제 수집 1회 검증 → 매일 07:30 자동
  2. GitHub private repo + Cloudflare Pages(무료) + 검색등록(구글·네이버) + AdSense 신청
  3. 가이드 글 10편 추가(프롬프트 첨부) → `site/guide/`에 넣으면 자동 배포·사이트맵 포함
  4. (수익화 2단계) 비교 제휴·광고 표시 정책 정리 — 반드시 출처 표기·투자 권유 아님 고지

## 8. 미리보기

```
python3 -m http.server 8000 -d site
# 브라우저: http://localhost:8000/index.html
```
