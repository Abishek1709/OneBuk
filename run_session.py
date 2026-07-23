"""
IAECLS — Unified Student Session Runner  (Phase A)
────────────────────────────────────────────────────
Wires ALL engines into a single end-to-end learning loop:

  Session Planner → Concept Explanation → Adaptive Question
  → Misconception Analysis → Mastery Update → Progress View → Loop

Run with:   python run_session.py
"""

import sys
import os
import time
import json
import sqlite3
from datetime import datetime

from rich.console import Console
from rich.panel   import Panel
from rich.table   import Table
from rich.text    import Text
from rich.prompt  import Prompt, IntPrompt
from rich.rule    import Rule
from rich.columns import Columns
from rich         import box
from rich.align   import Align
from rich.progress import Progress, BarColumn, TextColumn

# ─────────────────────────────────────────
# ENGINE IMPORTS
# ─────────────────────────────────────────
from engine.db                  import get_connection
from engine.student_initializer import create_student, initialize_student_nodes
from engine.global_memory_queue import get_next_learning_node
from engine.session_planner     import plan_learning_session
from engine.adaptive_selector   import select_next_question
from engine.update_mastery      import update_student_mastery
from engine.unlock_logic        import check_and_unlock_dependencies
from engine.btse                import run_onboarding_assessment, select_best_path
from engine.acse                import run_acse
from engine.decay_engine        import apply_session_decay

from MLKgraph.graph_engine.graph_engine import MultiLayerGraph
from MLKgraph.misconceptions.misconception_engine import MisconceptionEngine
from MLKgraph.teaching.teaching_engine import TeachingEngine

console = Console()

# ─────────────────────────────────────────
# GRAPH — loaded once globally
# ─────────────────────────────────────────

graph = MultiLayerGraph()

def load_graph_safe():
    try:
        graph.load_all()
        return True
    except Exception as e:
        console.print(f"[yellow]⚠  Graph load warning: {e}[/yellow]")
        # Load just the main concepts file — enough to run sessions
        try:
            graph.concepts = json.load(open("DATA/electric_circuits_graph.json"))
            return True
        except Exception as e2:
            console.print(f"[red]✗ Cannot load concept graph: {e2}[/red]")
            return False


# ─────────────────────────────────────────
# HELPERS — styled UI
# ─────────────────────────────────────────

def clear():
    os.system("cls" if os.name == "nt" else "clear")


def header(student_name=""):
    grid = Table.grid(expand=True)
    grid.add_column(ratio=1)
    grid.add_column(justify="right")
    grid.add_row(
        Text("⚡ IAECLS — Intelligent Circuits Tutor", style="bold white"),
        Text(f"👤 {student_name}  |  {time.strftime('%H:%M')}", style="cyan")
    )
    console.print(Panel(grid, style="bold blue", padding=(0, 1)))


def mastery_bar(score: float, width: int = 20) -> str:
    """Returns a coloured progress bar string for Rich."""
    filled = int((score / 100) * width)
    bar    = "█" * filled + "░" * (width - filled)
    if score >= 85:   colour = "green"
    elif score >= 55: colour = "yellow"
    else:             colour = "red"
    return f"[{colour}]{bar}[/{colour}] [white]{score:.0f}%[/white]"


def get_concept_from_graph(node_id: str) -> dict:
    """Returns the concept dict from electric_circuits_graph.json by node id."""
    for subject in graph.concepts:
        for chapter in graph.concepts[subject]:
            for node in graph.concepts[subject][chapter]:
                if node["id"] == node_id:
                    return node
    return {}


def get_node_name(node_id: str) -> str:
    c = get_concept_from_graph(node_id)
    return c.get("name", node_id)


# ─────────────────────────────────────────
# STUDENT MANAGEMENT
# ─────────────────────────────────────────

def list_students() -> list:
    conn = get_connection()
    rows = conn.execute("SELECT student_id, name, created_at FROM students ORDER BY student_id").fetchall()
    conn.close()
    return rows


