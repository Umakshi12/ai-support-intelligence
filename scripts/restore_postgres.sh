#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

: "${BACKUP_FILE:?Set BACKUP_FILE to a verified .dump file}"
: "${RESTORE_TARGET_DATABASE_URL:?Set RESTORE_TARGET_DATABASE_URL to the intended restore target}"
if [[ "${RESTORE_CONFIRM:-}" != "I_UNDERSTAND_THIS_OVERWRITES_THE_TARGET_DATABASE" ]]; then
  echo "Refusing restore: set RESTORE_CONFIRM=I_UNDERSTAND_THIS_OVERWRITES_THE_TARGET_DATABASE after verifying the target." >&2
  exit 2
fi
[[ -f "$BACKUP_FILE" && -s "$BACKUP_FILE" ]] || { echo "Backup file is missing or empty" >&2; exit 1; }
command -v pg_restore >/dev/null 2>&1 || { echo "pg_restore is required" >&2; exit 127; }
command -v sha256sum >/dev/null 2>&1 || { echo "sha256sum is required" >&2; exit 127; }

expected="${BACKUP_SHA256:-}"
if [[ -z "$expected" && -f "$BACKUP_FILE.sha256" ]]; then
  expected="$(awk 'NR==1 {print $1}' "$BACKUP_FILE.sha256")"
fi
if [[ -n "$expected" ]]; then
  actual="$(sha256sum "$BACKUP_FILE" | awk '{print $1}')"
  [[ "$actual" == "$expected" ]] || { echo "Backup checksum mismatch" >&2; exit 1; }
else
  echo "Refusing restore without BACKUP_SHA256 or $BACKUP_FILE.sha256" >&2
  exit 1
fi

pg_restore --list "$BACKUP_FILE" >/dev/null
pg_restore --exit-on-error --clean --if-exists --no-owner --no-acl \
  --dbname "$RESTORE_TARGET_DATABASE_URL" "$BACKUP_FILE"
echo "Restore completed. Run application smoke tests before routing traffic."
