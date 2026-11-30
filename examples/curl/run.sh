#!/usr/bin/env bash
set -euo pipefail

usage='Usage: bash examples/curl/run.sh [--dry-run] [input.json]'
dry_run=false
case "${1:-}" in
  --help)
    if [[ $# -ne 1 ]]; then
      printf '%s\n' "$usage" >&2
      exit 2
    fi
    printf '%s\n' "$usage"
    exit 0
    ;;
  --dry-run) dry_run=true
    shift
    ;;
esac
if [[ $# -gt 1 || ${1:-} == -* ]]; then
  printf '%s\n' "$usage" >&2
  exit 2
fi

input=${1:-"${BASH_SOURCE[0]%/*}/../input.json"}
if [[ ! -f "$input" || ! -r "$input" ]]; then
  printf 'Cannot read input: %s\n' "$input" >&2
  exit 2
fi
if $dry_run; then
  exec cat -- "$input"
fi
: "${APIFY_TOKEN:?Set APIFY_TOKEN to run the Actor}"

exec curl --disable --silent --show-error --fail --max-time 310 --location --max-redirs 0 \
  --header 'Content-Type: application/json' \
  --header 'Accept: application/json' \
  --header @- \
  --data-binary "@$input" \
  'https://api.apify.com/v2/acts/deepmine~youtube-scraper/run-sync-get-dataset-items' <<< "Authorization: Bearer $APIFY_TOKEN"