def select_or_create_student() -> tuple:
    """Returns (student_id, student_name)."""
    clear()
    console.print(Panel(
        Align.center(
            "[bold cyan]⚡ Welcome to IAECLS[/bold cyan]\n"
            "[white]Intelligent Adaptive Electric Circuits Learning System[/white]"
        ),
        style="blue", padding=(1, 4)
    ))
    console.print()

    students = list_students()

    if students:
        table = Table(title="Existing Students", box=box.ROUNDED, title_style="bold cyan")
        table.add_column("ID",   style="cyan",  justify="right")
        table.add_column("Name", style="white")
        table.add_column("Joined", style="dim")
        for s in students:
            table.add_row(str(s["student_id"]), s["name"], s["created_at"][:10])
        console.print(table)
        console.print()

    console.print("[1] Continue as existing student")
    console.print("[2] Create new student profile")
    console.print("[0] Exit\n")
    choice = Prompt.ask("Select", choices=["1", "2", "0"], default="1")

    if choice == "0":
        console.print("[bold yellow]Goodbye![/bold yellow]")
        sys.exit(0)

    if choice == "2" or not students:
        name = Prompt.ask("Enter your name")
        age  = IntPrompt.ask("Enter your age", default=14)
        
        # BTSE-Lite Onboarding Assessment
        profile = run_onboarding_assessment(console)
        path_name, contract_text = select_best_path(profile)
        console.print(contract_text)
        Prompt.ask("[dim]Press Enter to accept this personalized learning contract and start[/dim]", default="")
        
        sid  = create_student(name, age)
        initialize_student_nodes(sid)
        check_and_unlock_dependencies(sid)
        console.print(f"\n[green]✓ Profile created! Student ID: {sid}[/green]")
        time.sleep(1)
        return sid, name
    else:
        if len(students) == 1:
            sid  = students[0]["student_id"]
            name = students[0]["name"]
        else:
            sid = IntPrompt.ask("Enter student ID")
            conn = get_connection()
            row  = conn.execute("SELECT name FROM students WHERE student_id = ?", (sid,)).fetchone()
            conn.close()
            name = row["name"] if row else f"Student {sid}"
        return sid, name


# ─────────────────────────────────────────
# PROGRESS VIEW
# ─────────────────────────────────────────

def show_progress(student_id: int, student_name: str):
    clear()
    header(student_name)

    conn = get_connection()
    rows = conn.execute("""
        SELECT sns.node_id, n.name, sns.mastery_score, sns.status,
               sns.attempts, sns.confidence, sns.p_learned, sns.memory_stability
        FROM student_node_state sns
        JOIN nodes n ON sns.node_id = n.node_id
        WHERE sns.student_id = ?
        ORDER BY sns.node_id
    """, (student_id,)).fetchall()
    conn.close()

    table = Table(title="📊 Your Concept Mastery Map", box=box.ROUNDED,
                  title_style="bold cyan", show_lines=True)
    table.add_column("Concept",    style="white",  min_width=28)
    table.add_column("Status",     justify="center")
    table.add_column("Mastery",    min_width=26)
    table.add_column("Attempts",   justify="center", style="dim")
    table.add_column("Confidence", justify="center")

    STATUS_COLOURS = {
        "MASTERED": "[bold green]✅ MASTERED[/bold green]",
        "ACTIVE":   "[bold yellow]🔓 ACTIVE[/bold yellow]",
        "UNLOCKED": "[bold cyan]🔑 UNLOCKED[/bold cyan]",
        "READY":    "[bold blue]🎯 READY[/bold blue]",
        "LOCKED":   "[dim]🔒 LOCKED[/dim]",
    }

    for r in rows:
        table.add_row(
            r["name"],
            STATUS_COLOURS.get(r["status"], r["status"]),
            mastery_bar(r["mastery_score"] or 0),
            str(r["attempts"] or 0),
            f"{(r['confidence'] or 0)*100:.0f}%",
        )

    console.print(table)
    console.print()
    Prompt.ask("[dim]Press Enter to return[/dim]", default="")


# ─────────────────────────────────────────
# DISPLAY CONCEPT EXPLANATION
# ─────────────────────────────────────────

