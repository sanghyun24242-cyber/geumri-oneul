# 배포 체크리스트 — 금리오늘 (예·적금 금리 비교 + 이자 계산기)

> **목적**: 사용자가 딱 한 번, 순서대로 클릭·인증·등록만 하면 매일 자동 갱신·배포가 돌게 만드는 원샷 체크리스트.
> 작성 2026-12-30 · 이 문서의 모든 링크·약관 원문은 2026-12-30에 직접 확인한 것. 화면 메뉴 이름은 시점에 따라 조금 다를 수 있다.
> 표기: `[확인]` = 이번에 원문/화면에서 직접 확인 · `[미확인]` = 확인 못 함 · `[추정]` = 확인된 값으로 추정.

---

## 0. 한눈에 — 이미 끝난 것 vs 사용자가 클릭할 것

### 이미 만들어 둔 것 (사용자는 안 해도 됨)

| 파일 | 역할 |
|---|---|
| `.github/workflows/daily-update.yml` | 매일 07:30 KST(UTC 22:30) 자동 + 수동 실행. 수집 → 테스트 → 빌드 → (Cloudflare 시크릿 있으면) 배포. 실패하면 직전 `site/`·`data/` 복원 + 배포 건너뜀(기존 사이트 유지) |
| `collector/fetch_fss.py` | 금감원 오픈API 수집기. `FINLIFE_API_KEY` 인식, 키 없으면 `--require-key`로 실패(exit 3), 수집·검증 실패 시 기존 `data/*.json` 보존(exit 2), 원자적 저장, 로그에 키 마스킹 |
| `builder/build_site.py` | `data/*.json` → `site/` 정적 HTML 25쪽 + sitemap·rss. 환경변수만 넣으면 구글·네이버 소유확인 메타와 AdSense 코드가 전 페이지 `<head>`에 자동 삽입. `site/guide/`에 추가한 가이드 HTML도 사이트맵에 자동 포함 |
| `tests/test_calc.py` | 계산식 8건(금감원 표시값 대조) — 8/8 통과 |
| `tests/test_fetch_guard.py` | 수집 실패 시 데이터 보존·부분 반영 금지·키 마스킹 등 16항목 통과 |
| `.env.example` / `.gitignore` | 로컬 실행용 환경변수 예시 / 비밀값(`.env`) 커밋 차단 |
| `run.sh` | 로컬 1줄 실행: 수집 → 테스트 → 빌드 (`.env` 있으면 자동 로드) |

### 사용자가 직접 클릭할 것 (필수 4단계, 총 45~70분 · 비용 0원)

| 단계 | 할 일 | 예상 시간 | 비용 |
|---|---|---|---|
| 1 | 금감원 금융상품한눈에 **오픈API 인증키 신청** | 10분 | 0원 |
| 2 | **GitHub 비공개 저장소** 만들고 코드 올리기 + **Secrets 3개**(`FINLIFE_API_KEY`, `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`) | 15~20분 | 0원 |
| 3 | **Cloudflare Pages** 프로젝트 만들고 API 토큰 발급 → 첫 배포 확인 (선택: 도메인 구매) | 15~20분 (+도메인 10분) | 0원 (도메인 사면 연 1~2만 원대) |
| 4 | **네이버 서치어드바이저 · 구글 서치콘솔 · 구글 애드센스** 등록 | 20~30분 (애드센스 심사는 별도 1일~2주) | 0원 |
| (선택) 5 | ChatGPT/Claude 유료 웹 구독으로 **가이드 글 10편** 업그레이드 | 1~2시간 (복붙) | 구독료 별도 |

> **먼저 읽을 것**: 아래 1장(약관 확인)에서 "확인 필요"로 표시한 항목이 하나 있다(제9조 3항 저장 제한 조항). 인증키 신청 전에 한 번 읽어 보길 권한다.

---

## 1. 약관 확인 결과 (금감원 금융상품한눈에 오픈API)

