# calendar_view.py
import calendar
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from database import connect_db

console = Console()
def display_calendar(year=None, month=None):
    console.clear()
    console.print(Panel.fit("[bold cyan]📅 Appointment Calendar[/bold cyan]", style="green"))

    today = datetime.today()
    if year is None:
        year = today.year
    if month is None:
        month = today.month

    # STEP 1: Get booked dates from DB
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT a.appointment_date, p.name, d.name, a.appointment_time
        FROM appointments a
        JOIN patients p ON a.patient_id = p.id
        JOIN doctors d ON a.doctor_id = d.id
    """)
    appointments = cursor.fetchall()
    conn.close()

    booked_days = set()  # ✅ define here
    for date, _, _, _ in appointments:
        d = datetime.strptime(date, "%Y-%m-%d")
        if d.year == year and d.month == month:
            booked_days.add(d.day)

    # STEP 2: Generate calendar
    cal = calendar.TextCalendar(calendar.MONDAY)
    month_str = cal.formatmonth(year, month)

    highlighted_calendar = ""
    for line in month_str.splitlines():
        new_line = []
        for part in line.split(" "):
            if part.isdigit():
                day = int(part)
                if day in booked_days:
                    new_line.append(f"[bold green]{day:2d}[/bold green]")  # booked date
                else:
                    new_line.append(f"[bold yellow]{day:2d}[/bold yellow]")
            else:
                new_line.append(part)
        highlighted_calendar += " ".join(new_line) + "\n"

    console.print(Panel.fit(highlighted_calendar))

    # STEP 3: Filter appointments for the month
    filtered = [
        (datetime.strptime(date, "%Y-%m-%d"), patient, doctor, time)
        for date, patient, doctor, time in appointments
        if datetime.strptime(date, "%Y-%m-%d").year == year and
           datetime.strptime(date, "%Y-%m-%d").month == month
    ]

    if not filtered:
        console.print("[red]❌ No appointments found in this month.[/red]")
    else:
        table = Table(title=f"🩺 Appointments for {calendar.month_name[month]} {year}", style="cyan")
        table.add_column("Date", style="bold yellow")
        table.add_column("Patient", style="green")
        table.add_column("Doctor", style="magenta")
        table.add_column("Time", style="blue")

        for date, patient, doctor, time in sorted(filtered, key=lambda x: x[0]):
            date_str = date.strftime("%Y-%m-%d (%A)")
            table.add_row(date_str, patient, doctor, time)

        console.print(table)

    # STEP 4: Navigation
    nav = console.input("\n[bold cyan]Press [green]N[/green] for next month, [yellow]P[/yellow] for previous month, or [red]Q[/red] to quit: ").strip().upper()
    if nav == "N":
        if month == 12:
            display_calendar(year + 1, 1)
        else:
            display_calendar(year, month + 1)
    elif nav == "P":
        if month == 1:
            display_calendar(year - 1, 12)
        else:
            display_calendar(year, month - 1)
    elif nav == "Q":
        return
    else:
        console.print("[red]Invalid input. Returning to menu...[/red]")
