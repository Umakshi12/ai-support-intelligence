#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

: "${DATABASE_URL:?Set DATABASE_URL to the restricted backup database URL}"
: "${R2_ENDPOINT:?Set R2_ENDPOINT to https://<account-id>.r2.cloudflarestorage.com}"
: "${R2_BUCKET:?Set R2_BUCKET to the private backup bucket name}"
: "${AWS_ACCESS_KEY_ID:?Set a bucket-scoped R2 access key}"
: "${AWS_SECRET_ACCESS_KEY:?Set the R2 secret access key}"
: "${AGE_RECIPIENT:?Set AGE_RECIPIENT to the offline-held age public recipient}"

export AWS_DEFAULT_REGION="${AWS_DEFAULT_REGION:-auto}"
export AWS_EC2_METADATA_DISABLED=true

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
backup_dir="${BACKUP_DIR:-/tmp/ai-support-backups}"
mkdir -p "$backup_dir"

DATABASE_URL="$DATABASE_URL" BACKUP_DIR="$backup_dir" bash "$root/scripts/backup_postgres.sh"

shopt -s nullglob
dumps=("$backup_dir"/*.dump)
(("${#dumps[@]}" > 0)) || { echo "No backup archive was produced" >&2; exit 1; }
latest="${dumps[-1]}"
encrypted="$latest.age"
age --encrypt --recipient "$AGE_RECIPIENT" --output "$encrypted" "$latest"
test -s "$encrypted"
digest="$(sha256sum "$encrypted" | awk '{print $1}')"
printf '%s  %s\n' "$digest" "$(basename "$encrypted")" > "$encrypted.sha256"
manifest="${latest%.dump}.manifest.txt"

aws --endpoint-url "$R2_ENDPOINT" s3 cp "$encrypted" "s3://$R2_BUCKET/postgres/$(basename "$encrypted")" --only-show-errors
aws --endpoint-url "$R2_ENDPOINT" s3 cp "$encrypted.sha256" "s3://$R2_BUCKET/postgres/$(basename "$encrypted").sha256" --only-show-errors
aws --endpoint-url "$R2_ENDPOINT" s3 cp "$manifest" "s3://$R2_BUCKET/postgres/$(basename "$manifest")" --only-show-errors

# Verify the encrypted archive and its checksum sidecar exist remotely before
# removing any local plaintext recovery material.
aws --endpoint-url "$R2_ENDPOINT" s3api head-object --bucket "$R2_BUCKET" --key "postgres/$(basename "$encrypted")" >/dev/null
aws --endpoint-url "$R2_ENDPOINT" s3api head-object --bucket "$R2_BUCKET" --key "postgres/$(basename "$encrypted").sha256" >/dev/null

rm -f "$latest" "$latest.sha256" "$manifest" "$encrypted" "$encrypted.sha256"
echo "Encrypted backup uploaded and verified: s3://$R2_BUCKET/postgres/$(basename "$encrypted")"
