# PostgreSQL backup and restore

The scripts in this directory provide an operator-run PostgreSQL logical backup and a deliberately guarded restore. They do not provision storage, schedule jobs, encrypt backups, or prove that a production recovery objective is met.

## Create a backup

Run from the repository root in an environment that has PostgreSQL client tools installed:

```bash
DATABASE_URL='postgresql://backup_user:...@db-host:5432/ai_support' \
BACKUP_DIR='/secure/backups' \
bash scripts/backup_postgres.sh
```

The script writes a custom-format `.dump`, a SHA-256 sidecar and a text manifest. It uses restrictive file permissions (umask 077), validates the archive with `pg_restore --list`, and removes its temporary file on failure. Keep the backup directory on encrypted, access-controlled storage and copy it to a separate failure domain. Do not put credentials in shell history in a real deployment; use your platform's secret injection mechanism.

## Restore (destructive)

Restore overwrites objects in the target database. First provision an empty/recovery target, confirm the target URL carefully, and verify the backup has been copied intact.

```bash
BACKUP_FILE='/secure/backups/ai-support-YYYYMMDDTHHMMSSZ.dump' \
RESTORE_TARGET_DATABASE_URL='postgresql://restore_user:...@recovery-host:5432/ai_support_restore' \
RESTORE_CONFIRM='I_UNDERSTAND_THIS_OVERWRITES_THE_TARGET_DATABASE' \
bash scripts/restore_postgres.sh
```

The script refuses to run without the explicit confirmation phrase and a matching SHA-256 sidecar (`BACKUP_FILE.sha256`) or `BACKUP_SHA256` environment variable. It validates the archive before invoking `pg_restore --clean --if-exists --exit-on-error`. Use a dedicated restore credential, never the app runtime account.

## Required recovery drill before production

- [ ] Run a scheduled backup and copy it to a separate encrypted storage/failure domain.
- [ ] Restore into an isolated PostgreSQL instance using the exact deployment version.
- [ ] Apply/verify Alembic state and run tenant-isolation, auth, review/audit-chain and application smoke tests.
- [ ] Record elapsed backup/restore time, backup age, data-loss window and observed RPO/RTO.
- [ ] Confirm application traffic is not routed to the recovery instance until the owner signs off.
- [ ] Test retention, access logging, deletion and restore access controls.

A successful archive creation is not a successful recovery drill. Production remains blocked until the restore exercise and independent backup-storage controls are complete.


## Encrypted Cloudflare R2 uploader

`scripts/backup/r2-backup.sh` runs the PostgreSQL 16 custom-format dump, encrypts it with `age` before upload, writes a SHA-256 sidecar for the encrypted object, and uploads the encrypted archive, checksum and non-secret manifest to the private R2 bucket. It then uses S3 `head-object` to verify the encrypted archive and checksum object exist remotely. Only after those checks succeed does it delete the local plaintext dump and manifest from the ephemeral job workspace. If upload or verification fails, the job exits non-zero and leaves local artifacts available for operator investigation; the mocked integration test explicitly exercises this failure path. Do not treat object existence as a restore test: download, verify checksum, decrypt offline and restore to an isolated PostgreSQL 16 target.

The uploader's mocked integration test is `scripts/test_r2_backup.sh`; it checks that uploads are encrypted-only, both remote object checks are issued, and local plaintext staging artifacts are removed only after success. CI runs this test alongside the backup container build.
