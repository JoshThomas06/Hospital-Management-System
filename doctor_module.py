# doctor_module.py
import sqlite3
from rich.console import Console
from rich.table import Table

console = Console()
DB_FILE = "hospital.db"


def get_connection():
    return sqlite3.connect(DB_FILE)


def register_doctor():
    console.print("\n[bold cyan]➕ Register New Doctor[/bold cyan]")
    name = console.input("[bold yellow]Enter doctor name: [/bold yellow]").strip()
    specialty = console.input("[bold yellow]Enter specialty: [/bold yellow]").strip()
    contact = console.input("[bold yellow]Enter contact number: [/bold yellow]").strip()
    available_days = console.input("[bold yellow]Enter available days (e.g., Monday,Wednesday,Friday): [/bold yellow]").strip()
    available_time = console.input("[bold yellow]Enter available time (e.g., 10:00-14:00): [/bold yellow]").strip()

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO doctors (name, speciality, contact, available_days, available_time)
        VALUES (?, ?, ?, ?, ?)
    """, (name, specialty, contact, available_days, available_time))
    conn.commit()
    conn.close()

    console.print(f"[green]✅ Doctor '{name}' registered successfully![/green]")


def list_doctors():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM doctors")
    doctors = cursor.fetchall()
    conn.close()

    if not doctors:
        console.print("[red]⚠️ No doctors found in the system.[/red]")
        return

    table = Table(title="🩺 Registered Doctors", show_lines=True)
    table.add_column("ID", style="cyan", justify="center")
    table.add_column("Name", style="green")
    table.add_column("Specialty", style="magenta")
    table.add_column("Contact", style="yellow")
    table.add_column("Available Days", style="blue")
    table.add_column("Available Time", style="bright_cyan")

    for doc in doctors:
        table.add_row(
            str(doc[0]), doc[1], doc[2], doc[3],
            doc[4] if doc[4] else "-", doc[5] if doc[5] else "-"
        )

    console.print(table)


def update_doctor():
    list_doctors()
    doc_id = console.input("[bold cyan]Enter the Doctor ID to update: [/bold cyan]").strip()

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM doctors WHERE id = ?", (doc_id,))
    doctor = cursor.fetchone()

    if not doctor:
        console.print("[red]❌ Doctor not found.[/red]")
        conn.close()
        return

    console.print("[bold yellow]Leave blank if you don't want to update a field.[/bold yellow]")
    name = console.input(f"New name ({doctor[1]}): ").strip()
    specialty = console.input(f"New specialty ({doctor[2]}): ").strip()
    contact = console.input(f"New contact ({doctor[3]}): ").strip()
    days = console.input(f"New available days ({doctor[4]}): ").strip()
    time = console.input(f"New available time ({doctor[5]}): ").strip()

    updated_name = name if name else doctor[1]
    updated_specialty = specialty if specialty else doctor[2]
    updated_contact = contact if contact else doctor[3]
    updated_days = days if days else doctor[4]
    updated_time = time if time else doctor[5]

    cursor.execute("""
        UPDATE doctors 
        SET name = ?, specialty = ?, contact = ?, available_days = ?, available_time = ?
        WHERE id = ?
    """, (updated_name, updated_specialty, updated_contact, updated_days, updated_time, doc_id))
    conn.commit()
    conn.close()

    console.print(f"[green]✅ Doctor ID {doc_id} updated successfully![/green]")


def delete_doctor():
    list_doctors()
    doc_id = console.input("[bold cyan]Enter the Doctor ID to delete: [/bold cyan]").strip()
    confirm = console.input("[red]⚠️ Type 'YES' to confirm deletion: [/red]").strip().upper()
    if confirm != "YES":
        console.print("[yellow]❌ Deletion cancelled.[/yellow]")
        return

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM doctors WHERE id = ?", (doc_id,))
    conn.commit()
    conn.close()

    console.print(f"[green]✅ Doctor ID {doc_id} deleted successfully.[/green]")


def doctor_menu():
    while True:
        console.clear()
        console.print("[bold cyan]🩺 Doctor Management Menu[/bold cyan]")
        console.print("""
        [bold yellow]1.[/bold yellow] ➕ Register Doctor
        [bold yellow]2.[/bold yellow] 📋 List All Doctors
        [bold yellow]3.[/bold yellow] ✏️ Update Doctor
        [bold yellow]4.[/bold yellow] 🗑️ Delete Doctor
        [bold yellow]5.[/bold yellow] ⬅️ Back to Main Menu
        """)
        choice = console.input("[bold cyan]Enter your choice: [/bold cyan]").strip()

        if choice == "1":
            register_doctor()
        elif choice == "2":
            list_doctors()
        elif choice == "3":
            update_doctor()
        elif choice == "4":
            delete_doctor()
        elif choice == "5":
            break
        else:
            console.print("[red]❌ Invalid choice. Try again.[/red]")

        console.input("\n[grey]Press Enter to continue...[/grey]")