def show_concept_explanation(node_id: str, node_name: str, task_type: str):
    concept = get_concept_from_graph(node_id)
    if not concept:
        console.print(f"[yellow]No explanation data found for {node_id}[/yellow]")
        return

    cp = concept.get("core_principle", {})
    formula = concept.get("formula", {})
    exp_link = concept.get("experimental_link", {})
    misconceptions = concept.get("misconceptions", [])

    # ── Header panel ──────────────────────────────────────────
    tag_colour = {"REVIEW": "dim", "PRACTICE": "yellow",
                  "NEW": "green", "REINFORCEMENT": "red"}.get(task_type, "white")
    tag = f"[{tag_colour}][{task_type}][/{tag_colour}]"

    console.print()
    console.print(Rule(f"[bold cyan]{node_name}[/bold cyan]   {tag}"))
    console.print()

    # ── Scientific definition ─────────────────────────────────
    if cp.get("scientific_definition"):
        console.print(Panel(
            f"[bold white]{cp['scientific_definition']}[/bold white]",
            title="📖 Definition", border_style="cyan", padding=(0, 2)
        ))

    # ── Conceptual explanation ───────────────────────────────
    if cp.get("conceptual_explanation"):
        console.print(Panel(
            f"[white]{cp['conceptual_explanation']}[/white]",
            title="💡 Concept", border_style="blue", padding=(0, 2)
        ))

    # ── Why it matters ───────────────────────────────────────
    if cp.get("why_it_matters"):
        console.print(f"  [bold yellow]★ Why it matters:[/bold yellow] {cp['why_it_matters']}")
        console.print()

    # ── Formula ─────────────────────────────────────────────
    if formula.get("primary"):
        forms = "     ".join(formula.get("derived_forms", []))
        console.print(Panel(
            f"[bold green]Primary : {formula['primary']}[/bold green]\n"
            f"[dim]Derived : {forms}[/dim]",
            title="📐 Formula", border_style="green", padding=(0, 2)
        ))

    # ── Laws ────────────────────────────────────────────────
    if cp.get("laws_involved"):
        laws = "  •  ".join(cp["laws_involved"])
        console.print(f"  [dim]Laws: {laws}[/dim]")
        console.print()

    # ── Experiment hint ─────────────────────────────────────
    if exp_link.get("experiment_name"):
        console.print(Panel(
            f"[bold]Experiment:[/bold] {exp_link['experiment_name']}\n"
            f"[dim]Observe:[/dim] {exp_link.get('what_student_observes', '')}\n"
            f"[dim]Validates:[/dim] {exp_link.get('concept_validated', '')}",
            title="🔬 Lab Connection", border_style="magenta", padding=(0, 2)
        ))

    # ── Common misconception warning ────────────────────────
    if misconceptions:
        m = misconceptions[0]
        console.print(Panel(
            f"[yellow]⚠  Students often think:[/yellow] {m.get('belief', '')}\n"
            f"[white]Correction:[/white] {m.get('correction_logic', '')}",
            title="🚨 Watch Out", border_style="yellow", padding=(0, 2)
        ))

    console.print()
    Prompt.ask("[dim]Press Enter when ready for your question[/dim]", default="")


# ─────────────────────────────────────────
# ANSWER EVALUATION
# ─────────────────────────────────────────

def evaluate_answer(student_answer: str, correct_answer: str) -> bool:
    """
    Simple keyword-overlap evaluation offline.
    Splits both answers into word sets and checks intersection ratio.
    """
    s_words = set(student_answer.lower().split())
    c_words = set(correct_answer.lower().split())

    # Remove very common stopwords
    stopwords = {"a","an","the","is","are","was","of","in","to","and","or","it",
                 "that","this","be","as","with","for","on","by","at","from"}
    s_words -= stopwords
    c_words -= stopwords

    if not c_words:
        return True  # edge case

    overlap = len(s_words & c_words)
    score   = overlap / len(c_words)
    return score >= 0.30   # 30% keyword match → correct


# ─────────────────────────────────────────
# QUESTION ROUND
# ─────────────────────────────────────────