- 확인한 원문: **금융상품통합비교공시시스템 오픈 API 서비스 이용약관**(제정 2016-01-03) — 인증키 신청 화면에 전문 게시
  `https://finlife.fss.or.kr/finlife/api/finlifeApiKey/list.do?menuNo=700034` (2026-12-30 조회 `[확인]`)
- 오픈API 소개(8종 목록): `https://finlife.fss.or.kr/finlife/main/contents.do?menuNo=700029` `[확인]`

### 1-1. `[확인]` 약관 원문에서 직접 확인한 사실

| 조항 | 원문 요지 | 우리 사이트에 대한 뜻 |
|---|---|---|
| 제9조 4항 | "API 이용자가 API 서비스를 통해 제공받은 정보를 사용하여 **화면을 제작한 경우**, 해당 화면에 **'금융상품통합비교공시시스템(금융감독원) 금융회사 상품정보'**를 사용한 결과임을 명시해야 합니다" | **화면 제작이 전제된 조항** = 금리표 화면을 만드는 것 자체는 약관이 상정하고 있음. 출처 문구를 정확히 그대로 넣어야 함 → **모든 페이지 footer에 이미 반영 완료**(아래 1-3) |
| 제9조 3항 | "API 서비스를 통하여 **실시간으로 제공되는 정보를 이용자의 서비스와 연동할 수 있을 뿐이며, 정보를 복제 또는 저장하거나 전송할 수 없습니다**" | ⚠️ 우리 구조(매일 1회 API에서 읽어 `data/*.json` 스냅샷으로 **저장** 후 정적 HTML 생성)와 **긴장 관계**. 아래 1-2 참고 |
| 제6조 2항 | 정보에 다른 내용을 삽입·수정하여 왜곡 금지, URL 등 정보 내용 임의 변조 금지 | 금리·상품명·조건을 원문 그대로 표시(우리 사이트는 가공 없이 표시, 세후 이자만 "계산값"으로 라벨 구분) — 현 구조 유지 |
| 제7조 4항 | 이용형태 "개인"은 **1일 조회 수 10,000건** 제한 | 우리 수집은 하루 10회 안팎 호출 — 여유 있음 |
| 제7조 5항 | "법인(단체)"는 조회 수 제한 없는 대신 **IP 주소 제한** | GitHub Actions는 IP가 매번 바뀜 → **이용형태는 "개인"으로 신청**하는 게 안전 `[추정: 법인으로 신청하면 러너 IP 제한에 걸릴 수 있음]` |
| 제7조 6항 | 인증키는 **12개월간 미사용 시 사전 공지 없이 삭제** | 매일 자동 실행이라 해당 없음. 단 장기 중단되면 키 재발급 필요 |
| 제5조 1·2항 | 1인 **1개 키만**, 제3자 양도·공유 금지 | 키는 GitHub Secret에만. 코드·문서·캡처에 넣지 말 것 |
| 전체 조항 | **"상업적 이용 금지", "광고 수익 금지" 같은 문구는 약관 어디에도 없음** `[확인: 약관 전문 1~11조 검색]` | 광고(AdSense)를 붙이는 것을 약관이 직접 막고 있지는 않음. 단 아래 1-2의 3항 해석은 별개 |

### 1-2. `[미확인]` — 신청 전에 확인해 두면 깔끔한 것 (1가지)

**제9조 3항(복제·저장·전송 금지)과 우리의 "매일 1회 수집 → JSON 저장 → 정적 HTML" 구조의 관계**
약관 문언만으로는 "일 1회 받아서 정적 HTML로 화면을 만드는 것"이 3항 위반인지 단정할 수 없다. 4항이 "화면을 제작한 경우"를 전제하므로 화면 제작 자체는 허용으로 읽히지만, 3항의 "저장할 수 없습니다"가 우리의 일일 스냅샷 JSON 저장을 가리킬 수도 있다. `[미확인]`

