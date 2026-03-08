# 🏥 Smart Hospital Appointment Management System

A Python-based hospital appointment management system with a **Kivy-powered graphical user interface (GUI)** that allows administrators to manage patients, doctors, and appointments efficiently.

The system integrates **database management, appointment scheduling, calendar visualization, and report generation** into a single application.

This project was designed as a **modular desktop application**, where backend functionality is separated into modules and controlled through a central **Kivy front-end interface**.

---

# 🚀 Features

## 👤 Patient Management
- Register new patients
- Store patient information in a SQLite database
- View all registered patients

## 👨‍⚕️ Doctor Management
- Register doctors with specialization
- Store doctor availability
- View doctor details

## 📅 Appointment Scheduling
- Book appointments using **Patient ID** and **Doctor ID**
- Automatically assign appointments based on doctor availability
- Support multiple appointment days for treatment sessions

## 🗓 Calendar Visualization
- Displays the monthly calendar
- Highlights booked appointment dates
- Shows patient name, doctor name, and appointment time

## 📊 Report Generation
- Generate appointment reports
- Export patient and appointment data for administrative use

## 🖥 Graphical User Interface
Built with **Kivy**
- Simple interactive interface
- Allows users to run backend modules through buttons

---

# 🏗 Project Architecture

The system follows a **modular architecture** where each component performs a specific task.

```
APPproject/
│
├── main.py                  # Entry point of the application
├── frontend_app.py          # Kivy GUI frontend
│
├── database.py              # Database connection and setup
│
├── patient_module.py        # Patient management
├── doctor_module.py         # Doctor management
├── appointment_module.py    # Appointment scheduling
│
├── calendar_view.py         # Calendar visualization
├── report_module.py         # Report generation
│
└── hospital.db              # SQLite database (created automatically)
```

---

# Architecture Flow

```
Frontend (Kivy GUI)
        │
        ▼
Main Controller (main.py)
        │
        ▼
Backend Modules
├── Patient Module
├── Doctor Module
├── Appointment Module
├── Calendar View
└── Report Module
        │
        ▼
SQLite Database
```

---

# 🧰 Technologies Used

| Technology | Purpose |
|-------------|---------|
| Python | Core programming language |
| Kivy | GUI framework for the desktop interface |
| SQLite | Lightweight database for storing patient and appointment data |
| ReportLab | PDF report generation |
| Pandas / OpenPyXL | Data handling and export |
| Matplotlib | Optional visualization tools |

---

# ⚙️ Installation

## 1️⃣ Clone the Repository

```bash
git clone https://github.com/yourusername/hospital-management-system.git
cd hospital-management-system
```

---

## 2️⃣ Install Required Dependencies

Run the following commands in your terminal or command prompt:

```bash
pip install kivy
pip install reportlab
pip install openpyxl
pip install pandas
pip install matplotlib
pip install pillow
pip install tkcalendar
pip install pysqlite3
```

---

## 3️⃣ Run the Application

```bash
python main.py
```

This will launch the **Kivy-based graphical interface**, allowing access to all system modules.

---

# 🗃 Database

The application uses **SQLite**, which automatically creates the database file:

```
hospital.db
```

### Tables Created
- `patients`
- `doctors`
- `appointments`

### Relationships

```
patients.id → appointments.patient_id
doctors.id → appointments.doctor_id
```

---

# 📊 Example Workflow

1. Register a doctor  
2. Register a patient  
3. Book an appointment using their IDs  
4. View the calendar with highlighted appointment days  
5. Generate appointment reports  

---

# 🖥 User Interface

The **Kivy GUI** provides buttons to access each module:

- Manage Patients
- Manage Doctors
- Book Appointments
- View Calendar
- Generate Reports
- Exit Application

Each button triggers the corresponding backend module.

---

# 📌 Key Highlights

✔ Modular Python architecture  
✔ Simple and intuitive GUI  
✔ Automatic appointment scheduling  
✔ Calendar-based appointment visualization  
✔ Report generation support  
✔ Lightweight SQLite database  

---

# 🔮 Future Improvements

Possible future enhancements include:

- Patient login portal
- Doctor dashboard
- Email/SMS appointment reminders
- Mobile version of the application
- Web-based deployment
- AI-assisted appointment scheduling

---

# 👨‍💻 Author

Developed as part of a **software engineering / application development project** focused on building a modular healthcare management system using Python.

---

# 📜 License

This project is intended for **educational and demonstration purposes**.

You are free to modify and extend it for learning or development.