def run_question_round(student_id: int, node_id: str, node_name: str,
                       misconception_engine: MisconceptionEngine,
                       teaching_engine: TeachingEngine) -> bool:
    """
    Presents a question, captures answer, analyses, updates mastery.
    Returns True if correct, False otherwise.
    """
    question = select_next_question(student_id, node_id)

    if not question:
        console.print("[yellow]⚠  No questions available for this node yet. Run ai_learning_engine/main.py first.[/yellow]")
        time.sleep(2)
        return True  # move on

    console.print()
    console.print(Rule("[bold yellow]Question[/bold yellow]"))
    console.print()
    console.print(Panel(
        f"[bold white]{question['question_text']}[/bold white]",
        border_style="yellow",
        padding=(0, 2)
    ))
    console.print(f"  [dim]Difficulty: {question.get('difficulty','—')}   Type: {question.get('type','—')}[/dim]")
    console.print()

    start = time.time()
    student_answer = Prompt.ask("[bold cyan]Your answer[/bold cyan]")
    response_time  = round(time.time() - start, 1)

    correct = evaluate_answer(student_answer, str(question.get("answer", "")))

    # ── Misconception Analysis ───────────────────────────────
    analysis = misconception_engine.analyze(
        student_id=str(student_id),
        concept=node_name,
        student_answer=student_answer,
        is_correct=correct
    )

    # ── Teaching Engine Response ─────────────────────────────
    analysis["response_time"] = response_time
    response_data = teaching_engine.generate_response(analysis, str(student_id))

    # ── Show Feedback ────────────────────────────────────────
    console.print()
    if correct:
        console.print(Panel(
            "[bold green]✅ Correct![/bold green]\n\n"
            f"[white]{response_data.get('text', '')}[/white]",
            border_style="green", padding=(0, 2)
        ))
    else:
        recommended_action = analysis.get("recommended_action", "GIVE_HINT")
        console.print(Panel(
            f"[bold red]✗ Incorrect[/bold red]  [dim](Action: {recommended_action})[/dim]\n\n"
            f"[bold white]Correct Answer:[/bold white]\n"
            f"[green]{question['answer']}[/green]\n\n"
            f"[yellow]{response_data.get('text', '')}[/yellow]",
            border_style="red", padding=(0, 2)
        ))

    # ── Update Mastery ───────────────────────────────────────
    difficulty_map = {"EASY": 1, "MEDIUM": 2, "HARD": 3, "REVIEW": 2}
    difficulty_val = difficulty_map.get(str(question.get("difficulty", "MEDIUM")), 2)

    error_type = None
    if not correct:
        from engine.mistake_engine import classify_error
        error_type = classify_error(question, student_answer, node_id, student_id)

    update_student_mastery(
        student_id    = student_id,
        node_id       = node_id,
        correct       = correct,
        response_time = response_time,
        difficulty    = difficulty_val,
        confidence    = 0.6,
        error_type    = error_type
    )

    console.print(f"\n  [dim]Response time: {response_time}s[/dim]")
    console.print()
    Prompt.ask("[dim]Press Enter to continue[/dim]", default="")
    return correct


# ─────────────────────────────────────────
# SESSION LOOP
# ─────────────────────────────────────────

def run_session(student_id: int, student_name: str):
    misconception_engine = MisconceptionEngine(graph)
    teaching_engine      = TeachingEngine()

    console.print()
    console.print(Panel(
        f"[bold cyan]Starting Session for {student_name}[/bold cyan]\n"
        "[white]The system will select the best concepts for you.[/white]",
        border_style="blue"
    ))
    
    # ── Apply Session Boundary Decay ─────────────────────────
    conn = get_connection()
    row = conn.execute("""
        SELECT MAX(last_practiced) FROM student_node_state WHERE student_id = ?
    """, (student_id,)).fetchone()
    conn.close()
    
    last_practiced = row[0] if row and row[0] else None
    if last_practiced:
        apply_session_decay(student_id, last_practiced)
        
    time.sleep(1)

    # ── Build session plan ───────────────────────────────────
    # Suppress engine debug prints during session planning
    session_plan = plan_learning_session(student_id, session_size=4)

    if not session_plan:
        console.print("[yellow]⚠  No nodes available. Try setup_db.py first.[/yellow]")
        return

    console.print(f"\n[bold]Session Plan:[/bold]  {len(session_plan)} concepts selected\n")
    for i, step in enumerate(session_plan, 1):
        name = get_node_name(step["node"])
        tag  = f"[cyan]{step['type']}[/cyan]"
        console.print(f"  {i}. {name}  →  {tag}")

    console.print()
    Prompt.ask("[dim]Press Enter to begin[/dim]", default="")

    correct_total = 0
    total_rounds  = 0

    for step in session_plan:
        node_id   = step["node"]
        node_name = get_node_name(node_id)
        task_type = step["type"]

        clear()
        header(student_name)

        # Show explanation for NEW and REINFORCEMENT tasks
        if task_type in ("NEW", "REINFORCEMENT", "RETEACH"):
            show_concept_explanation(node_id, node_name, task_type)
        else:
            console.print()
            console.print(Rule(f"[bold cyan]{node_name}[/bold cyan]   [yellow][{task_type}][/yellow]"))
            console.print()

        # Question round
        was_correct = run_question_round(
            student_id, node_id, node_name,
            misconception_engine, teaching_engine
        )

        if was_correct:
            correct_total += 1
        total_rounds += 1

        # Unlock check after each node
        check_and_unlock_dependencies(student_id)

    # ── Session Summary ──────────────────────────────────────
    clear()
    header(student_name)
    accuracy = (correct_total / total_rounds * 100) if total_rounds > 0 else 0

    console.print()
    console.print(Panel(
        Align.center(
            f"[bold white]Session Complete![/bold white]\n\n"
            f"[cyan]Questions Correct:[/cyan]  {correct_total} / {total_rounds}\n"
            f"[cyan]Accuracy         :[/cyan]  {accuracy:.0f}%\n"
            f"[dim]Great work, {student_name}. Keep building your knowledge![/dim]"
        ),
        title="🏁 Session Summary",
        border_style="green",
        padding=(1, 4)
    ))
    console.print()
    time.sleep(2)