- **확인 방법(권장, 5분)**: 금감원 콜센터 **1332** 또는 인증키 신청 화면의 문의처에 아래 문구를 그대로 물어본다.
  > "금융상품한눈에 오픈API로 정기예금·적금 정보를 하루 1회 조회해서, 제 웹사이트의 금리 비교 화면(정적 페이지)을 만들고 매일 갱신하려고 합니다. 화면에 '금융상품통합비교공시시스템(금융감독원) 금융회사 상품정보' 출처를 표시합니다. 약관 제9조 3항의 '저장' 제한이 이런 일 1회 갱신·화면 게시에도 적용되는지, 아니면 실시간 연동만 허용되는 것인지 확인 부탁드립니다. 광고(애드센스)를 붙여도 되는지도 함께 알려주세요."
- **신청 화면의 "사용용도" 칸에는 사실대로**: "예금·적금 금리 비교 및 이자 계산기 웹사이트 운영(매일 1회 데이터 갱신, 출처 표시)". 숨기지 말고 그대로 적는 게 제6조·제8조 리스크를 줄인다.
- 만약 "저장은 안 된다"고 답하면 대안: (a) 배포 시점에 API를 호출해 빌드하고 저장소에는 결과 HTML만 남김(현 구조와 사실상 동일하나 JSON 스냅샷 파일을 커밋하지 않는 형태), (b) 데이터 제공처를 공공데이터포털(data.go.kr)의 별도 금융 데이터로 교체 — 결정이 필요하면 피클에게 말하면 된다.

### 1-3. `[확인]` 우리 코드에 이미 반영한 약관 대응

- footer 출처 문구를 약관 제9조 4항의 **정확한 문구** “금융상품통합비교공시시스템(금융감독원) 금융회사 상품정보”로 수정 → 25쪽 전부 반영 확인.
- "정보 제공 목적, 가입·투자 권유 아님, 예금자보호 한도 별도 확인, 세율 15.4% 가정" 고지 footer 유지.
- `[미확인]` "상업적 이용(광고·제휴)에 대한 별도 허락 절차가 있는지" — 약관에는 그런 절차 조항이 없다. 위 1332 문의에 광고 여부를 함께 넣었다.
- `[추정]` data.go.kr의 공공데이터 "이용허락(제1유형 등)" 표시는 data.go.kr API에 붙는 것이고, `finlife.fss.or.kr` 직접 오픈API에는 금감원 약관이 적용되는 것으로 읽힌다. (공공데이터포털에 금융상품한눈에가 별도 등록돼 있는지는 확인하지 않음 `[미확인]`.)

---

## 2. STEP 1 — 금감원 오픈API 인증키 신청 (10분 · 무료)

1. `https://finlife.fss.or.kr` 접속 → 상단 **OPEN API** → **인증키 신청** (직행: `https://finlife.fss.or.kr/finlife/api/finlifeApiKey/list.do?menuNo=700034`)
2. **이용약관 + 개인정보 수집약관 동의** 체크
3. **이용형태: 개인** 선택 (1일 10,000건, IP 제한 없음 — 법인은 IP 제한이 있어 GitHub Actions와 안 맞음)
4. **본인인증 · 이메일 인증** (인증코드 입력)
5. 입력 칸:
   - **사용용도**: `예금·적금 금리 비교 및 이자 계산기 웹사이트 운영(매일 1회 데이터 갱신, 출처 표시)`
   - **요청 IP**: 비워 두거나(개인은 IP 제한 없음) 칸이 필수면 `유동(클라우드 러너)` 로 기재. 막히면 1332 문의.
   - **사용 URL**: 아직 도메인이 없으면 Cloudflare Pages 주소를 예정대로 적거나 비워 둔다(필수 칸이면 `https://geumri-oneul.pages.dev`).
6. 신청 완료 → **가입한 이메일로 32자리 인증키**가 온다(메일함 확인). 이 값을 다음 단계에서 `FINLIFE_API_KEY` 로 넣는다.
7. (선택) 브라우저 주소창에 `https://finlife.fss.or.kr/finlifeapi/depositProductsSearch.json?auth=발급키&topFinGrpNo=020000&pageNo=1` 를 붙여 넣어 `"err_cd":"000"` 이 보이면 키가 살아 있는 것 `[추정: 표준 응답 형식 기준]`.

