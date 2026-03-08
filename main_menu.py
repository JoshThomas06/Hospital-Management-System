# main_menu.py
import styles
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt

console = Console()

def show_menu():
    console.clear()
    console.print(Panel.fit("[bold cyan]🏥 Ortho Appointment System[/bold cyan]",style="green"))

    table = Table(title="Main Menu", style="bold magenta")
    table.add_column("Option", style="bold yellow", justify="center")
    table.add_column("Action", style="bold cyan")

    table.add_row("1", "🧍Register Patient")
    table.add_row("2", "🩺Register Doctor & Availability")
    table.add_row("3", "📅Book Appointment")
    table.add_row("4", "📅View Calendar")
    table.add_row("5", "📝Generate Report")
    table.add_row("0", "👋Exit")

    console.print(table)

    choice = Prompt.ask("[bold yellow]Select an option[/bold yellow]", choices=["1", "2", "3", "4", "5", "0"])
    return choice

if __name__ == "__main__":
    while True:
        opt = main_menu()
        if opt == "0":
            console.print("[bold red]Goodbye mate! 👋[/bold red]")
            break
        else:
            console.print(f"You selected option [bold green]{opt}[/bold green].")
