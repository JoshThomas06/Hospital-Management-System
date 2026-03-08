# report_generator.py
import sqlite3
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from datetime import datetime

DB = "hospital.db"

# possible column name variants to try for date/time
DATE_CANDIDATES = ["appointment_date", "appointmentDate", "date", "appt_date", "appointment"]
TIME_CANDIDATES = ["appointment_time", "appointmentTime", "time", "appt_time"]

def get_appointments_columns():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute("PRAGMA table_info(appointments)")
    cols = [row[1] for row in cur.fetchall()]  # names
    conn.close()
    return cols

def choose_column(columns, candidates):
    for cand in candidates:
        if cand in columns:
            return cand
    return None

def generate_report():
    try:
        # 1) detect columns
        cols = get_appointments_columns()
        date_col = choose_column(cols, DATE_CANDIDATES)
        time_col = choose_column(cols, TIME_CANDIDATES)

        if date_col is None:
            print("❌ Could not find any suitable date column in 'appointments' table.")
            print("Found columns:", cols)
            return
        if time_col is None:
            # time is optional — we can still proceed without it
            print("⚠️ No appointment time column found; report will include dates only.")
        
        # 2) build SQL using detected column names (aliased to predictable names)
        time_select = f", a.{time_col} AS appointment_time" if time_col else ", '' AS appointment_time"
        sql = f"""
            SELECT p.name AS patient_name,
                   d.name AS doctor_name,
                   a.{date_col} AS appointment_date
                   {time_select}
            FROM appointments a
            LEFT JOIN patients p ON a.patient_id = p.id
            LEFT JOIN doctors d ON a.doctor_id = d.id
            ORDER BY a.{date_col} ASC
        """

        conn = sqlite3.connect(DB)
        cur = conn.cursor()
        cur.execute(sql)
        rows = cur.fetchall()
        conn.close()

        if not rows:
            print("\n⚠️ No appointments found to include in report.")
            return

        # 3) build PDF
        filename = f"Appointment_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        pdf = canvas.Canvas(filename, pagesize=A4)
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(140, 800, "🏥 Ortho Appointment Report")
        pdf.setFont("Helvetica", 10)
        pdf.drawString(50, 785, f"Generated on: {datetime.now().strftime('%d-%m-%Y %H:%M:%S')}")
        pdf.setFont("Helvetica-Bold", 11)
        y = 760
        # header
        pdf.drawString(50, y, "Patient Name")
        pdf.drawString(230, y, "Doctor Name")
        pdf.drawString(380, y, "Date")
        pdf.drawString(470, y, "Time")
        y -= 14
        pdf.line(45, y+6, 550, y+6)
        pdf.setFont("Helvetica", 10)
        y -= 10

        for patient_name, doctor_name, appt_date, appt_time in rows:
            if y < 80:
                pdf.showPage()
                pdf.setFont("Helvetica-Bold", 11)
                pdf.drawString(50, 800, "Patient Name")
                pdf.drawString(230, 800, "Doctor Name")
                pdf.drawString(380, 800, "Date")
                pdf.drawString(470, 800, "Time")
                pdf.setFont("Helvetica", 10)
                y = 760

            pdf.drawString(50, y, str(patient_name) if patient_name is not None else "")
            pdf.drawString(230, y, str(doctor_name) if doctor_name is not None else "")
            pdf.drawString(380, y, str(appt_date) if appt_date is not None else "")
            pdf.drawString(470, y, str(appt_time) if appt_time is not None else "")
            y -= 16

        pdf.save()
        print(f"\n✅ PDF report generated: {filename}")

    except Exception as e:
        print(f"\n❌ Error generating report: {e}")