> 키는 비밀번호처럼 다루세요. 메신저·메모·스크린샷·깃허브 코드에 남기지 말고 GitHub Secret에만.

---

## 3. STEP 2 — GitHub 비공개 저장소 + Secrets 3개 (15~20분 · 무료)

### 3-1. 저장소 만들기
1. `https://github.com/new`
2. Repository name: `geumri-oneul` (아무 이름 가능) · **Private** 선택 · Create repository

### 3-2. 이 폴더 올리기 (터미널에 아래 그대로 복붙, `<내계정>`만 치환)
```bash
cd work/auto-bup/01-deposit-rates-prototype
git init -b main
git add .
git commit -m "init: 금리오늘 배포 패키지"
git remote add origin https://github.com/<내계정>/geumri-oneul.git
git push -u origin main
```
- `.gitignore`가 `.env`(비밀값)를 막고, `.github/workflows/daily-update.yml`까지 그대로 올라간다.
- GitHub 화면 웹 업로드(Add file → Upload files)로도 되지만 **숨은 폴더 `.github`가 빠질 수 있어** git 명령을 권장.

### 3-3. Secrets 3개 등록 — Settings → Secrets and variables → Actions
**Repository secrets** (New repository secret) 3개:

| 이름 | 값 | 어디서 |
|---|---|---|
| `FINLIFE_API_KEY` | STEP 1에서 받은 32자리 키 | 금감원 메일 |
| `CLOUDFLARE_API_TOKEN` | STEP 3에서 만드는 API 토큰 | Cloudflare |
| `CLOUDFLARE_ACCOUNT_ID` | STEP 3의 Account ID (32자리 hex) | Cloudflare |

**Repository variables** (같은 화면의 Variables 탭, 선택이지만 권장):

| 이름 | 값 | 비고 |
|---|---|---|
| `SITE_URL` | `https://geumri-oneul.pages.dev` (도메인 사면 `https://내도메인`) | canonical·sitemap·RSS 주소 |
| `CF_PAGES_PROJECT` | `geumri-oneul` | Pages 프로젝트 이름과 같게 (안 넣으면 기본값 geumri-oneul) |
| `NAVER_SITE_VERIFICATION` | 네이버 소유확인 **content 값만** | STEP 4에서 |
| `GOOGLE_SITE_VERIFICATION` | 구글 소유확인 **content 값만** | STEP 4에서 |
| `ADSENSE_CLIENT` | `ca-pub-0000000000000000` 형식 | STEP 4에서 |

### 3-4. 첫 실행(수동)
- GitHub 저장소 → **Actions** → 왼쪽 `daily-update` → **Run workflow** → `skip_collect`는 그대로(false) → Run workflow.
- 1~2분 뒤 초록불이면: 수집 → 테스트 → 빌드 통과. Summary에 "기준일 YYYY-MM-DD"가 찍힌다.
- Cloudflare Secrets를 아직 안 넣었으면 4) 배포 단계는 자동으로 건너뛴다(빌드까지만).
- 키 등록 전에 파이프라인만 먼저 보고 싶으면 `skip_collect`를 체크하고 실행.

---

## 4. STEP 3 — Cloudflare Pages 무료 연결 + (선택) 도메인 (15~20분)

1. `https://dash.cloudflare.com` 가입/로그인
2. **Account ID** 복사: Workers & Pages(또는 오른쪽 사이드바) → Account ID. → GitHub Secret `CLOUDFLARE_ACCOUNT_ID`에 등록
3. **Pages 프로젝트 만들기**: Workers & Pages → **Create** → **Pages** → **Upload assets**(Direct Upload) → 프로젝트 이름 `geumri-oneul` → 지금 폴더의 `site/` 를 통째로 끌어다 놓고 Deploy (첫 배포본. 이후 Actions가 매일 덮어씀)
4. **API 토큰 만들기**: 오른쪽 위 프로필 → **My Profile** → **API Tokens** → **Create Token** → **Custom token** →
   - 이름: `geumri-oneul-pages-deploy`
   - 권한: **Account · Cloudflare Pages · Edit**
   - Create Token → 나오는 토큰 복사 → GitHub Secret `CLOUDFLARE_API_TOKEN`에 등록
