#!/usr/bin/env python
"""
One-time DB setup helper for local development.
Creates the database and user if they don't exist, then runs Alembic migrations.

Usage: python scripts/setup_db.py
Requires: MySQL root access (or an account with CREATE DATABASE / GRANT privileges)
"""
import subprocess
import sys

import pymysql

ROOT_USER = input("MySQL root/admin username: ").strip()
ROOT_PASS = input("MySQL root/admin password: ").strip()
DB_HOST = "localhost"
DB_PORT = 3308

from app.core.config import settings

def run():
    conn = pymysql.connect(host=DB_HOST, port=DB_PORT, user=ROOT_USER, password=ROOT_PASS)
    with conn.cursor() as cur:
        cur.execute(
            f"CREATE DATABASE IF NOT EXISTS `{settings.db_name}` "
            f"CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        cur.execute(
            f"CREATE USER IF NOT EXISTS '{settings.db_user}'@'localhost' "
            f"IDENTIFIED BY '{settings.db_password}'"
        )
        cur.execute(
            f"GRANT ALL PRIVILEGES ON `{settings.db_name}`.* "
            f"TO '{settings.db_user}'@'localhost'"
        )
        cur.execute("FLUSH PRIVILEGES")
    conn.close()
    print(f"Database '{settings.db_name}' and user '{settings.db_user}' ready.")

    # Run migrations
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        capture_output=True, text=True
    )
    print(result.stdout)
    if result.returncode != 0:
        print("Alembic error:", result.stderr)
        sys.exit(1)
    print("Migrations applied successfully.")


if __name__ == "__main__":
    run()
