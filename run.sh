#!/usr/bin/env bash
# 일일 자동 갱신 파이프라인 (수집 → 계산식·안전장치 테스트 → 정적 사이트 빌드)
# 사용: ./run.sh   (SITE_URL 환경변수로 도메인 지정, .env 파일이 있으면 자동으로 읽는다)
# cron 예시 (매일 07:30 KST): 30 7 * * * cd /path/to/01-deposit-rates-prototype && SITE_URL=https://your-domain ./run.sh >> logs/cron.log 2>&1
# GitHub Actions 에서는 .github/workflows/daily-update.yml 이 같은 단계를 직접 실행한다.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p logs

# 로컬에서 .env 를 쓸 때 (GitHub Actions 에서는 Secrets/Variables 가 환경변수로 들어옴)
if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a
fi

echo "[$(date '+%F %T')] collect start (FINLIFE_API_KEY set: ${FINLIFE_API_KEY:+yes}${FINLIFE_API_KEY:-no})"
python3 collector/fetch_fss.py

echo "[$(date '+%F %T')] tests"
python3 tests/test_calc.py
python3 tests/test_fetch_guard.py

echo "[$(date '+%F %T')] build start"
python3 builder/build_site.py --site-url "${SITE_URL:-http://localhost:8000}"

echo "[$(date '+%F %T')] done"
