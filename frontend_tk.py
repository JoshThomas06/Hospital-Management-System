# frontend_tk.py
"""
Updated frontend_tk.py
- Single-menu entries (no "open in terminal")
- Clickable lists of doctors & patients: clicking opens that person's own calendar
- Separate Booking Calendar (for booking slots) accessible from Appointments menu
- General Calendar (menu item "Calendar")
- Adds missing DB columns safely if needed (non-destructive)
- Robust: UI handlers catch exceptions and show popups instead of crashing the app
Dependencies: customtkinter, pillow
Install: pip install customtkinter pillow
"""
import os, sys, sqlite3, shutil, traceback, calendar, re
from datetime import datetime, date, timedelta
import tkinter as tk
# add near other imports in frontend_tk.py
try:
    import stats_module
except Exception:
    stats_module = None


try:
    import customtkinter as ctk
    from PIL import Image, ImageTk
except Exception as e:
    raise SystemExit("Missing dependency. Run: pip install customtkinter pillow\n" + str(e))

# ---- Config ----
HERE = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(HERE, "hospital.db")
SLOT_MINUTES = 30  # slot granularity for calendars

# ---- DB helpers & safe schema updates ----
def connect_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def _col_exists(conn, table, col):
    cur = conn.cursor()
    cur.execute(f"PRAGMA table_info({table})")
    return any(r[1] == col for r in cur.fetchall())

def ensure_schema_compatibility():
    # Non-destructive migration: adds missing columns and copies legacy names.
    if not os.path.exists(DB_FILE):
        return
    bak = DB_FILE + ".backup"
    if not os.path.exists(bak):
        try:
            shutil.copy2(DB_FILE, bak)
        except Exception:
            pass
    conn = connect_db(); cur = conn.cursor()
    try:
        if not _col_exists(conn, "patients", "gender"):
            cur.execute("ALTER TABLE patients ADD COLUMN gender TEXT")
        if not _col_exists(conn, "patients", "no_of_days"):
            cur.execute("ALTER TABLE patients ADD COLUMN no_of_days INTEGER DEFAULT 1")
        if not _col_exists(conn, "patients", "preferred_date"):
            cur.execute("ALTER TABLE patients ADD COLUMN preferred_date TEXT")
        if _col_exists(conn, "patients", "num_days") and _col_exists(conn, "patients", "no_of_days"):
            cur.execute("UPDATE patients SET no_of_days = num_days WHERE (no_of_days IS NULL OR no_of_days = 0) AND (num_days IS NOT NULL)")
        if not _col_exists(conn, "doctors", "specialty"):
            cur.execute("ALTER TABLE doctors ADD COLUMN specialty TEXT")
        if _col_exists(conn, "doctors", "speciality") and _col_exists(conn, "doctors", "specialty"):
            cur.execute("UPDATE doctors SET specialty = speciality WHERE (specialty IS NULL OR specialty = '') AND (speciality IS NOT NULL)")
        if not _col_exists(conn, "doctors", "available_days"):
            cur.execute("ALTER TABLE doctors ADD COLUMN available_days TEXT")
        if not _col_exists(conn, "doctors", "available_time"):
            cur.execute("ALTER TABLE doctors ADD COLUMN available_time TEXT")
    except sqlite3.OperationalError:
        # Older sqlite or other issues: ignore (best-effort)
        pass
    finally:
        conn.commit()
        conn.close()

ensure_schema_compatibility()

# ---- small parsers ----
WEEKDAYS = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
def parse_available_days_field(s):
    if not s: return set(), set()
    explicit=set(); weekdays=set()
    for tok in re.split(r"[;,]", s):
        t = tok.strip()
        if not t: continue
        try:
            d = datetime.strptime(t, "%Y-%m-%d").date()
            explicit.add(d); continue
        except Exception:
            pass
        tw = t.strip().capitalize()
        for wd in WEEKDAYS:
            if tw.lower().startswith(wd[:3].lower()) or tw.lower()==wd.lower():
                weekdays.add(wd); break
    return explicit, weekdays

def parse_available_time_field(s):
    if not s: return None
    s = s.strip()
    if "-" in s:
        a,b = s.split("-",1)
        try:
            t0 = datetime.strptime(a.strip(), "%H:%M").time()
            t1 = datetime.strptime(b.strip(), "%H:%M").time()
            return (t0,t1)
        except Exception:
            return None
    else:
        try:
            t = datetime.strptime(s, "%H:%M").time()
            return (t,t)
        except Exception:
            return None

def generate_slots_for_range(start_time, end_time, minutes=SLOT_MINUTES):
    slots=[]
    dt = datetime.combine(date.today(), start_time)
    end_dt = datetime.combine(date.today(), end_time)
    # ensure forward direction
    if end_dt < dt:
        return slots
    while dt <= end_dt:
        slots.append(dt.time().strftime("%H:%M"))
        dt += timedelta(minutes=minutes)
        if len(slots)>500: break
    return slots

# ---- DB read/write functions used by frontend ----
def get_all_patients():
    conn = connect_db(); cur = conn.cursor()
    cur.execute("""
        SELECT id, name, age, COALESCE(gender,'') AS gender, contact, problem,
               COALESCE(no_of_days, num_days, 1) AS no_of_days, preferred_date
        FROM patients ORDER BY id
    """)
    rows = [dict(r) for r in cur.fetchall()]; conn.close()
    return rows

def get_all_doctors():
    conn = connect_db(); cur = conn.cursor()
    cur.execute("""
        SELECT id, name, COALESCE(specialty, speciality) AS specialty, contact, available_days, available_time
        FROM doctors ORDER BY id
    """)
    rows = [dict(r) for r in cur.fetchall()]; conn.close()
    return rows

