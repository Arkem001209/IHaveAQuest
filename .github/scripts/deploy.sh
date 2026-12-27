#!/usr/bin/env bash
# Asks Render to deploy one commit, then waits until that commit is the one answering.
#
# Needs RENDER_DEPLOY_HOOK_URL, APP_URL and COMMIT_SHA.
set -euo pipefail

: "${RENDER_DEPLOY_HOOK_URL:?is not set}" "${APP_URL:?is not set}" "${COMMIT_SHA:?is not set}"
attempts="${ATTEMPTS:-90}"
delay="${DELAY:-10}"

# Other Render pages also answer with a success code, so a wrong address could look like a deploy.
hook_pattern='^https://api\.render\.com/deploy/srv-[^?]+\?key=[^&[:space:]]+$'
if [[ ! "$RENDER_DEPLOY_HOOK_URL" =~ $hook_pattern ]]; then
  echo "::error::RENDER_DEPLOY_HOOK_URL isn't a deploy hook. Copy the whole address from Deploy Hook in the Render service's Settings. It starts with https://api.render.com/deploy/srv-"
  exit 1
fi

# The hook address is a secret, so report only the status code if it fails.
body=$(mktemp)
status=$(curl --silent --output "$body" --write-out '%{http_code}' --max-time 60 \
  --request POST "${RENDER_DEPLOY_HOOK_URL}&ref=${COMMIT_SHA}") || true
case "$status" in
  200 | 201)
    deploy=$(jq --raw-output '.deploy.id // .id // empty' "$body" 2>/dev/null) || deploy=""
    echo "Render accepted the deploy of ${COMMIT_SHA:0:7}. Deploy: ${deploy:-no id returned}"
    ;;
  202) echo "Render queued the deploy of ${COMMIT_SHA:0:7} behind another one." ;;
  *)
    echo "::error::Render refused the deploy (status $status). Check the RENDER_DEPLOY_HOOK_URL secret."
    exit 1
    ;;
esac

for ((attempt = 1; attempt <= attempts; attempt++)); do
  live=$(curl --silent --fail --max-time 90 "${APP_URL%/}/api/health" | jq --raw-output '.version' 2>/dev/null) || live=""
  if [[ "$live" == "$COMMIT_SHA" ]]; then
    echo "Version ${COMMIT_SHA:0:7} is live."
    exit 0
  fi
  echo "Waiting for ${COMMIT_SHA:0:7}. Answering now: ${live:0:7}"
  sleep "$delay"
done

echo "::error::Version ${COMMIT_SHA:0:7} never answered. Check the deploy's logs in Render."
exit 1
