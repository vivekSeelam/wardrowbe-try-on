#!/bin/sh
# Creates .env with fresh random secrets. Never overwrites an existing one.
set -eu
cd "$(dirname "$0")/.."
if [ -e .env ]; then echo ".env already exists, left unchanged."; exit 0; fi
umask 077
while IFS= read -r line; do
  case "$line" in
    *=__RANDOM__) printf '%s=%s\n' "${line%%=*}" "$(od -An -N32 -tx1 /dev/urandom | tr -d ' \n')" ;;
    *) printf '%s\n' "$line" ;;
  esac
done < setup/env.template > .env
echo "Created .env. Next: paste your Gemini key into it."