def get_appointments_for_doctor_date(doctor_id, ymd):
    conn = connect_db(); cur = conn.cursor()
    cur.execute("""
        SELECT id, patient_id, patient_name, appointment_time
        FROM appointments WHERE doctor_id=? AND appointment_date=? ORDER BY appointment_time
    """,(doctor_id, ymd))
    rows = [dict(r) for r in cur.fetchall()]; conn.close(); return rows

def get_appointments_for_date(ymd):
    conn = connect_db(); cur = conn.cursor()
    cur.execute("""
        SELECT id, patient_id, doctor_id, patient_name, doctor_name, appointment_time
        FROM appointments WHERE appointment_date=? ORDER BY appointment_time
    """,(ymd,))
    rows=[dict(r) for r in cur.fetchall()]; conn.close(); return rows

def insert_patient(name, age=None, gender=None, contact=None, problem=None, no_of_days=1, preferred_date=None):
    conn = connect_db(); cur = conn.cursor()
    if not preferred_date: preferred_date = datetime.today().strftime("%Y-%m-%d")
    cur.execute("""
        INSERT INTO patients (name, age, gender, contact, problem, no_of_days, preferred_date)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (name, age, gender, contact, problem, int(no_of_days or 1), preferred_date))
    conn.commit(); pid = cur.lastrowid; conn.close(); return pid

def delete_patient(pid):
    conn = connect_db(); cur = conn.cursor()
    cur.execute("DELETE FROM appointments WHERE patient_id = ?", (pid,))
    cur.execute("DELETE FROM patients WHERE id = ?", (pid,))
    conn.commit(); conn.close()

def insert_doctor(name, specialty=None, contact=None, available_days=None, available_time=None):
    conn = connect_db(); cur = conn.cursor()
    cur.execute("""
        INSERT INTO doctors (name, specialty, contact, available_days, available_time)
        VALUES (?, ?, ?, ?, ?)
    """, (name, specialty, contact, available_days, available_time))
    conn.commit(); did = cur.lastrowid; conn.close(); return did

def delete_doctor(did):
    conn = connect_db(); cur = conn.cursor()
    cur.execute("DELETE FROM appointments WHERE doctor_id = ?", (did,))
    cur.execute("DELETE FROM doctors WHERE id = ?", (did,))
    conn.commit(); conn.close()

def insert_appointment(patient_id, doctor_id, app_date, app_time):
    conn = connect_db(); cur = conn.cursor()
    cur.execute("SELECT name FROM patients WHERE id = ?", (patient_id,))
    p = cur.fetchone(); 
    if not p: conn.close(); raise ValueError("Patient not found")
    cur.execute("SELECT name FROM doctors WHERE id = ?", (doctor_id,))
    d = cur.fetchone();
    if not d: conn.close(); raise ValueError("Doctor not found")
    cur.execute("""
        INSERT INTO appointments (patient_id, doctor_id, patient_name, doctor_name, appointment_date, appointment_time)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (patient_id, doctor_id, p["name"], d["name"], app_date, app_time))
    conn.commit(); aid = cur.lastrowid; conn.close(); return aid

def delete_appointment(aid):
    conn = connect_db(); cur = conn.cursor()
    cur.execute("DELETE FROM appointments WHERE id = ?", (aid,))
    conn.commit(); conn.close()

def generate_report_file():
    conn = connect_db(); cur = conn.cursor()
    cur.execute("SELECT appointment_date, appointment_time, patient_name, doctor_name FROM appointments ORDER BY appointment_date, appointment_time")
    rows = cur.fetchall(); conn.close()
    if not rows: return None
    now = datetime.now().strftime("%Y%m%d_%H%M%S")
    fname = os.path.join(HERE, f"appointments_report_{now}.txt")
    with open(fname, "w", encoding="utf-8") as fh:
        fh.write("Appointments Report\nGenerated: " + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + "\n\n")
        fh.write("{:<12}{:<8}{:<20}{:<20}\n".format("Date","Time","Patient","Doctor"))
        fh.write("-"*70 + "\n")
        for r in rows:
            fh.write("{:<12}{:<8}{:<20}{:<20}\n".format(r["appointment_date"], r["appointment_time"], r["patient_name"][:20], r["doctor_name"][:20]))
    return fname

