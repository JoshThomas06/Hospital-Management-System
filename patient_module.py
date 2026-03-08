# patient_module.py
import sqlite3
from rich.console import Console
from rich.table import Table

console = Console()
DB_FILE = "hospital.db"


def get_connection():
    return sqlite3.connect(DB_FILE)


def register_patient():
    console.print("\n[bold cyan]🧍 Register New Patient[/bold cyan]")
    name = console.input("[bold yellow]Enter patient name: [/bold yellow]").strip()
    age = console.input("[bold yellow]Enter age: [/bold yellow]").strip()
    contact = console.input("[bold yellow]Enter contact number: [/bold yellow]").strip()
    problem = console.input("[bold yellow]Enter ortho problem (e.g., Knee Pain): [/bold yellow]").strip()
    num_days = console.input("[bold yellow]Number of days required for appointment: [/bold yellow]").strip()

    conn = get_connection()
    cursor = conn.cursor()
   # inside register_patient(...) in patient_module.py
# replace existing INSERT ... VALUES (...) with the following:

    # inside list_patients() or wherever you select patient rows:
    cursor.execute("""
        SELECT id, name, age, gender, contact, problem, 
               COALESCE(no_of_days, num_days, 1) AS no_of_days, preferred_date
        FROM patients
        ORDER BY id
    """)
    rows = cursor.fetchall()

    conn.commit()
    conn.close()

    console.print(f"[green]✅ Patient '{name}' registered successfully![/green]")


def list_patients():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM patients")
    patients = cursor.fetchall()
    conn.close()

    if not patients:
        console.print("[red]⚠️ No patients found in the system.[/red]")
        return

    table = Table(title="🧍 Registered Patients", show_lines=True)
    table.add_column("Patient ID", style="cyan", justify="center")
    table.add_column("Name", style="green")
    table.add_column("Age", style="yellow")
    table.add_column("Contact", style="magenta")
    table.add_column("Problem", style="blue")
    table.add_column("Days Needed", style="bright_cyan")

    for p in patients:
        table.add_row(str(p[0]), p[1], str(p[2]), p[3], p[4], str(p[5]))

    console.print(table)


def update_patient():
    list_patients()
    pat_id = console.input("[bold cyan]Enter the Patient ID to update: [/bold cyan]").strip()

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM patients WHERE id = ?", (pat_id,))
    patient = cursor.fetchone()

    if not patient:
        console.print("[red]❌ Patient not found.[/red]")
        conn.close()
        return

    console.print("[bold yellow]Leave blank to keep existing value.[/bold yellow]")
    name = console.input(f"New name ({patient[1]}): ").strip()
    age = console.input(f"New age ({patient[2]}): ").strip()
    contact = console.input(f"New contact ({patient[3]}): ").strip()
    problem = console.input(f"New problem ({patient[4]}): ").strip()
    num_days = console.input(f"New days needed ({patient[5]}): ").strip()

    updated_name = name if name else patient[1]
    updated_age = age if age else patient[2]
    updated_contact = contact if contact else patient[3]
    updated_problem = problem if problem else patient[4]
    updated_num_days = num_days if num_days else patient[5]

    cursor.execute("""
        UPDATE patients
        SET name = ?, age = ?, contact = ?, problem = ?, num_days = ?
        WHERE id = ?
    """, (updated_name, updated_age, updated_contact, updated_problem, updated_num_days, pat_id))
    conn.commit()
    conn.close()

    console.print(f"[green]✅ Patient ID {pat_id} updated successfully![/green]")


def delete_patient():
    list_patients()
    pat_id = console.input("[bold cyan]Enter the Patient ID to delete: [/bold cyan]").strip()
    confirm = console.input("[red]⚠️ Type 'YES' to confirm deletion: [/red]").strip().upper()
    if confirm != "YES":
        console.print("[yellow]❌ Deletion cancelled.[/yellow]")
        return

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM patients WHERE id = ?", (pat_id,))
    conn.commit()
    conn.close()

    console.print(f"[green]✅ Patient ID {pat_id} deleted successfully.[/green]")


def patient_menu():
    while True:
        console.clear()
        console.print("[bold cyan]🧍 Patient Management Menu[/bold cyan]")
        console.print("""
        [bold yellow]1.[/bold yellow] ➕ Register Patient
        [bold yellow]2.[/bold yellow] 📋 List All Patients
        [bold yellow]3.[/bold yellow] ✏️ Update Patient
        [bold yellow]4.[/bold yellow] 🗑️ Delete Patient
        [bold yellow]5.[/bold yellow] ⬅️ Back to Main Menu
        """)
        choice = console.input("[bold cyan]Enter your choice: [/bold cyan]").strip()

        if choice == "1":
            register_patient()
        elif choice == "2":
            list_patients()
        elif choice == "3":
            update_patient()
        elif choice == "4":
            delete_patient()
        elif choice == "5":
            break
        else:
            console.print("[red]❌ Invalid choice. Try again.[/red]")

        console.input("\n[grey]Press Enter to continue...[/grey]")


