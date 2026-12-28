"""Off-platform copy of the SQLite database in S3.

Run by the scheduler weekly, or by hand:
    python src/backup.py                  # back up now
    python src/backup.py restore <file>   # load a downloaded backup
"""

import logging
import os
import sqlite3
import sys
import tempfile
from contextlib import closing
from datetime import datetime, timezone

DB_PATH = os.path.join(
    os.environ.get("TRIVIA_DB_DIR") or os.path.join(os.path.dirname(__file__), "data"),
    "trivia_stats.db",
)


def is_configured() -> bool:
    return bool(os.environ.get("AWS_BACKUP_BUCKET"))


def _copy_database(source: str, target: str) -> None:
    """Consistent copy, safe while the app is using either file."""
    if not os.path.exists(source):
        raise FileNotFoundError(f"No database at {source}")
    with closing(sqlite3.connect(source)) as src, closing(sqlite3.connect(target)) as dst:
        src.backup(dst)


def backup_to_s3(db_path: str = DB_PATH, s3_client=None) -> str:
    """Upload a dated copy of the database. Returns the object key."""
    bucket = os.environ["AWS_BACKUP_BUCKET"]
    key = f"backups/trivia_stats_{datetime.now(timezone.utc):%Y%m%d}.db"

    if s3_client is None:
        import boto3  # imported late: only needed when a backup runs

        s3_client = boto3.client("s3")

    with tempfile.TemporaryDirectory() as tmp:
        copy_path = os.path.join(tmp, "trivia_stats.db")
        _copy_database(db_path, copy_path)
        s3_client.upload_file(copy_path, bucket, key)

    logging.info("Backup: uploaded s3://%s/%s", bucket, key)
    return key


def restore(backup_path: str, db_path: str = DB_PATH) -> None:
    """Overwrite the database with a backup file. Restart the app afterwards."""
    _copy_database(backup_path, db_path)
    logging.info("Backup: restored %s into %s", backup_path, db_path)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    if len(sys.argv) == 3 and sys.argv[1] == "restore":
        restore(sys.argv[2])
    elif len(sys.argv) == 1:
        backup_to_s3()
    else:
        raise SystemExit(__doc__)
