FROM postgres:16-bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends age awscli ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace
COPY scripts/backup_postgres.sh /workspace/scripts/backup_postgres.sh
COPY scripts/backup/r2-backup.sh /workspace/scripts/r2-backup.sh
RUN chmod 0755 /workspace/scripts/backup_postgres.sh /workspace/scripts/r2-backup.sh

ENTRYPOINT ["/workspace/scripts/r2-backup.sh"]
