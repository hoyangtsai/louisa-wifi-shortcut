#!/bin/bash
# 在登入 iCloud 的 Mac 上執行：產生、測試、簽署、打標籤並推送。之後由 GitHub Actions 核對並發布。
set -euo pipefail
cd "$(dirname "$0")"
command -v shortcuts >/dev/null || { echo "請在 Mac 上執行"; exit 1; }
[ "$(git branch --show-current)" = main ] || { echo "請先切到 main"; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "還有沒提交的修改，請先提交"; exit 1; }
git pull --ff-only --tags
tag="v$(python3 -c 'import json; print(json.load(open("version.json"))["version"])')"
if git rev-parse -q --verify "refs/tags/$tag" >/dev/null; then echo "$tag 已經發布過，請先更新 version.json"; exit 1; fi
python3 src/build.py
python3 tests/simulate.py | tail -1
shortcuts sign --mode anyone --input dist/Louisa-WiFi.shortcut --output signed/Louisa-WiFi.shortcut
python3 src/verify_signed.py dist/Louisa-WiFi.shortcut signed/Louisa-WiFi.shortcut
git add signed/Louisa-WiFi.shortcut
git commit -m "Sign $tag"
git tag "$tag"
git push --atomic origin main "$tag"
echo "已推送 $tag，幾分鐘後會出現在 https://github.com/hoyangtsai/louisa-wifi-shortcut/releases"
