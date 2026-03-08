import sqlite3
from datetime import datetime
from database import connect_db
from datetime import datetime, timedelta

def next_date_for_day(day_name):
    """Convert a weekday name (e.g., 'Monday') to the next actual date (YYYY-MM-DD)."""
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    if day_name not in days:
        return None
    today = datetime.today()
    today_index = today.weekday()
    target_index = days.index(day_name)
    delta = (target_index - today_index + 7) % 7
    if delta == 0:
        delta = 7  # ensures it's the NEXT Monday, not today
    return (today + timedelta(days=delta)).strftime("%Y-%m-%d")

# 📋 View all patients
def show_patients():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, age, contact, num_days FROM patients")
    patients = cursor.fetchall()
    conn.close()

    if not patients:
        print("\n⚠️ No patients found.")
    else:
        print("\n🧍 Patient List:")
        print("-" * 50)
        for p in patients:
            print(f"ID: {p[0]} | Name: {p[1]} | Age: {p[2]} | contact: {p[3]} | Days Needed: {p[4]}")
        print("-" * 50)

# 🩺 View all doctors
def show_doctors():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, speciality, available_days FROM doctors")
    doctors = cursor.fetchall()
    conn.close()

    if not doctors:
        print("\n⚠️ No doctors found.")
    else:
        print("\n🩺 Doctor List:")
        print("-" * 50)
        for d in doctors:
            print(f"ID: {d[0]} | Name: {d[1]} | Speciality: {d[2]} | available_days: {d[3]}")
        print("-" * 50)

# 🧾 Book appointments automatically
def book_appointment():
    show_patients()
    show_doctors()

    patient_id = input("\nEnter Patient ID: ")
    doctor_id = input("Enter Doctor ID: ")

    conn = connect_db()
    cursor = conn.cursor()

    # Fetch patient info
    cursor.execute("SELECT name, num_days FROM patients WHERE id = ?", (patient_id,))
    patient = cursor.fetchone()

    # Fetch doctor info
    cursor.execute("SELECT name, available_days FROM doctors WHERE id = ?", (doctor_id,))
    doctor = cursor.fetchone()

    if not patient or not doctor:
        print("\n❌ Invalid Patient or Doctor ID.")
        conn.close()
        return

    patient_name, no_of_days = patient
    doctor_name, availability = doctor
    available_dates = []
    booked_dates=[]
    for date_str in availability.split(","):
        date_str = date_str.strip()
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
            available_dates.append(date_str)
            booked_dates.append(date_str)
        
        except ValueError:
            converted_date = next_date_for_day(date_str)
            if converted_date:
                available_dates.append(converted_date)
                booked_dates.append(date_str)
            else:
                print(f"⚠️ Invalid date format skipped: {date_str}")
    while True:
        appointment_time = input("Enter Appointment Time (HH:MM in 24-hour format): ")
        try:
            datetime.strptime(appointment_time, "%H:%M")
            break
        except ValueError:
            print("❌ Invalid time format. Please try again (e.g., 14:30).")
    if booked_dates:
        print(f"\n✅ Appointments booked for {patient_name} with Dr. {doctor_name}:")
        for d in booked_dates:
            print(f"📅 {d} 🕒 {appointment_time}")
    else:
        print("\n⚠️ No valid dates found for booking.")

    days_needed = int(no_of_days)
    count = 0
    for d in available_dates:
        if count >= days_needed:
            break
        cursor.execute("""
            INSERT INTO appointments (patient_id, doctor_id, patient_name, doctor_name, appointment_date,appointment_time)
            VALUES (?, ?, ?, ?, ?,?)
        """, (patient_id, doctor_id, patient_name, doctor_name, d,appointment_time))
        booked_dates.append(d)
        count += 1

    # 👇 Commit after all inserts
    conn.commit()
    conn.close()

    # ✅ Display confirmation
    if booked_dates:
        print(f"\n✅ Appointments booked for {patient_name} with Dr. {doctor_name}:")
        for d in booked_dates:
            print(f"📅 {d}")
    else:
        print("\n⚠️ No valid dates found for booking.")
# 📜 View all appointments
def view_appointments():
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT patient_name, doctor_name, appointment_date
    FROM appointments
    ORDER BY appointment_date
    """)
    appointments = cursor.fetchall()
    conn.close()

    if not appointments:
        print("\n⚠️ No appointments found.")
    else:
        print("\n📅 All Appointments:")
        print("-" * 50)
        for a in appointments:
            print(f"Patient: {a[0]} | Doctor: {a[1]} | Date: {a[2]}")
        print("-" * 50)

# 🧭 Appointment menu
def appointment_menu():
    while True:
        print("\n📅 Appointment Menu")
        print("1. Book Appointment")
        print("2. View Appointments")
        print("3. Back to Main Menu")
        choice = input("Enter your choice: ")

        if choice == "1":
            book_appointment()
        elif choice == "2":
            view_appointments()
        elif choice == "3":
            break
        else:
            print("❌ Invalid choice, try again.")

