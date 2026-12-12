#!/usr/bin/env bash
# 송폼 트래커를 GitHub Pages에 배포한다.
#   사용: ./deploy.sh songform-tracker
#         ./deploy.sh seungmeenjeon-collab.github.io   (사용자 사이트: 자동 게시)
set -uo pipefail
REPO="${1:-songform-tracker}"
OWNER="seungmeenjeon-collab"
cd "$(dirname "$0")" || exit 1

echo "── 1) 원격 저장소 확인"
if ! gh api "repos/$OWNER/$REPO" >/dev/null 2>&1; then
  echo "!! 저장소 $OWNER/$REPO 를 볼 수 없습니다."
  echo "   - 저장소가 아직 없으면 GitHub에서 빈 public 저장소를 만들어야 합니다(앱 권한으로는 생성 불가)."
  echo "   - 이미 있는데 안 보이면 https://github.com/apps/pickle/installations/new 에서 저장소 접근을 추가하세요."
  exit 2
fi

echo "── 2) 푸시"
git remote remove origin >/dev/null 2>&1 || true
git remote add origin "https://github.com/$OWNER/$REPO.git"
git branch -M main
if ! git push -u origin main; then
  echo "   푸시가 거절되어 원격 내용을 합친 뒤 다시 시도합니다."
  git fetch origin main >/dev/null 2>&1 && git pull --no-rebase --no-edit origin main >/dev/null 2>&1
  if ! git push -u origin main; then
    echo "!! 푸시 실패. 앱의 Contents 쓰기 권한 또는 저장소 접근 범위를 확인하세요."
    exit 3
  fi
fi
gh api -X PATCH "repos/$OWNER/$REPO" -f default_branch=main >/dev/null 2>&1 || true

echo "── 3) GitHub Pages 설정"
if gh api "repos/$OWNER/$REPO/pages" >/dev/null 2>&1; then
  echo "Pages가 이미 켜져 있습니다."
else
  if gh api -X POST "repos/$OWNER/$REPO/pages" -f build_type=legacy \
        -f "source[branch]=main" -f "source[path]=/" >/dev/null 2>&1; then
    echo "Pages 활성화 요청 완료."
  elif [[ "$REPO" == *".github.io" ]]; then
    echo "Pages API를 쓸 수 없습니다. 사용자 사이트는 기본 브랜치에서 자동 게시되므로 그대로 기다립니다."
    echo "(게시되지 않으면 저장소 Settings > Pages 에서 Source: Deploy from a branch, main / (root) 저장)"
  else
    echo "!! Pages 자동 활성화 실패 → GitHub 저장소 Settings > Pages 에서"
    echo "   Source: Deploy from a branch, Branch: main / (root) 로 저장해 주세요."
  fi
fi

if [[ "$REPO" == *".github.io" ]]; then
  URL="https://$OWNER.github.io/"
else
  URL="https://$OWNER.github.io/$REPO/"
fi
echo "── 4) 게시 대기: $URL"
for i in $(seq 1 20); do
  gh api "repos/$OWNER/$REPO/pages" --jq '"   pages status: " + (.status // "?")' 2>/dev/null || true
  code=$(curl -s -o /dev/null -w '%{http_code}' "$URL" || echo 000)
  echo "   [$i] HTTP $code"
  if [ "$code" = "200" ]; then
    echo "OK → $URL"
    curl -s "$URL" | head -c 200 | tr -d '\n'; echo
    exit 0
  fi
  sleep 15
done
echo "아직 200이 아닙니다. 몇 분 뒤 다시 확인하세요: curl -sI $URL"
exit 4
