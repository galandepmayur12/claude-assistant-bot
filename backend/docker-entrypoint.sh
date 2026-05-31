#!/bin/sh
set -e

mkdir -p /app/data /app/workspace/logs /app/workspace/temp

echo "=== Claude Assistant API ==="
echo "DB_MODE=${DB_MODE:-sqlite}"
echo "DATABASE_URL=${DATABASE_URL%%:*}://*** (masked)"
echo "DB_HOST=${DB_HOST:-n/a} DB_PORT=${DB_PORT:-n/a} DB_SID=${DB_SID:-} DB_SERVICE=${DB_SERVICE_NAME:-}"

if [ "${AUTO_INIT_DB}" = "true" ] || [ "${SETUP_COMPLETE}" = "true" ]; then
  echo "Initializing database tables (create_all)..."
  python -c "
import asyncio
from app.core.database import init_db
asyncio.run(init_db())
print('Tables ready.')
"
fi

# Wait for Oracle when using oracle profile
if echo "${DATABASE_URL}" | grep -q oracle; then
  echo "Waiting for Oracle at ${DB_HOST:-oracle}:${DB_PORT:-1521}..."
  for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do
    python -c "
import os, sys
try:
    import oracledb
    oracledb.connect(
        user=os.environ.get('DB_USER','claude_app'),
        password=os.environ.get('DB_PASSWORD','claude_app'),
        host=os.environ.get('DB_HOST','oracle'),
        port=int(os.environ.get('DB_PORT','1521')),
        service_name=os.environ.get('DB_SERVICE_NAME','XEPDB1'),
    ).close()
    sys.exit(0)
except Exception:
    sys.exit(1)
" 2>/dev/null && break
    echo "  attempt $i..."
    sleep 5
  done
  echo "Running table init on Oracle..."
  python -c "
import asyncio, os
from app.integrations.oracle import create_oracle_tables
url = os.environ['DATABASE_URL']
async def run():
    ok, msg, tables = await create_oracle_tables(url)
    print(msg, tables)
asyncio.run(run())
"
fi

exec uvicorn app.main:app --host 0.0.0.0 --port 8000
