#!/usr/bin/env bash
set -Eeuo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/bin" "$tmp/backups"
export MOCK_LOG="$tmp/aws.log"

cat > "$tmp/bin/pg_dump" <<'MOCK'
#!/usr/bin/env bash
if [[ "${1:-}" == "--version" ]]; then echo "pg_dump mock 1"; exit 0; fi
while (($#)); do
  if [[ "$1" == "--file" ]]; then shift; printf 'plain database dump\n' > "$1"; exit 0; fi
  shift
done
exit 3
MOCK
cat > "$tmp/bin/pg_restore" <<'MOCK'
#!/usr/bin/env bash
[[ "${1:-}" == "--list" ]] && exit 0
exit 4
MOCK
cat > "$tmp/bin/age" <<'MOCK'
#!/usr/bin/env bash
[[ "$1" == "--encrypt" ]] || exit 5
while (($#)); do
  case "$1" in
    --output) shift; output="$1" ;;
    --recipient) shift ;;
    *) input="$1" ;;
  esac
  shift
done
printf 'encrypted:' > "$output"
cat "$input" >> "$output"
MOCK
cat > "$tmp/bin/aws" <<'MOCK'
#!/usr/bin/env bash
printf '%s\\n' "$*" >> "$MOCK_LOG"
[[ "$1" == "--endpoint-url" && "$2" == "$R2_ENDPOINT" ]] || exit 6
shift 2
if [[ "$1" == "s3api" && "$2" == "head-object" ]]; then [[ "${MOCK_HEAD_FAIL:-false}" != "true" ]] || exit 9; exit 0; fi
[[ "$1" == "s3" && "$2" == "cp" ]] || exit 6
[[ "$3" == *.age || "$3" == *.age.sha256 || "$3" == *.manifest.txt ]] || exit 7
exit 0
MOCK
chmod +x "$tmp/bin/"*
export PATH="$tmp/bin:$PATH"
export DATABASE_URL="postgresql://backup-user@db.invalid/test"
export BACKUP_DIR="$tmp/backups"
export R2_ENDPOINT="https://account.r2.cloudflarestorage.com"
export R2_BUCKET="private-test-bucket"
export AWS_ACCESS_KEY_ID="test-access"
export AWS_SECRET_ACCESS_KEY="test-secret"
export AGE_RECIPIENT="age1testrecipient"
bash "$root/scripts/backup/r2-backup.sh"

grep -q 's3 cp' "$MOCK_LOG"
grep -q 'head-object' "$MOCK_LOG"
if grep -Eq 's3 cp [^ ]+\.dump s3://' "$MOCK_LOG"; then
  echo "Plaintext dump must never be uploaded" >&2
  exit 1
fi
if find "$BACKUP_DIR" \( -name '*.dump' -o -name '*.dump.sha256' -o -name '*.dump.age' -o -name '*.dump.age.sha256' -o -name '*.manifest.txt' \) | grep -q .; then
  echo "Local plaintext/encrypted staging artifacts should be removed after verified upload" >&2
  exit 1
fi
# A failed remote verification must preserve local recovery artifacts for investigation.
export BACKUP_DIR="$tmp/failure-backups"
export MOCK_HEAD_FAIL=true
if bash "$root/scripts/backup/r2-backup.sh"; then
  echo "Uploader should fail when remote object verification fails" >&2
  exit 1
fi
test -s "$(find "$BACKUP_DIR" -name '*.dump' -print -quit)"
test -s "$(find "$BACKUP_DIR" -name '*.dump.age' -print -quit)"
echo "R2 backup uploader mock integration tests passed."
