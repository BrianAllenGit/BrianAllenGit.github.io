#!/bin/sh
# Renders og-hub.png and icons inside Docker (nothing installed on the host).
cd "$(dirname "$0")/.." || exit 1
docker run --rm --ipc=host --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD":/site -v /home/brian/claude-worktrees/seo/tools/node_modules:/nm:ro -e NODE_PATH=/nm mcr.microsoft.com/playwright:v1.49.1-noble node /site/scripts/icons.js
