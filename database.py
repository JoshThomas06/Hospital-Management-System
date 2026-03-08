import sqlite3

def connect_db():
    return sqlite3.connect("hospital.db")

def create_tables():
    conn = connect_db()
    cursor = conn.cursor()

    # 🧍 Patients table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS patients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        age INTEGER,
        contact TEXT,
        num_days INTEGER
    )
    """)

    # 🩺 Doctors table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS doctors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        speciality TEXT,
        available_days TEXT,
        available_time TEXT,
        contact TEXT
    )
    """)

    # 📅 Appointments table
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

# Run once to create the tables
if __name__ == "__main__":
    create_tables()
    print("✅ Database and tables created successfully.")

