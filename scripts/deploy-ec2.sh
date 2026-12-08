#!/usr/bin/env bash
# Deploy the image built by Jenkins to an EC2 host and (re)start the container.
#
# Used by the "Deploy to EC2" stage in the Jenkinsfile (only when DEPLOY=true).
# Required environment:
#   EC2_HOST            public IP or DNS name of the instance
#   DJANGO_SECRET_KEY   long random string (Jenkins "Secret text" credential)
# Optional:
#   IMAGE_NAME / IMAGE_TAG   default: skillpath / latest
set -euo pipefail

: "${EC2_HOST:?set EC2_HOST to the EC2 public IP or DNS name}"
: "${DJANGO_SECRET_KEY:?set DJANGO_SECRET_KEY (Jenkins secret text credential)}"

IMAGE="${IMAGE_NAME:-skillpath}:${IMAGE_TAG:-latest}"
TARGET="ubuntu@${EC2_HOST}"
SSH_OPTS="-o StrictHostKeyChecking=no"

echo "==> Uploading ${IMAGE} to ${TARGET}"
docker save "${IMAGE}" | gzip | ssh ${SSH_OPTS} "${TARGET}" 'gunzip | docker load'

echo "==> Restarting the SkillPath container on ${TARGET}"
ssh ${SSH_OPTS} "${TARGET}" "bash -s" <<REMOTE
set -e
docker rm -f skillpath >/dev/null 2>&1 || true
docker volume create skillpath-data >/dev/null
docker run -d --name skillpath --restart unless-stopped \\
  -p 80:8000 \\
  -e DJANGO_DEBUG=0 \\
  -e DJANGO_SECRET_KEY='${DJANGO_SECRET_KEY}' \\
  -e DJANGO_ALLOWED_HOSTS='${EC2_HOST}' \\
  -e SQLITE_PATH=/data/db.sqlite3 \\
  -v skillpath-data:/data \\
  "${IMAGE}"
echo "SkillPath is live on http://${EC2_HOST}/"
REMOTE