# ─────────────────────────────────────────
# MAIN MENU
# ─────────────────────────────────────────

def main_menu(student_id: int, student_name: str):
    while True:
        clear()
        header(student_name)
        console.print()

        # Quick mastery snapshot
        conn = get_connection()
        rows = conn.execute("""
            SELECT n.name, sns.mastery_score, sns.status
            FROM student_node_state sns
            JOIN nodes n ON sns.node_id = n.node_id
            WHERE sns.student_id = ?
            ORDER BY sns.node_id
        """, (student_id,)).fetchall()
        conn.close()

        snap = Table(box=box.SIMPLE, show_header=False, padding=(0, 1))
        snap.add_column(min_width=26, style="white")
        snap.add_column(min_width=24)
        snap.add_column(style="dim")
        for r in rows:
            status_icons = {"MASTERED":"✅","ACTIVE":"🔓","UNLOCKED":"🔑",
                            "READY":"🎯","LOCKED":"🔒"}
            icon = status_icons.get(r["status"], "")
            snap.add_row(r["name"], mastery_bar(r["mastery_score"] or 0),
                         f"{icon} {r['status']}")
        console.print(Panel(snap, title="Your Progress", border_style="dim blue"))

        # Display ACSE Alerts (Propagation Risk)
        alerts = run_acse(student_id)
        if alerts:
            alert_table = Table(box=box.MINIMAL, show_header=True, title_style="bold red")
            alert_table.add_column("Concept At Risk", style="bold red")
            alert_table.add_column("Risk Score", justify="center", style="yellow")
            alert_table.add_column("Recommended Action", style="white")
            for alert in alerts[:3]: # Show top 3 alerts
                alert_table.add_row(alert.concept, f"{alert.risk_score*100:.1f}%", alert.recommended_action)
            console.print(Panel(alert_table, title="⚠️ ACSE Downstream Risk Map", border_style="yellow"))

        console.print("\n[bold white]MENU[/bold white]")
        console.print("  [bold green][1][/bold green]  Start Learning Session")
        console.print("  [bold cyan][2][/bold cyan]  View Full Progress Map")
        console.print("  [bold red][0][/bold red]  Exit\n")

        choice = Prompt.ask("Select", choices=["1", "2", "0"], default="1")

        if choice == "1":
            run_session(student_id, student_name)
        elif choice == "2":
            show_progress(student_id, student_name)
        elif choice == "0":
            console.print(f"\n[bold yellow]👋 Goodbye, {student_name}! Keep learning.[/bold yellow]\n")
            break


# ─────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────

def main():
    # 1. Load graph
    if not load_graph_safe():
        sys.exit(1)

    # 2. Verify DB exists
    if not os.path.exists("DATABASE/learning.db"):
        console.print("[bold red]✗ Database not found. Run: python setup_db.py[/bold red]")
        sys.exit(1)

    # 3. Student selection
    student_id, student_name = select_or_create_student()

    # 4. Main menu
    try:
        main_menu(student_id, student_name)
    except KeyboardInterrupt:
        console.print("\n[bold yellow]Session interrupted. Goodbye![/bold yellow]\n")


if __name__ == "__main__":
    main()