5. GitHub → Actions → `daily-update` → **Run workflow** → 4) 배포 단계가 실행되고 `https://geumri-oneul.pages.dev` 접속 확인.
6. **도메인 (선택)**: `.com` 연 1~2만 원대 (Cloudflare Registrar 또는 가비아 등 국내 등록기관). 산 뒤:
   - Cloudflare 대시보드에 도메인 추가 → 안내 DNS 설정
   - Pages 프로젝트 → **Custom domains** → **Set up a custom domain** → 도메인 입력
   - GitHub variable `SITE_URL`을 `https://내도메인`으로 바꾸고 Run workflow 한 번 (canonical·sitemap 주소 갱신)

> 참고: Cloudflare Pages 무료 플랜은 정적 사이트에 충분하다. 현재 빌드는 외부 패키지 없이 Python 표준 라이브러리만 쓴다.

---

## 5. STEP 4 — 검색·광고 등록 (20~30분)

### 5-1. 네이버 서치어드바이저
1. `https://searchadvisor.naver.com` → 로그인 → **웹마스터 도구** → **사이트 등록** → `https://geumri-oneul.pages.dev` (또는 내 도메인)
2. 소유확인 방법 **HTML 태그** 선택 → 복사된 `<meta name="naver-site-verification" content="여기값">` 에서 **content 값만** 복사 → GitHub variable `NAVER_SITE_VERIFICATION`에 넣고 Run workflow → 네이버로 돌아와 **소유확인** 클릭
3. **요청 → 사이트맵 제출**: `https://내주소/sitemap.xml` · **RSS 제출**: `https://내주소/rss.xml`

### 5-2. 구글 서치콘솔
1. `https://search.google.com/search-console` → **속성 추가** → URL 접두어에 `https://geumri-oneul.pages.dev` (도메인 있으면 도메인 속성도 가능)
2. 소유확인 **HTML 태그** → content 값만 → GitHub variable `GOOGLE_SITE_VERIFICATION` → Run workflow → **확인**
3. **색인 생성 → Sitemaps**: `sitemap.xml` 제출. URL 검사에서 `/index.html` 색인 요청.

### 5-3. 구글 애드센스
1. `https://adsense.google.com` → **사이트** → 새 사이트 → 내 주소 입력 → 코드 받기
2. 받은 코드에서 `ca-pub-숫자` 부분만 복사 → GitHub variable `ADSENSE_CLIENT` → Run workflow (전 페이지 `<head>`에 코드 자동 삽입)
3. 애드센스 화면에서 **검토 요청**. 심사 1일~2주.
4. 승인 전 준비물(중요): **개인정보처리방침/광고·제휴 고지 페이지**, 가이드 글 10편 이상(STEP 5), 문의처. — 이 페이지 추가는 피클에게 "애드센스 승인용 개인정보처리방침·고지 페이지 만들어줘"라고 하면 된다.
5. 유의: 금리·금융 콘텐츠는 "투자 권유 아님, 정보 제공" 고지가 이미 footer에 있다. 도박·대출 유도 등 정책 위반 표현은 넣지 않는다.

---

## 6. STEP 5 — 가이드 글 10편 프롬프트 (ChatGPT/Claude 유료 웹 구독, 1~2시간)

유료 웹 구독(ChatGPT Plus / Claude Pro 등, 월 $20 수준 `[미확인: 요금은 시점 변동]`)에서 아래 프롬프트를 **주제만 바꿔 10번** 복붙하면 된다. 결과 HTML을 `site/guide/<영문슬러그>.html`로 저장 → git add/commit/push → 다음 Actions 실행 때 자동 배포되고 **사이트맵에도 자동 포함**된다(`build_site.py`가 `site/guide/*.html`를 스캔).

