import random

def run_onboarding_assessment(console_obj=None):
    """
    Runs onboarding questions (BTSE-Lite) to construct Cognitive Profile.
    If console_obj is provided, it runs interactively, otherwise simulates/generates defaults.
    """
    profile = {
        "prior_knowledge": 0.20,
        "cognitive_style": {
            "structure": "sequential",       # sequential vs exploratory
            "abstraction": "concrete",        # abstract vs concrete
            "social": "solo",                 # solo vs social
            "session": "fast-twitch"          # fast-twitch vs slow-burn
        },
        "learning_velocity": 1.0              # multiplier
    }
    
    if not console_obj:
        return profile

    from rich.prompt import Prompt, IntPrompt
    from rich.panel import Panel

    console_obj.print(Panel(
        "[bold cyan]📋 BTSE-Lite Onboarding Assessment[/bold cyan]\n"
        "[white]Let's configure your Brain Twin profile in under 2 minutes![/white]",
        border_style="cyan"
    ))

    # Assessment Questions
    console_obj.print("\n[bold]Question 1/4: How do you prefer to start learning a new physics topic?[/bold]")
    console_obj.print("  [A] Show me step-by-step instructions first")
    console_obj.print("  [B] Let me explore and figure things out on my own")
    pref1 = Prompt.ask("Choose", choices=["A", "B"], default="A")
    profile["cognitive_style"]["structure"] = "sequential" if pref1 == "A" else "exploratory"

    console_obj.print("\n[bold]Question 2/4: When learning Ohm's Law, what helps you most?[/bold]")
    console_obj.print("  [A] The mathematical formula (V = IR)")
    console_obj.print("  [B] A real-world analogy (water flowing through a pipe)")
    pref2 = Prompt.ask("Choose", choices=["A", "B"], default="B")
    profile["cognitive_style"]["abstraction"] = "abstract" if pref2 == "A" else "concrete"

    console_obj.print("\n[bold]Question 3/4: What is your typical learning environment?[/bold]")
    console_obj.print("  [A] Solo self-study in a quiet room")
    console_obj.print("  [B] Active discussion/study group with peers")
    pref3 = Prompt.ask("Choose", choices=["A", "B"], default="A")
    profile["cognitive_style"]["social"] = "solo" if pref3 == "A" else "social"

    console_obj.print("\n[bold]Question 4/4: What is your preferred study session length?[/bold]")
    console_obj.print("  [A] Short, intense blocks (15-20 minutes)")
    console_obj.print("  [B] Long, immersive study sessions (1 hour+)")
    pref4 = Prompt.ask("Choose", choices=["A", "B"], default="A")
    profile["cognitive_style"]["session"] = "fast-twitch" if pref4 == "A" else "slow-burn"

    # Velocity Mini-Test simulation
    console_obj.print("\n[bold]Mini-Test: Solving a quick circuit problem...[/bold]")
    console_obj.print("If Voltage is 10V and Resistance is 5 ohms, what is Current?")
    ans = IntPrompt.ask("Enter Current (Amperes)", default=2)
    if ans == 2:
        console_obj.print("[green]Correct! Learning velocity calibrated to high speed.[/green]\n")
        profile["learning_velocity"] = 1.2
    else:
        console_obj.print("[yellow]Incorrect, no worries. Calibrated to steady pacing.[/yellow]\n")
        profile["learning_velocity"] = 0.9

    return profile

def select_best_path(profile):
    """
    BTSE-Lite Path Selection Logic.
    Generates the personalized learning contract based on the onboarding profile.
    """
    style = profile["cognitive_style"]
    structure = style["structure"]
    abstraction = style["abstraction"]
    velocity = profile["learning_velocity"]

    paths = {
        "sequential_formal": "Strict linear curriculum focusing on mathematical formulas and derivations first.",
        "exploratory_visual": "Non-linear discovery path using visual schematics and interactive circuit simulators.",
        "problem_first": "Hands-on, challenge-driven approach showing concrete problems before building up rules."
    }

    # Scoring simple heuristics
    scores = {"sequential_formal": 0, "exploratory_visual": 0, "problem_first": 0}

    if structure == "sequential":
        scores["sequential_formal"] += 3
        scores["problem_first"] += 1
    else:
        scores["exploratory_visual"] += 3
        scores["problem_first"] += 2

    if abstraction == "abstract":
        scores["sequential_formal"] += 2
    else:
        scores["exploratory_visual"] += 2
        scores["problem_first"] += 2

    if velocity > 1.1:
        scores["problem_first"] += 2

    selected_name = max(scores, key=scores.get)
    path_desc = paths[selected_name]

    contract = f"""
===================================================
📜 PERSONALIZED LEARNING CONTRACT (BTSE-Lite v1.0)
===================================================
Based on your profile:
→ Path Selected: {selected_name.replace('_', ' ').upper()}
  ({path_desc})
→ Structure Preference: {structure.capitalize()}
→ Abstraction Style: {abstraction.capitalize()}
→ Learning Velocity: {velocity}x multiplier
→ Recommended starting concept: Electric Charge (EC_01)
→ Estimated sessions to core mastery: {int(18 / velocity)} sessions
===================================================
"""
    return selected_name, contract
