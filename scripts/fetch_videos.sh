#!/usr/bin/env bash
# fetch_videos.sh - download CC0/permissive source clips listed in assets/sources.txt
# Line format: URL|Commons file title|license|author|file page URL
# Never crashes on failure: scripts/gen_synthetic.sh is the fallback.
set -u
cd "$(dirname "$0")/.."
mkdir -p assets/videos
ok=0; fail=0
{
  echo "# CREDITS.md - source footage licenses"
  echo ""
  echo "All clips are CC0, public domain or Creative Commons (attribution) and were"
  echo "downloaded from Wikimedia Commons. No copyrighted CCTV footage is used."
  echo "The project also runs with zero downloads via scripts/gen_synthetic.sh."
  echo ""
} > assets/CREDITS.md
while IFS='|' read -r url title lic artist page; do
  case "$url" in ''|\#*) continue ;; esac
  base=$(basename "$title")
  ext="${base##*.}"
  name=$(printf '%s' "${base%.*}" | tr -c 'A-Za-z0-9_-' '_')
  out="assets/videos/${name}.${ext}"
  echo "- [$title]($page) - license: $lic - author: $artist" >> assets/CREDITS.md
  if [ -s "$out" ]; then
    echo "skip (exists): $out"
    ok=$((ok+1))
    continue
  fi
  echo "fetch: $title"
  if curl -fL --max-time 300 -A "MiniNVR-demo/1.0 (educational take-home; dev@guardex.local)" -o "$out" "$url"; then
    ok=$((ok+1))
  else
    echo "FAILED: $title"
    rm -f "$out"
    fail=$((fail+1))
  fi
done < assets/sources.txt
echo "downloaded=$ok failed=$fail"
if [ "$ok" -eq 0 ]; then
  echo "NO_CLIPS_DOWNLOADED - run scripts/gen_synthetic.sh for the synthetic fallback"
fi
