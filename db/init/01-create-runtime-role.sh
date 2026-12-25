#!/bin/sh
set -eu

: "${APP_DB_USER:?APP_DB_USER must be set}"
: "${APP_DB_PASSWORD:?APP_DB_PASSWORD must be set}"

# psql variable interpolation quotes identifiers and string values safely.
psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  --set=ON_ERROR_STOP=1 \
  --set=app_db_user="$APP_DB_USER" \
  --set=db_name="$POSTGRES_DB" \
  --set=app_db_password="$APP_DB_PASSWORD" \
  --set=migration_user="$POSTGRES_USER" <<'SQL'
CREATE ROLE :"app_db_user"
  LOGIN PASSWORD :'app_db_password'
  NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS;

GRANT CONNECT ON DATABASE :"POSTGRES_DB" TO :"app_db_user";
GRANT USAGE ON SCHEMA public TO :"app_db_user";

ALTER DEFAULT PRIVILEGES FOR ROLE :"migration_user" IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO :"app_db_user";
ALTER DEFAULT PRIVILEGES FOR ROLE :"migration_user" IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO :"app_db_user";
SQL
