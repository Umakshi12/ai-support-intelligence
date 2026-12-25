#!/usr/bin/env bash
set -Eeuo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/bin" "$tmp/backups"

cat > "$tmp/bin/pg_dump" <<'MOCK'
#!/usr/bin/env bash
if [[ "$1" == "--version" ]]; then echo "pg_dump mock 1"; exit 0; fi
while (($#)); do
  if [[ "$1" == "--file" ]]; then shift; printf 'mock postgres dump\n' > "$1"; exit 0; fi
  shift
done
exit 3
MOCK
cat > "$tmp/bin/pg_restore" <<'MOCK'
#!/usr/bin/env bash
if [[ "$1" == "--list" ]]; then exit 0; fi
printf '%s\n' "$*" >> "$RESTORE_CALLS"
MOCK
cat > "$tmp/bin/sha256sum" <<'MOCK'
#!/usr/bin/env bash
exec /usr/bin/sha256sum "$@"
MOCK
chmod +x "$tmp/bin/"*

export PATH="$tmp/bin:$PATH"
export DATABASE_URL="postgresql://unused"
export BACKUP_DIR="$tmp/backups"
bash "$root/scripts/backup_postgres.sh"
backup_file="$(find "$tmp/backups" -name '*.dump' -print -quit)"
test -s "$backup_file"
manifest="${backup_file%.dump}.manifest.txt"
test -s "$backup_file.sha256"
rm "$backup_file.sha256"
grep -q '^sha256=' "$manifest"
grep -q '^created_utc=' "$manifest"

export RESTORE_TARGET_DATABASE_URL="postgresql://restore-target"
export RESTORE_CALLS="$tmp/restore.calls"
if BACKUP_FILE="$backup_file" bash "$root/scripts/restore_postgres.sh" >/dev/null 2>&1; then
  echo "restore should require explicit confirmation" >&2; exit 1
fi
if BACKUP_FILE="$backup_file" RESTORE_CONFIRM=I_UNDERSTAND_THIS_OVERWRITES_THE_TARGET_DATABASE bash "$root/scripts/restore_postgres.sh" >/dev/null 2>&1; then
  echo "restore should require a checksum" >&2; exit 1
fi
sha256sum "$backup_file" | awk '{print $1}' > "$backup_file.sha256"
BACKUP_FILE="$backup_file" RESTORE_CONFIRM=I_UNDERSTAND_THIS_OVERWRITES_THE_TARGET_DATABASE bash "$root/scripts/restore_postgres.sh"
grep -q -- '--clean' "$RESTORE_CALLS"
echo "Backup/restore script safety tests passed."
