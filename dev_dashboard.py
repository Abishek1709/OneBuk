import os
import sys
import time
import json
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.live import Live
from rich.layout import Layout
from rich.text import Text
from rich.prompt import Prompt, IntPrompt
from rich import box

# Import our test functions
try:
    from test_teaching_engine import run_teaching_tests
    from test_misconceptions import run_misconception_tests
except ImportError:
    print("Error: Could not import test functions. Please ensure you are in the project root.")
    sys.exit(1)

console = Console()

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def make_header():
    grid = Table.grid(expand=True)
    grid.add_column(justify="center", ratio=1)
    grid.add_column(justify="right")
    grid.add_row(
        Text("🚀 AI TUTOR DEVELOPMENT DASHBOARD", style="bold magenta"),
        Text(time.strftime("%X"), style="cyan"),
    )
    return Panel(grid, style="white on blue")

def show_system_status():
    status_table = Table(title="System Components", box=box.ROUNDED)
    status_table.add_column("Component", style="cyan")
    status_table.add_column("Status", style="bold")

    db_exists = os.path.exists("DATABASE/learning.db")
    data_exists = os.path.exists("DATA/electric_circuits.json")
    
    status_table.add_row("Database (learning.db)", "[green]CONNECTED[/green]" if db_exists else "[red]NOT FOUND[/red]")
    status_table.add_row("Content Data (JSON)", "[green]LOADED[/green]" if data_exists else "[red]MISSING[/red]")
    status_table.add_row("Teaching Engine", "[green]READY[/green]")
    status_table.add_row("Misconception Engine", "[green]READY[/green]")
    
    console.print(status_table)

def show_teaching_results():
    console.print("\n[bold yellow]Running Teaching Engine Scenarios...[/bold yellow]")
    with console.status("[bold green]Simulating cognitive scenarios...") as status:
        results = run_teaching_tests()
    
    for case, res in results:
        meta = res.get("meta", {})
        layers = res.get("layers", {})
        
        # Create a combined panel for each case
        layer_text = ""
        for layer, text in layers.items():
            layer_text += f"\n[bold cyan][{layer.upper()}][/bold cyan] {text}\n"

        panel_content = Text.from_markup(
            f"[bold green]Action:[/bold green] {meta.get('action')}\n"
            f"[bold blue]Focus:[/bold blue] {meta.get('concept_focus')}\n"
            f"{layer_text}"
        )
        
        console.print(Panel(panel_content, title=f"[bold white]{case}[/bold white]", border_style="bright_blue", expand=False))
    
    input("\nPress Enter to return to menu...")

def show_misconception_results():
    console.print("\n[bold yellow]Analyzing Student Misconceptions...[/bold yellow]")
    with console.status("[bold green]Analyzing answers...") as status:
        results = run_misconception_tests()
    
    table = Table(title="Misconception Detection Report", box=box.HEAVY_EDGE, show_lines=True)
    table.add_column("Case", style="cyan")
    table.add_column("Student Input", style="white")
    table.add_column("Correct?", justify="center")
    table.add_column("Diagnosis", style="bold magenta")
    table.add_column("Action", style="green")

    for r in results:
        output = r['output']
        status = "[green]YES[/green]" if r['is_correct'] else "[red]NO[/red]"
        
        diagnosis = "None"
        action = "PROCEED"
        
        if output.get("misconceptions"):
            diagnosis = ", ".join([m['type'] for m in output['misconceptions']])
        elif output.get("confusion"):
            diagnosis = f"Confusion: {output['confusion'].get('confused_with')}"
            
        action = output.get("recommended_action", "PROCEED")
        
        table.add_row(
            r['name'],
            r['answer'],
            status,
            diagnosis,
            action
        )
    
    console.print(table)
    input("\nPress Enter to return to menu...")

def main_menu():
    while True:
        clear_screen()
        console.print(make_header())
        show_system_status()
        
        console.print("\n[bold white]MAIN MENU[/bold white]")
        console.print("1. [bold cyan]Test Teaching Engine[/bold cyan] (Scenarios & Layers)")
        console.print("2. [bold magenta]Test Misconception Engine[/bold magenta] (Pattern Detection)")
        console.print("3. [bold green]Run All Tests[/bold green]")
        console.print("0. [bold red]Exit[/bold red]")
        
        choice = Prompt.ask("\nSelect an option", choices=["1", "2", "3", "0"], default="0")
        
        if choice == "1":
            show_teaching_results()
        elif choice == "2":
            show_misconception_results()
        elif choice == "3":
            show_teaching_results()
            show_misconception_results()
        elif choice == "0":
            console.print("[bold yellow]Exiting Dashboard. Happy Coding![/bold yellow]")
            break

if __name__ == "__main__":
    try:
        main_menu()
    except KeyboardInterrupt:
        console.print("\n[bold red]Interrupted by user. Exiting...[/bold red]")