### 6-1. 추천 주제 10개
| # | 주제 | 슬러그 예시 |
|---|---|---|
| 1 | 예금 금리 높은 은행 고르는 법 (기본금리 vs 우대금리) | `best-deposit-bank.html` |
| 2 | 예금 vs 적금, 목돈·목표별 유리한 선택 | `deposit-vs-savings-2.html` |
| 3 | 이자소득세 15.4% 완전 정리 (세금우대 9.5%·비과세 비교) | `interest-tax-complete.html` |
| 4 | 세금우대저축·비과세종합저축 조건 정리 | `tax-free-savings.html` |
| 5 | 예금자보호 한도 5천만 원, 초과하면 어떻게 하나 | `deposit-insurance-50m.html` |
| 6 | 단리 vs 복리, 같은 금리면 얼마나 차이 나나 | `simple-vs-compound.html` |
| 7 | 정액적립식 vs 자유적립식 적금 차이 | `installment-types.html` |
| 8 | 적금 중도해지 이율 — 깨면 얼마나 손해인가 | `early-termination.html` |
| 9 | 우대금리 조건 체크리스트 (급여이체·카드·앱 가입) | `preferential-rate-checklist.html` |
| 10 | 12개월 vs 24개월 vs 36개월, 기간별 금리 비교 | `term-comparison.html` |

### 6-2. 복붙 프롬프트 (주제만 바꿔 사용)

```text
너는 한국 예금·적금 정보 사이트 "금리오늘"의 편집자다. 아래 조건으로 가이드 글 1편을 완성된 HTML 파일 하나로 출력해라(설명 문장 없이 HTML만).

[주제] 예금 금리 높은 은행 고르는 법 (기본금리 vs 우대금리)
[파일명] best-deposit-bank.html
[독자] 20~50대 직장인·주부, 예금·적금을 처음 비교해 보는 사람
[분량] 본문 한국어 1,800~2,500자, H2 3~5개, 표 1개 이상, 체크리스트 목록 1개

[반드시 지킬 것]
- 모든 HTML은 lang="ko", <head>에 charset/viewport/title/description/canonical("/guide/파일명"), stylesheet href="/assets/style.css" 를 포함하고, 본문은 <header class="site"><div class="wrap"><a class="logo" href="/index.html">금리오늘</a></div></header> 아래 <main><div class="wrap"><div class="card"> 안에 넣어라. 그 외 CSS는 새로 만들지 말고 style.css 클래스(card, muted, notice, small, table)만 써라.
- 세율은 이자소득 원천징수 15.4%(소득세 14% + 지방소득세 1.4%)로 계산 예시를 들어라.
- 특정 은행·상품을 가입 권유하듯 쓰지 말고, 확인된 제도·세율만 사실로 서술해라. 확인하지 않은 숫자(은행별 최신 금리 등)는 절대 지어내지 말고 "가입 전 해당 금융회사와 금융감독원 금융상품한눈에에서 확인"이라고 써라.
- 글 끝에 다음 고지 문단을 반드시 넣어라: "이 글은 정보 제공 목적이며 특정 금융상품의 가입·투자를 권유하지 않습니다. 금리·우대조건은 가입 전 해당 금융회사에서 확인하세요."
- 내부 링크로 /index.html, /deposit-calculator.html, /savings-calculator.html 중 관련 있는 것 2개 이상을 자연스럽게 넣어라.
- 제목(<title>)은 60자 이내, description은 150자 이내.
```

### 6-3. 받은 글 검수 3가지만
- [ ] 숫자(세율·예시 이자)가 15.4% 기준과 맞는가 → 틀리면 `/deposit-calculator.html` 값과 대조
- [ ] 없는 은행 금리·순위를 지어내지 않았는가
- [ ] "투자 권유 아님" 고지 문단이 들어갔는가