# ---- UI ----
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class FrontendApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("OrthoCare — Desktop")
        self.geometry("1100x700"); self.minsize(980,560)

        self.sidebar = ctk.CTkFrame(self, width=260, corner_radius=12)
        self.sidebar.pack(side="left", fill="y", padx=12, pady=12)
        self.content = ctk.CTkFrame(self, corner_radius=12)
        self.content.pack(side="right", expand=True, fill="both", padx=12, pady=12)

        ctk.CTkLabel(self.sidebar, text="Menu", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=(12,8))
        btn_cfg = {"width":220, "height":46, "corner_radius":10, "font":ctk.CTkFont(size=13, weight="bold")}
        ctk.CTkButton(self.sidebar, text="Patients", command=self.show_patients, **btn_cfg).pack(pady=6)
        ctk.CTkButton(self.sidebar, text="Doctors", command=self.show_doctors, **btn_cfg).pack(pady=6)
        ctk.CTkButton(self.sidebar, text="Appointments (Book/List)", command=self.show_appointments, **btn_cfg).pack(pady=6)
        ctk.CTkButton(self.sidebar, text="Booking Calendar", command=self.show_booking_calendar, **btn_cfg).pack(pady=6)
        ctk.CTkButton(self.sidebar, text="General Calendar", command=self.show_general_calendar, **btn_cfg).pack(pady=6)
        ctk.CTkButton(self.sidebar, text="Reports", command=self.show_reports, **btn_cfg).pack(pady=6)
        ctk.CTkButton(self.sidebar, text="Exit", fg_color="#b02a2a", hover_color="#a02020", command=self.quit, **btn_cfg).pack(side="bottom", pady=12)
        ctk.CTkButton(self.sidebar, text="Statistics", command=self.open_statistics, **btn_cfg).pack(pady=6)

        self.current_frame = None
        self.show_welcome()

    def safe_call(self, fn, *a, **kw):
        # wrapper to call UI handlers safely
        try:
            return fn(*a, **kw)
        except Exception as e:
            tb = traceback.format_exc()
            self._popup("Error", f"{str(e)}\n\nTraceback:\n{tb[:1000]}")
            return None

    def clear_content(self):
        if self.current_frame:
            self.current_frame.destroy(); self.current_frame = None

    def show_welcome(self):
        self.clear_content()
        f = ctk.CTkFrame(self.content, corner_radius=12); f.pack(fill="both", expand=True, padx=12, pady=12)
        ctk.CTkLabel(f, text="OrthoCare", font=ctk.CTkFont(size=26, weight="bold")).pack(pady=(18,6))
        ctk.CTkLabel(f, text="Click a menu item. Click a doctor or patient entry to view that person's calendar.").pack(pady=6)
        self.current_frame = f

    # ---- Patients UI (list clickable -> patient calendar) ----
    def show_patients(self):
        return self.safe_call(self._show_patients_impl)

    def _show_patients_impl(self):
        self.clear_content()
        f = ctk.CTkFrame(self.content, corner_radius=10); f.pack(fill="both", expand=True, padx=12, pady=12)
        ctk.CTkLabel(f, text="Patients", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=8)
        frame = ctk.CTkFrame(f); frame.pack(fill="both", expand=True, padx=8, pady=8)
        left = ctk.CTkFrame(frame, width=360); left.pack(side="left", fill="y", padx=8, pady=8)
        right = ctk.CTkFrame(frame); right.pack(side="right", expand=True, fill="both", padx=8, pady=8)

        # use native Listbox (clickable) for patients
        self.patient_listbox_native = tk.Listbox(left, width=50, height=28)
        self.patient_listbox_native.pack(side="left", fill="y", padx=6, pady=6)
        self.patient_listbox_native.bind("<<ListboxSelect>>", self._on_patient_selected)
        self.refresh_patient_list()

        # add form on right
        ctk.CTkLabel(right, text="Add patient", font=ctk.CTkFont(size=14)).pack(pady=(8,6))
        self.p_name = ctk.CTkEntry(right, placeholder_text="Name"); self.p_name.pack(pady=6, padx=12, fill="x")
        self.p_age = ctk.CTkEntry(right, placeholder_text="Age"); self.p_age.pack(pady=6, padx=12, fill="x")
        self.p_gender = ctk.CTkEntry(right, placeholder_text="Gender"); self.p_gender.pack(pady=6, padx=12, fill="x")
        self.p_contact = ctk.CTkEntry(right, placeholder_text="Contact"); self.p_contact.pack(pady=6, padx=12, fill="x")
        self.p_problem = ctk.CTkEntry(right, placeholder_text="Problem"); self.p_problem.pack(pady=6, padx=12, fill="x")
        self.p_days = ctk.CTkEntry(right, placeholder_text="Number of days (1)"); self.p_days.pack(pady=6, padx=12, fill="x")
        self.p_start = ctk.CTkEntry(right, placeholder_text="Preferred start (YYYY-MM-DD)"); self.p_start.pack(pady=6, padx=12, fill="x")
        ctk.CTkButton(right, text="Add", command=self.on_add_patient).pack(pady=10)
        ctk.CTkButton(right, text="Delete Selected", fg_color="#b02a2a", hover_color="#a02020", command=self.on_delete_selected_patient).pack(pady=6)
        self.current_frame = f

    def refresh_patient_list(self):
        rows = get_all_patients()
        lb = getattr(self, "patient_listbox_native", None)
        if lb is None:
            return
        lb.delete(0, "end")
        for r in rows:
            display = f"{r['id']}: {r['name']}  | Age:{r.get('age','-')} | Gender:{r.get('gender','-')} | Start:{r.get('preferred_date','-')}"
            lb.insert("end", display)

    def _on_patient_selected(self, event):
        try:
            sel = event.widget.curselection()
            if not sel: return
            idx = sel[0]; text = event.widget.get(idx)
            pid = int(text.split(":")[0])
            # open patient calendar window
            self.safe_call(self.open_person_calendar, person_type="patient", person_id=pid)
        except Exception as e:
            self._popup("Error", str(e))

    def on_add_patient(self):
        return self.safe_call(self._on_add_patient_impl)
    def _on_add_patient_impl(self):
        name = self.p_name.get().strip()
        if not name:
            self._popup("Validation", "Enter name"); return
        age = self.p_age.get().strip() or None
        gender = self.p_gender.get().strip() or None
        contact = self.p_contact.get().strip() or None
        problem = self.p_problem.get().strip() or None
        days = int(self.p_days.get().strip() or 1)
        start = self.p_start.get().strip() or datetime.today().strftime("%Y-%m-%d")
        insert_patient(name, age, gender, contact, problem, days, start)
        self._popup("Success", "Patient added")
        self.refresh_patient_list()
        for w in (self.p_name, self.p_age, self.p_gender, self.p_contact, self.p_problem, self.p_days, self.p_start):
            w.delete(0, "end")

    def on_delete_selected_patient(self):
        return self.safe_call(self._on_delete_selected_patient_impl)
    def _on_delete_selected_patient_impl(self):
        lb = getattr(self, "patient_listbox_native", None)
        if not lb: return
        sel = lb.curselection()
        if not sel:
            self._popup("Info", "Select a patient first"); return
        text = lb.get(sel[0]); pid = int(text.split(":")[0])
        delete_patient(pid)
        self._popup("Deleted", f"Patient {pid} deleted")
        self.refresh_patient_list()

    # ---- Doctors UI (list clickable -> doctor calendar) ----
    def show_doctors(self):
        return self.safe_call(self._show_doctors_impl)

    def _show_doctors_impl(self):
        self.clear_content()
        f = ctk.CTkFrame(self.content, corner_radius=10); f.pack(fill="both", expand=True, padx=12, pady=12)
        ctk.CTkLabel(f, text="Doctors", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=8)
        frame = ctk.CTkFrame(f); frame.pack(fill="both", expand=True, padx=8, pady=8)
        left = ctk.CTkFrame(frame, width=360); left.pack(side="left", fill="y", padx=8, pady=8)
        right = ctk.CTkFrame(frame); right.pack(side="right", expand=True, fill="both", padx=8, pady=8)

        self.doctor_listbox_native = tk.Listbox(left, width=50, height=28)
        self.doctor_listbox_native.pack(side="left", fill="y", padx=6, pady=6)
        self.doctor_listbox_native.bind("<<ListboxSelect>>", self._on_doctor_selected)
        self.refresh_doctor_list()

        ctk.CTkLabel(right, text="Add doctor", font=ctk.CTkFont(size=14)).pack(pady=(8,6))
        self.d_name = ctk.CTkEntry(right, placeholder_text="Name"); self.d_name.pack(pady=6, padx=12, fill="x")
        self.d_specialty = ctk.CTkEntry(right, placeholder_text="Specialty"); self.d_specialty.pack(pady=6, padx=12, fill="x")
        self.d_contact = ctk.CTkEntry(right, placeholder_text="Contact"); self.d_contact.pack(pady=6, padx=12, fill="x")
        self.d_avail_days = ctk.CTkEntry(right, placeholder_text="Available days (Mon,Wed or YYYY-MM-DD...)"); self.d_avail_days.pack(pady=6, padx=12, fill="x")
        self.d_avail_time = ctk.CTkEntry(right, placeholder_text="Available time (HH:MM or HH:MM-HH:MM)"); self.d_avail_time.pack(pady=6, padx=12, fill="x")
        ctk.CTkButton(right, text="Add", command=self.on_add_doctor).pack(pady=10)
        ctk.CTkButton(right, text="Delete Selected", fg_color="#b02a2a", hover_color="#a02020", command=self.on_delete_selected_doctor).pack(pady=6)
        self.current_frame = f

    def refresh_doctor_list(self):
        rows = get_all_doctors()
        lb = getattr(self, "doctor_listbox_native", None)
        if lb is None: return
        lb.delete(0, "end")
        for r in rows:
            display = f"{r['id']}: {r['name']}  | Specialty:{r.get('specialty','-')} | Avail:{r.get('available_days','-')} @ {r.get('available_time','-')}"
            lb.insert("end", display)

    def _on_doctor_selected(self, event):
        try:
            sel = event.widget.curselection()
            if not sel: return
            idx = sel[0]; text = event.widget.get(idx); did = int(text.split(":")[0])
            self.safe_call(self.open_person_calendar, person_type="doctor", person_id=did)
        except Exception as e:
            self._popup("Error", str(e))

    def on_add_doctor(self):
        return self.safe_call(self._on_add_doctor_impl)
    def _on_add_doctor_impl(self):
        name = self.d_name.get().strip()
        if not name:
            self._popup("Validation", "Enter name"); return
        specialty = self.d_specialty.get().strip() or None
        contact = self.d_contact.get().strip() or None
        avail_days = self.d_avail_days.get().strip() or None
        avail_time = self.d_avail_time.get().strip() or None
        insert_doctor(name, specialty, contact, avail_days, avail_time)
        self._popup("Success", "Doctor added")
        self.refresh_doctor_list()
        for w in (self.d_name, self.d_specialty, self.d_contact, self.d_avail_days, self.d_avail_time):
            w.delete(0, "end")

    def on_delete_selected_doctor(self):
        return self.safe_call(self._on_delete_selected_doctor_impl)
    def _on_delete_selected_doctor_impl(self):
        lb = getattr(self, "doctor_listbox_native", None)
        if not lb: return
        sel = lb.curselection()
        if not sel: self._popup("Info", "Select doctor first"); return
        text = lb.get(sel[0]); did = int(text.split(":")[0])
        delete_doctor(did)
        self._popup("Deleted", f"Doctor {did} deleted")
        self.refresh_doctor_list()

    # ---- Appointments UI (list + booking form) ----
    def show_appointments(self):
        return self.safe_call(self._show_appointments_impl)
    def _show_appointments_impl(self):
        self.clear_content()
        f = ctk.CTkFrame(self.content, corner_radius=10); f.pack(fill="both", expand=True, padx=12, pady=12)
        ctk.CTkLabel(f, text="Appointments", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=8)
        frame = ctk.CTkFrame(f); frame.pack(fill="both", expand=True, padx=8, pady=8)
        left = ctk.CTkFrame(frame, width=360); left.pack(side="left", fill="y", padx=8, pady=8)
        right = ctk.CTkFrame(frame); right.pack(side="right", expand=True, fill="both", padx=8, pady=8)

        patients = get_all_patients(); doctors = get_all_doctors()
        pvals = [f"{p['id']}: {p['name']}" for p in patients] or ["No patients"]
        dvals = [f"{d['id']}: {d['name']}" for d in doctors] or ["No doctors"]

        ctk.CTkLabel(left, text="Book appointment", font=ctk.CTkFont(size=14)).pack(pady=(8,6))
        self.book_patient_cb = ctk.CTkComboBox(left, values=pvals); self.book_patient_cb.pack(pady=6, padx=8)
        self.book_doctor_cb = ctk.CTkComboBox(left, values=dvals); self.book_doctor_cb.pack(pady=6, padx=8)
        self.app_date = ctk.CTkEntry(left, placeholder_text="Date (YYYY-MM-DD)"); self.app_time = ctk.CTkEntry(left, placeholder_text="Time (HH:MM)")
        self.app_date.pack(pady=6, padx=8); self.app_time.pack(pady=6, padx=8)
        ctk.CTkButton(left, text="Book", command=self.on_book_appointment).pack(pady=8)

        ctk.CTkLabel(right, text="Upcoming appointments", font=ctk.CTkFont(size=14)).pack(pady=(6,4))
        self.appt_box = ctk.CTkTextbox(right, height=480, fg_color="#0f1720"); self.appt_box.pack(fill="both", padx=8, pady=8)
        self.refresh_upcoming_appointments()
        self.current_frame = f

    def refresh_upcoming_appointments(self):
        rows = []
        conn = connect_db(); cur = conn.cursor()
        try:
            cur.execute("SELECT id, appointment_date, appointment_time, patient_name, doctor_name FROM appointments ORDER BY appointment_date, appointment_time LIMIT 400")
            rows = cur.fetchall()
        finally:
            conn.close()
        self.appt_box.configure(state="normal"); self.appt_box.delete("0.0", "end")
        if not rows:
            self.appt_box.insert("0.0", "No appointments.\n")
        else:
            for r in rows:
                self.appt_box.insert("end", f"{r['appointment_date']} {r['appointment_time']} | {r['patient_name']} -> {r['doctor_name']} (id:{r['id']})\n")
        self.appt_box.configure(state="disabled")

    def on_book_appointment(self):
        return self.safe_call(self._on_book_appointment_impl)
    def _on_book_appointment_impl(self):
        psel = self.book_patient_cb.get(); dsel = self.book_doctor_cb.get()
        if ":" not in psel or ":" not in dsel:
            self._popup("Validation", "Choose patient and doctor"); return
        pid = int(psel.split(":")[0]); did = int(dsel.split(":")[0])
        dt = self.app_date.get().strip(); tm = self.app_time.get().strip()
        try:
            datetime.strptime(dt, "%Y-%m-%d")
            datetime.strptime(tm, "%H:%M")
        except Exception:
            self._popup("Validation", "Date must be YYYY-MM-DD and time HH:MM"); return
        insert_appointment(pid, did, dt, tm)
        self._popup("Booked", f"Appointment booked {dt} {tm}")
        self.refresh_upcoming_appointments()

    # ---- Booking Calendar (separate calendar for booking) ----
    def show_booking_calendar(self):
        return self.safe_call(self._show_booking_calendar_impl)
    def _show_booking_calendar_impl(self):
        self.clear_content()
        f = ctk.CTkFrame(self.content, corner_radius=10); f.pack(fill="both", expand=True, padx=12, pady=12)
        ctk.CTkLabel(f, text="Booking Calendar", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=8)
        ctrl = ctk.CTkFrame(f); ctrl.pack(pady=6)
        docs = get_all_doctors()
        self.booking_doctor_map = {f"{d['id']}: {d['name']}": d['id'] for d in docs}
        self.booking_doctor_cb = ctk.CTkComboBox(ctrl, values=list(self.booking_doctor_map.keys()) or ["Select doctor"], width=260)
        self.booking_doctor_cb.pack(side="left", padx=8)
        self.year_entry_b = ctk.CTkEntry(ctrl, width=80, placeholder_text=str(datetime.today().year)); self.year_entry_b.pack(side="left", padx=6)
        self.month_entry_b = ctk.CTkEntry(ctrl, width=60, placeholder_text=str(datetime.today().month)); self.month_entry_b.pack(side="left", padx=6)
        ctk.CTkButton(ctrl, text="Show", command=self.on_show_booking_calendar).pack(side="left", padx=8)
        self.booking_frame = ctk.CTkFrame(f, corner_radius=8); self.booking_frame.pack(fill="both", expand=True, padx=12, pady=12)
        self.on_show_booking_calendar()
        self.current_frame = f

    def on_show_booking_calendar(self):
        return self.safe_call(self._on_show_booking_calendar_impl)
    def _on_show_booking_calendar_impl(self):
        yr = self.year_entry_b.get().strip() or str(datetime.today().year)
        mo = self.month_entry_b.get().strip() or str(datetime.today().month)
        try:
            y=int(yr); m=int(mo); assert 1<=m<=12
        except Exception:
            self._popup("Validation", "Enter valid year/month"); return
        doc_sel = self.booking_doctor_cb.get()
        if ":" not in doc_sel:
            self._popup("Select doctor", "Choose a doctor to book slots for"); return
        did = self.booking_doctor_map.get(doc_sel)
        # reuse calendar grid with doctor-specific availability indicator; click opens day detail with booking
        for w in self.booking_frame.winfo_children(): w.destroy()
        cal = calendar.monthcalendar(y,m)
        header = ctk.CTkFrame(self.booking_frame); header.pack(fill="x", pady=(4,6))
        for wd in ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]:
            ctk.CTkLabel(header, text=wd, width=100).pack(side="left", expand=True)
        for week in cal:
            row = ctk.CTkFrame(self.booking_frame); row.pack(fill="x", pady=4)
            for day in week:
                if day==0:
                    box = ctk.CTkFrame(row, width=120, height=80, fg_color="#0b0c0d"); box.pack_propagate(False); box.pack(side="left", expand=True, padx=6); continue
                this_date = date(y,m,day)
                # check availability
                docs = get_all_doctors()
                d = next((x for x in docs if x['id']==did), None)
                badge = ""; color="#0f1720"
                if d:
                    explicit, weekdays = parse_available_days_field(d.get('available_days'))
                    is_avail = (this_date in explicit) or (this_date.strftime("%A") in weekdays)
                    time_range = parse_available_time_field(d.get('available_time'))
                    if not is_avail or not time_range:
                        badge="No avail"; color="#3a3a3a"
                    else:
                        slots = generate_slots_for_range(time_range[0], time_range[1], SLOT_MINUTES)
                        booked = get_appointments_for_doctor_date(did, this_date.strftime("%Y-%m-%d"))
                        booked_times = {b['appointment_time'] for b in booked}
                        if len(booked_times)>=len(slots): badge="Full"; color="#7a1f1f"
                        elif len(booked_times)==0: badge="Empty"; color="#114411"
                        else: badge=f"{len(booked_times)}/{len(slots)}"; color="#7a5b00"
                box = ctk.CTkFrame(row, width=120, height=80, fg_color=color, corner_radius=8); box.pack_propagate(False); box.pack(side="left", expand=True, padx=6)
                ctk.CTkLabel(box, text=str(day), font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="n", pady=(8,0))
                if badge: ctk.CTkLabel(box, text=badge, font=ctk.CTkFont(size=10)).pack(anchor="s", pady=(0,8))
                box.bind("<Button-1>", lambda e, ddate=this_date, didv=did: self.open_day_detail(ddate, didv))

    # ---- General Calendar (third calendar, view-only of all appointments) ----
    def show_general_calendar(self):
        return self.safe_call(self._show_general_calendar_impl)
    def _show_general_calendar_impl(self):
        self.clear_content()
        f = ctk.CTkFrame(self.content, corner_radius=10); f.pack(fill="both", expand=True, padx=12, pady=12)
        ctk.CTkLabel(f, text="General Calendar (all doctors/patients)", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=8)
        ctrl = ctk.CTkFrame(f); ctrl.pack()
        self.year_entry_g = ctk.CTkEntry(ctrl, width=90, placeholder_text=str(datetime.today().year)); self.year_entry_g.pack(side="left", padx=6)
        self.month_entry_g = ctk.CTkEntry(ctrl, width=60, placeholder_text=str(datetime.today().month)); self.month_entry_g.pack(side="left", padx=6)
        ctk.CTkButton(ctrl, text="Show", command=self.on_show_general_calendar).pack(side="left", padx=8)
        self.general_cal_frame = ctk.CTkFrame(f, corner_radius=8); self.general_cal_frame.pack(fill="both", expand=True, padx=12, pady=12)
        self.on_show_general_calendar()
        self.current_frame = f

    def on_show_general_calendar(self):
        return self.safe_call(self._on_show_general_calendar_impl)
    def _on_show_general_calendar_impl(self):
        yr = self.year_entry_g.get().strip() or str(datetime.today().year)
        mo = self.month_entry_g.get().strip() or str(datetime.today().month)
        try:
            y=int(yr); m=int(mo); assert 1<=m<=12
        except Exception:
            self._popup("Validation","Enter valid year and month"); return
        for w in self.general_cal_frame.winfo_children(): w.destroy()
        cal = calendar.monthcalendar(y,m)
        header = ctk.CTkFrame(self.general_cal_frame); header.pack(fill="x", pady=(4,6))
        for wd in ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]:
            ctk.CTkLabel(header, text=wd, width=100).pack(side="left", expand=True)
        for week in cal:
            row = ctk.CTkFrame(self.general_cal_frame); row.pack(fill="x", pady=4)
            for day in week:
                if day==0:
                    box = ctk.CTkFrame(row, width=120, height=80, fg_color="#0b0c0d"); box.pack_propagate(False); box.pack(side="left", expand=True, padx=6); continue
                this_date = date(y,m,day)
                apps = get_appointments_for_date(this_date.strftime("%Y-%m-%d"))
                if apps:
                    color="#7a5b00"; badge=f"{len(apps)} appt(s)"
                else:
                    color="#0f1720"; badge=""
                box = ctk.CTkFrame(row, width=120, height=80, fg_color=color, corner_radius=8); box.pack_propagate(False); box.pack(side="left", expand=True, padx=6)
                ctk.CTkLabel(box, text=str(day), font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="n", pady=(8,0))
                if badge: ctk.CTkLabel(box, text=badge, font=ctk.CTkFont(size=10)).pack(anchor="s", pady=(0,8))
                box.bind("<Button-1>", lambda e, ddate=this_date: self.open_day_detail(ddate, None))

    # ---- Day detail (doctor-specific or general) ----
    def open_day_detail(self, dt: date, doctor_id):
        return self.safe_call(self._open_day_detail_impl, dt, doctor_id)

    def _open_day_detail_impl(self, dt: date, doctor_id):
        dlg = ctk.CTkToplevel(self); dlg.title(f"Day: {dt.strftime('%Y-%m-%d')}")
        dlg.geometry("720x560")
        ctk.CTkLabel(dlg, text=f"Date: {dt.strftime('%Y-%m-%d')}", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=(8,6))
        frame = ctk.CTkFrame(dlg); frame.pack(fill="both", expand=True, padx=8, pady=8)
        left = ctk.CTkFrame(frame, width=320); left.pack(side="left", fill="y", padx=8, pady=8)
        right = ctk.CTkFrame(frame); right.pack(side="right", expand=True, fill="both", padx=8, pady=8)
        if doctor_id is None:
            # general view: list all appointments that day
            rows = get_appointments_for_date(dt.strftime("%Y-%m-%d"))
            box = ctk.CTkTextbox(right, height=420); box.pack(fill="both", padx=8, pady=8)
            if not rows: box.insert("0.0","No appointments on this date.\n")
            else:
                for r in rows:
                    box.insert("end", f"{r['appointment_time']} | Dr: {r['doctor_name']} | {r['patient_name']} (id:{r['id']})\n")
            box.configure(state="disabled"); return

        # doctor-specific day: show slots (available/booked) and allow book/delete
        doctors = get_all_doctors()
        d = next((x for x in doctors if x['id'] == doctor_id), None)
        if not d:
            ctk.CTkLabel(left, text="Doctor not found").pack(); return
        ctk.CTkLabel(left, text=f"Dr {d['name']} (ID {d['id']})", font=ctk.CTkFont(size=12, weight="bold")).pack(pady=(6,4))
        ctk.CTkLabel(left, text=f"Specialty: {d.get('specialty','-')}").pack(anchor="w", padx=8)
        ctk.CTkLabel(left, text=f"Availability: {d.get('available_days','-')}  @ {d.get('available_time','-')}").pack(anchor="w", padx=8)

        explicit, weekdays = parse_available_days_field(d.get('available_days'))
        allowed_day = (dt in explicit) or (dt.strftime("%A") in weekdays)
        time_range = parse_available_time_field(d.get('available_time'))
        scroll = ctk.CTkScrollableFrame(right); scroll.pack(fill="both", expand=True, padx=8, pady=8)
        if not allowed_day or not time_range:
            ctk.CTkLabel(scroll, text="Doctor not available this day").pack(padx=10, pady=10); return
        slots = generate_slots_for_range(time_range[0], time_range[1], SLOT_MINUTES)
        booked = {r['appointment_time']: r for r in get_appointments_for_doctor_date(doctor_id, dt.strftime("%Y-%m-%d"))}
        patients = get_all_patients(); patient_map = {f"{p['id']}: {p['name']}": p['id'] for p in patients}
        for s in slots:
            rowf = ctk.CTkFrame(scroll, corner_radius=6); rowf.pack(fill="x", padx=8, pady=6)
            ctk.CTkLabel(rowf, text=s, width=100).pack(side="left", padx=8)
            if s in booked:
                info = booked[s]
                ctk.CTkLabel(rowf, text=f"Booked: {info['patient_name']}", anchor="w").pack(side="left", padx=8)
                def make_delete(aid):
                    return lambda: (delete_appointment(aid), self._popup("Deleted", "Appointment removed"), dlg.destroy(), self.safe_call(self.on_show_booking_calendar))
                ctk.CTkButton(rowf, text="Delete", fg_color="#b02a2a", hover_color="#a02020", command=make_delete(info['id'])).pack(side="right", padx=8)
            else:
                ctk.CTkLabel(rowf, text="Available").pack(side="left", padx=8)
                combo = ctk.CTkComboBox(rowf, values=list(patient_map.keys()) or ["No patients"])
                combo.pack(side="right", padx=8)
                def make_book(slot, combo_cb):
                    def _b():
                        sel = combo_cb.get()
                        if ":" not in sel:
                            self._popup("Validation", "Select patient"); return
                        pid = int(sel.split(":")[0])
                        try:
                            insert_appointment(pid, doctor_id, dt.strftime("%Y-%m-%d"), slot)
                            self._popup("Booked", f"Slot {slot} booked"); dlg.destroy(); self.safe_call(self.on_show_booking_calendar)
                        except Exception as e:
                            self._popup("Error", str(e))
                    return _b
                ctk.CTkButton(rowf, text="Book", command=make_book(s, combo)).pack(side="right", padx=8)

    # ---- Reports ----
    def show_reports(self):
        return self.safe_call(self._show_reports_impl)
    def _show_reports_impl(self):
        self.clear_content()
        f = ctk.CTkFrame(self.content, corner_radius=10); f.pack(fill="both", expand=True, padx=12, pady=12)
        ctk.CTkLabel(f, text="Reports", font=ctk.CTkFont(size=18, weight="bold")).pack(pady=8)
        ctk.CTkButton(f, text="Generate appointments report", command=self.on_generate_report).pack(pady=12)
        self.current_frame = f

    def on_generate_report(self):
        try:
            fname = generate_report_file()
            if fname: self._popup("Report saved", f"Report saved as: {fname}")
            else: self._popup("No data", "No appointments to generate report")
        except Exception as e:
            self._popup("Error", str(e))

    # ---- Small utilities ----
    def _popup(self, title, message):
        dlg = ctk.CTkToplevel(self); dlg.title(title)
        txt = ctk.CTkLabel(dlg, text=message, wraplength=600, justify="left")
        txt.pack(padx=12, pady=12)
        ctk.CTkButton(dlg, text="OK", command=dlg.destroy).pack(pady=(0,12))

    def open_statistics(self):
        try:
            if stats_module is None:
                self._popup("Missing module", "stats_module.py is not installed in the project folder.")
                return
        # stats_module.show_stats expects a parent tkinter window
        # customtkinter inherits from tk, so pass self
            stats_module.show_stats(self)
        except Exception as e:
            self._popup("Error", f"Could not open statistics window:\n{e}")


    def open_person_calendar(self, person_type, person_id):
        # person_type: 'doctor' or 'patient'
        if person_type == "doctor":
            # show a doctor-specific calendar popup with their availability & appointments
            # reuse open_day_detail via clicking a mini-calendar inside the popup
            doctors = get_all_doctors(); d = next((x for x in doctors if x['id']==person_id), None)
            if not d:
                self._popup("Error", "Doctor not found"); return
            # create popup with month view and allow clicking days -> open_day_detail with doctor id
            dlg = ctk.CTkToplevel(self); dlg.title(f"Doctor Calendar — Dr {d['name']}")
            dlg.geometry("720x560")
            ctk.CTkLabel(dlg, text=f"Dr {d['name']} (ID {d['id']})", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=(8,6))
            ctrl = ctk.CTkFrame(dlg); ctrl.pack(pady=6)
            year_e = ctk.CTkEntry(ctrl, width=80, placeholder_text=str(datetime.today().year)); year_e.pack(side="left", padx=6)
            month_e = ctk.CTkEntry(ctrl, width=60, placeholder_text=str(datetime.today().month)); month_e.pack(side="left", padx=6)
            cal_frame = ctk.CTkFrame(dlg); cal_frame.pack(fill="both", expand=True, padx=12, pady=12)
            def render_doc_cal():
                yr = year_e.get().strip() or str(datetime.today().year)
                mo = month_e.get().strip() or str(datetime.today().month)
                try:
                    y=int(yr); m=int(mo); assert 1<=m<=12
                except:
                    self._popup("Validation", "Enter valid year/month"); return
                for w in cal_frame.winfo_children(): w.destroy()
                mc = calendar.monthcalendar(y,m)
                header = ctk.CTkFrame(cal_frame); header.pack(fill="x", pady=(4,6))
                for wd in ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]:
                    ctk.CTkLabel(header, text=wd, width=100).pack(side="left", expand=True)
                for week in mc:
                    row = ctk.CTkFrame(cal_frame); row.pack(fill="x", pady=4)
                    for day in week:
                        if day==0:
                            box = ctk.CTkFrame(row, width=120, height=80, fg_color="#0b0c0d"); box.pack_propagate(False); box.pack(side="left", expand=True, padx=6); continue
                        this_date = date(y,m,day)
                        explicit, weekdays = parse_available_days_field(d.get('available_days'))
                        is_avail = (this_date in explicit) or (this_date.strftime("%A") in weekdays)
                        time_range = parse_available_time_field(d.get('available_time'))
                        apps = get_appointments_for_doctor_date(person_id, this_date.strftime("%Y-%m-%d"))
                        if not is_avail or not time_range:
                            color="#3a3a3a"; badge="No avail"
                        else:
                            slots = generate_slots_for_range(time_range[0], time_range[1], SLOT_MINUTES)
                            booked_times = {a['appointment_time'] for a in apps}
                            if len(booked_times) >= len(slots): color="#7a1f1f"; badge="Full"
                            elif not booked_times: color="#114411"; badge="Empty"
                            else: color="#7a5b00"; badge=f"{len(booked_times)}/{len(slots)}"
                        box = ctk.CTkFrame(row, width=120, height=80, fg_color=color, corner_radius=8); box.pack_propagate(False); box.pack(side="left", expand=True, padx=6)
                        ctk.CTkLabel(box, text=str(day), font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="n", pady=(8,0))
                        if badge: ctk.CTkLabel(box, text=badge, font=ctk.CTkFont(size=10)).pack(anchor="s", pady=(0,8))
                        box.bind("<Button-1>", lambda e, ddate=this_date, did=person_id: self.open_day_detail(ddate, did))
            ctk.CTkButton(ctrl, text="Show", command=render_doc_cal).pack(side="left", padx=6)
            render_doc_cal()

        elif person_type == "patient":
            # patient calendar: show appointments for that patient by date (list) and provide quick actions
            patients = get_all_patients(); p = next((x for x in patients if x['id']==person_id), None)
            if not p:
                self._popup("Error", "Patient not found"); return
            dlg = ctk.CTkToplevel(self); dlg.title(f"Patient Calendar — {p['name']}")
            dlg.geometry("720x560")
            ctk.CTkLabel(dlg, text=f"{p['name']} (ID {p['id']})", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=(8,6))
            rows = []
            conn = connect_db(); cur = conn.cursor()
            try:
                cur.execute("SELECT id, appointment_date, appointment_time, doctor_name FROM appointments WHERE patient_id=? ORDER BY appointment_date, appointment_time", (person_id,))
                rows = cur.fetchall()
            finally:
                conn.close()
            box = ctk.CTkTextbox(dlg, height=420); box.pack(fill="both", padx=8, pady=8)
            if not rows:
                box.insert("0.0","No appointments for this patient.\n")
            else:
                for r in rows:
                    box.insert("end", f"{r['appointment_date']} {r['appointment_time']} | Dr {r['doctor_name']} (appt id:{r['id']})\n")
            box.configure(state="disabled")
        else:
            self._popup("Error", "Unknown person type")

def run_app():
    app = FrontendApp(); app.mainloop()

if __name__ == "__main__":
    run_app()
