#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

: "${DATABASE_URL:?Set DATABASE_URL to the PostgreSQL source database URL}"
BACKUP_DIR="${BACKUP_DIR:-./backups}"
mkdir -p "$BACKUP_DIR"
command -v pg_dump >/dev/null 2>&1 || { echo "pg_dump is required" >&2; exit 127; }
command -v sha256sum >/dev/null 2>&1 || { echo "sha256sum is required" >&2; exit 127; }

timestamp="$(date -u +%Y%m%dT%H%M%SZ)"
base="ai-support-${timestamp}"
final="$BACKUP_DIR/$base.dump"
tmp="$final.tmp"
manifest="$BACKUP_DIR/$base.manifest.txt"
trap 'rm -f "$tmp"' EXIT

pg_dump --format=custom --no-owner --no-acl --file "$tmp" "$DATABASE_URL"
test -s "$tmp" || { echo "pg_dump produced an empty backup" >&2; exit 1; }
pg_restore --list "$tmp" >/dev/null
mv "$tmp" "$final"
(
  printf 'created_utc=%s\n' "$timestamp"
  printf 'pg_dump_version=%s\n' "$(pg_dump --version)"
  printf 'backup_file=%s\n' "$(basename "$final")"
  printf 'sha256=%s\n' "$(sha256sum "$final" | awk '{print $1}')"
) > "$manifest"
printf '%s  %s\n' "$(sha256sum "$final" | awk '{print $1}')" "$(basename "$final")" > "$final.sha256"
chmod 600 "$final" "$manifest" "$final.sha256"
echo "Backup created: $final"
echo "Manifest created: $manifest"
