# styles.py
from rich.console import Console

console = Console()

def header(text: str):
    console.print(f"[bold black on cyan]{text}[/bold black on cyan]")

def menu_option(number: int, text: str):
    console.print(f"[bold yellow]{number}.[/bold yellow] {text}")

def success(text: str):
    console.print(f"[bold white on green]{text}[/bold white on green]")

def error(text: str):
    console.print(f"[bold red]{text}[/bold red]")

def info(text: str):
    console.print(f"[bold yellow]{text}[/bold yellow]")

def highlight_day(text: str):
    console.print(f"[bold white on blue]{text}[/bold white on blue]", end=" ")

def normal_day(text: str):
    console.print(f"{text}", end=" ")