---

## 7. 매일 자동으로 돌아가는 일 (참고)

1. **07:30 KST** (UTC 22:30) GitHub Actions 실행 — `daily-update.yml`
2. `fetch_fss.py --require-key`: 금감원 API에서 정기예금·적금(은행+저축은행) 수집 → 검증(건수 3건 이상, 금리 0~20%) → `data/deposits.json`, `data/savings.json` 원자적 교체
3. `test_calc.py`(8건) + `test_fetch_guard.py`(16항목) 통과 확인
4. `build_site.py`: `site/` 25쪽 + sitemap·rss·robots 재생성 (기준일·금리 자동 반영)
5. Cloudflare 시크릿이 있으면 `site/`를 Cloudflare Pages에 배포
6. **어느 단계든 실패하면**: 그 자리에서 멈추고 → 직전 `site/`·`data/` 복원 → 배포 단계 건너뜀 → **이미 배포된 사이트는 그대로 유지**. Actions 화면 빨간 X와 로그의 `[FAIL]` 줄이 원인.

수동으로 다시 돌릴 때: GitHub → Actions → daily-update → Run workflow.

---

## 8. 최종 체크리스트 (여기까지 오면 끝)

- [ ] 금감원 인증키 발급 (`FINLIFE_API_KEY`)
- [ ] (권장) 1332 문의 또는 사용용도 사실 기재
- [ ] GitHub Private 저장소 생성 + 코드 push
- [ ] Secrets 3개: `FINLIFE_API_KEY`, `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`
- [ ] Variables: `SITE_URL` (도메인 있으면 도메인 주소)
- [ ] Cloudflare Pages 프로젝트 `geumri-oneul` 생성
- [ ] Actions 수동 실행 → 초록불 + 배포 주소 접속 확인
- [ ] 네이버 서치어드바이저 등록 + sitemap/rss 제출
- [ ] 구글 서치콘솔 등록 + sitemap 제출
- [ ] (선택) 도메인 구매 + Custom domain 연결 + `SITE_URL` 갱신
- [ ] (선택) 애드센스 코드 variable 등록 + 검토 요청
- [ ] (선택) 가이드 글 10편 추가 + 개인정보처리방침/고지 페이지

---

## 9. 미확인·주의 사항 (솔직히)

- `[미확인]` 금감원 오픈API 실제 호출 성공 응답 — 인증키가 없어 아직 못 했다. 키를 넣고 처음 Actions를 돌릴 때 첫 `[ok] deposit: ...` 줄로 확인된다. 실패하면 로그의 `[FAIL]` 메시지(키는 `auth=***`로 가려져 있다)를 피클에게 전달하면 코드를 조정한다.
- `[미확인]` GitHub Actions 러너에서 `finlife.fss.or.kr` 접속 가능 여부 — 이 작업 환경 셸에서는 접속이 막혀 있었다(브라우저로는 조회됨). Actions에서 안 되면 대안: 사용자 PC/한국 VPS cron으로 `run.sh` 실행 후 `data/`를 커밋, 또는 수집만 별도로 돌리는 방식으로 조정. 첫 실행 로그로 바로 판명된다.
- `[미확인]` 약관 제9조 3항의 "저장" 조항이 일 1회 스냅샷 방식에 적용되는지 → 1-2의 문의 문구로 확인 권장.
- `[미확인]` 애드센스 승인 가능성·RPM은 사이트 품질과 심사 시점에 따라 달라진다(기획서에 보수적 추정 있음).
- `[미확인]` Cloudflare·GitHub·네이버·구글 화면 메뉴 이름과 무료 한도는 시점에 따라 조금씩 바뀐다. 링크가 안 맞으면 해당 서비스 첫 화면에서 검색어로 찾으면 된다.
- 보안: `.env`는 `.gitignore`에 들어 있다. GitHub Secret은 저장 후 값을 다시 볼 수 없으니 발급처에서 다시 복사해야 한다.
