# migrate_schema.py
import sqlite3
import os
import shutil
from datetime import datetime

DB = "hospital.db"

def backup_db():
    bak = f"hospital.db.bak.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    if os.path.exists(DB):
        print(f"Creating DB backup: {bak}")
        shutil.copy2(DB, bak)
    else:
        print("No hospital.db found in current directory. Exiting.")
        raise SystemExit(1)

def column_exists(conn, table, column):
    cur = conn.cursor()
    cur.execute(f"PRAGMA table_info({table})")
    cols = [r[1] for r in cur.fetchall()]
    return column in cols

def run_migration():
    backup_db()
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    # ---- patients: add gender, no_of_days, preferred_date ----
    if not column_exists(conn, "patients", "gender"):
        print("Adding column 'gender' to patients")
        cur.execute("ALTER TABLE patients ADD COLUMN gender TEXT")

    # num_days may be present (legacy). We'll add no_of_days and copy values.
    has_num_days = column_exists(conn, "patients", "num_days")
    has_no_of_days = column_exists(conn, "patients", "no_of_days")
    if not has_no_of_days:
        print("Adding column 'no_of_days' to patients")
        cur.execute("ALTER TABLE patients ADD COLUMN no_of_days INTEGER DEFAULT 1")
        conn.commit()
        has_no_of_days = True

    if has_num_days and has_no_of_days:
        print("Copying values from 'num_days' -> 'no_of_days' for existing rows where needed")
        cur.execute("UPDATE patients SET no_of_days = num_days WHERE (no_of_days IS NULL OR no_of_days = 0) AND (num_days IS NOT NULL)")
        conn.commit()

    if not column_exists(conn, "patients", "preferred_date"):
        print("Adding column 'preferred_date' to patients")
        cur.execute("ALTER TABLE patients ADD COLUMN preferred_date TEXT")
        conn.commit()

    # ---- doctors: ensure 'specialty' exists and copy from 'speciality' if present ----
    has_speciality = column_exists(conn, "doctors", "speciality")
    has_specialty = column_exists(conn, "doctors", "specialty")
    if not has_specialty:
        print("Adding column 'specialty' to doctors")
        cur.execute("ALTER TABLE doctors ADD COLUMN specialty TEXT")
        conn.commit()
        has_specialty = True

    if has_speciality and has_specialty:
        print("Copying values from 'speciality' -> 'specialty' where specialty is empty")
        cur.execute("UPDATE doctors SET specialty = speciality WHERE (specialty IS NULL OR specialty = '') AND (speciality IS NOT NULL)")
        conn.commit()

    # (optional) ensure available_days and available_time exist (they typically already do)
    if not column_exists(conn, "doctors", "available_days"):
        print("Adding available_days to doctors")
        cur.execute("ALTER TABLE doctors ADD COLUMN available_days TEXT")
        conn.commit()
    if not column_exists(conn, "doctors", "available_time"):
        print("Adding available_time to doctors")
        cur.execute("ALTER TABLE doctors ADD COLUMN available_time TEXT")
        conn.commit()

    print("Migration finished. DB updated (if needed).")
    conn.close()

if __name__ == "__main__":
    run_migration()
