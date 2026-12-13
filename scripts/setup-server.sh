#!/bin/bash
# Run this once on a new Ubuntu server:
#   bash setup-server.sh https://github.com/YOUR-NAME/incident-helper.git
# (Terraform's user_data already installs Docker, so you may only need the git clone part.)

set -e

REPO_URL="$1"
if [ -z "$REPO_URL" ]; then
  echo "Usage: bash setup-server.sh <github-repo-url>"
  exit 1
fi

# 1. install Docker (includes docker compose)
if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sudo sh
  sudo usermod -aG docker "$USER"
fi

# 2. get the project
cd ~
if [ ! -d incident-helper ]; then
  git clone "$REPO_URL" incident-helper
fi

echo "Done. Log out and log in once so the docker group works."
