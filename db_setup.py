# db_setup.py
import sqlite3

DB_FILE = "hospital.db"

def setup_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    # Patients Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS patients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        age INTEGER,
        contact TEXT,
        problem TEXT,
        num_days INTEGER
    )
    """)

    # Doctors Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS doctors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        speciality TEXT,
        contact TEXT,
        available_days TEXT,
        available_time TEXT
    )
    """)

    # Appointments Table
    cursor.execute("""
CREATE TABLE IF NOT EXISTS appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER,
    doctor_id INTEGER,
    patient_name TEXT,
    doctor_name TEXT,
    appointment_date TEXT,
    appointment_time TEXT,
    FOREIGN KEY(patient_id) REFERENCES patients(id),
    FOREIGN KEY(doctor_id) REFERENCES doctors(id)
)
""")


    conn.commit()
    conn.close()
# --- paste into db_setup.py (after setup_db or at the end of file) ---
import sqlite3

def _column_exists(conn, table, column):
    cur = conn.cursor()
    cur.execute(f"PRAGMA table_info({table})")
    return any(row[1] == column for row in cur.fetchall())

def ensure_columns_and_compatibility():
    """
    Adds missing columns safely and copies legacy values:
      - patients: add gender, no_of_days, preferred_date (copy num_days -> no_of_days if present)
      - doctors: add specialty and copy speciality -> specialty if needed
    Call this once after setup_db() to migrate an older DB safely.
    """
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()

    # patients: gender
    if not _column_exists(conn, "patients", "gender"):
        cur.execute("ALTER TABLE patients ADD COLUMN gender TEXT")
        conn.commit()

    # patients: no_of_days (new canonical name); copy num_days if it exists
    if not _column_exists(conn, "patients", "no_of_days"):
        cur.execute("ALTER TABLE patients ADD COLUMN no_of_days INTEGER DEFAULT 1")
        conn.commit()

    if _column_exists(conn, "patients", "num_days") and _column_exists(conn, "patients", "no_of_days"):
        # copy values where no_of_days is NULL or default
        cur.execute("UPDATE patients SET no_of_days = num_days WHERE (no_of_days IS NULL OR no_of_days = 0) AND (num_days IS NOT NULL)")
        conn.commit()

    # patients: preferred_date
    if not _column_exists(conn, "patients", "preferred_date"):
        cur.execute("ALTER TABLE patients ADD COLUMN preferred_date TEXT")
        conn.commit()

    # doctors: ensure 'specialty' exists, copy from 'speciality' if needed
    if not _column_exists(conn, "doctors", "specialty"):
        cur.execute("ALTER TABLE doctors ADD COLUMN specialty TEXT")
        conn.commit()

    if _column_exists(conn, "doctors", "speciality") and _column_exists(conn, "doctors", "specialty"):
        cur.execute("UPDATE doctors SET specialty = speciality WHERE (specialty IS NULL OR specialty = '') AND (speciality IS NOT NULL)")
        conn.commit()

    # make sure available_days / available_time exist (they normally do in your file)
    if not _column_exists(conn, "doctors", "available_days"):
        cur.execute("ALTER TABLE doctors ADD COLUMN available_days TEXT")
        conn.commit()
    if not _column_exists(conn, "doctors", "available_time"):
        cur.execute("ALTER TABLE doctors ADD COLUMN available_time TEXT")
        conn.commit()

    conn.close()
# --- end paste ---
# inside setup_db(), after conn.commit() and before conn.close() OR right after setup_db() finishes:
ensure_columns_and_compatibility()


