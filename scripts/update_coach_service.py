"""
Updates backend/core/coach_service.py for clean syllabus roadmaps and MATT_ analogies.
"""
from pathlib import Path

p = Path("backend/core/coach_service.py")
content = p.read_text(encoding="utf-8")

# 1. Add MATT_ analogies to DeterministicSocraticProvider
old_ana = '''        # History - French Revolution
        "FR_01": "Think of 18th-century French society like an unbalanced pyramid where the Third Estate bore the entire tax burden while the nobility and clergy enjoyed total privilege.",
        "FR_02": "Think of the storming of the Bastille as the spark that ignited the revolution: destroying the royal fortress symbolized the people overthrowing absolute monarchy.",'''

new_ana = '''        # Matter in Our Surroundings
        "MATT_01": "Think of matter like a beach made of millions of tiny grains of sand: from far away it appears smooth and continuous, but up close it is composed of countless individual particles with empty space between them.",
        "MATT_02": "Think of particles of matter like people in an active crowded room: they are constantly moving, possess kinetic energy that accelerates with heat, and attract one another.",
        "MATT_03": "Think of the three states of matter like students in school: in solids they are locked arm-in-arm in a rigid grid; in liquids they walk freely through hallways; in gases they sprint across an open athletic field in all directions.",
        "MATT_04": "Think of heating matter like giving runners energy boosters: thermal energy increases particle vibration until attractive forces are overcome, changing states from solid to liquid and liquid to gas.",
        "MATT_05": "Think of evaporation like energetic runners jumping over a hurdle: the highest-kinetic-energy particles escape from the liquid surface into the air, leaving cooler particles behind.",
        # History - French Revolution
        "FR_01": "Think of 18th-century French society like an unbalanced pyramid where the Third Estate bore the entire tax burden while the nobility and clergy enjoyed total privilege.",
        "FR_02": "Think of the storming of the Bastille as the spark that ignited the revolution: destroying the royal fortress symbolized the people overthrowing absolute monarchy.",'''

if old_ana in content:
    content = content.replace(old_ana, new_ana)
    print("1. Added MATT_ analogies to DeterministicSocraticProvider")
elif old_ana.replace("\n", "\r\n") in content:
    content = content.replace(old_ana.replace("\n", "\r\n"), new_ana.replace("\n", "\r\n"))
    print("1. Added MATT_ analogies (CRLF)")

# 2. Update CURRICULUM_OVERVIEW and add SYLLABUS_ALIGNMENT
old_overview = '''            # Curriculum Overview / Learning Roadmap Request
            if interp.goal == ConversationalGoal.CURRICULUM_OVERVIEW or interp.question_type in ["overview", "start_first"]:
                # Determine authoritative topic to build roadmap for
                topic_query = topic_label
                if not topic_query and conv_ctx and getattr(conv_ctx, "active_topic_id", None):
                    topic_query = conv_ctx.active_topic_id
                if not topic_query:
                    try:
                        from backend.core.active_context import active_context_store
                        actx = active_context_store.get_context(student_id=1)
                        topic_query = actx.topic_label or actx.topic_id
                        subject = subject or actx.subject
                    except Exception:
                        pass
                
                # Check keywords in student utterance
                if not topic_query or any(k in clean_ans for k in ["quadrilateral", "math", "french", "revolution", "history", "optics"]):
                    if any(k in clean_ans for k in ["quadrilateral", "geometry", "polygon"]):
                        topic_query = "quadrilateral"
                        subject = "Mathematics"
                    elif any(k in clean_ans for k in ["french", "revolution", "bastille", "history"]):
                        topic_query = "french revolution"
                        subject = "History"
                    elif any(k in clean_ans for k in ["optics", "light", "refract", "reflect"]):
                        topic_query = "optics"
                        subject = "Physics"
                    elif any(k in clean_ans for k in ["circuit", "electricity", "current", "voltage", "resistor"]):
                        topic_query = "electric circuits"
                        subject = "Physics"

                topic_query = topic_query or "curriculum"
                from backend.core.topic_world import TopicWorldManager
                world = None
                try:
                    world = TopicWorldManager.get_topic_world(topic_query)
                except Exception:
                    world = None

                topic_name = world.identity.name if world else (topic_label or topic_query.replace("_", " ").title())
                world_concepts = world.concepts if (world and world.concepts) else []

                # Handle "start_first" / which concept to begin with
                if interp.question_type == "start_first" or re.search(r"\\b(which|start|first|begin|guide me)\\b", clean_ans):
                    if world_concepts:
                        c1 = world_concepts[0]
                        return (
                            f"To begin mastering {topic_name} in {subject or (world.identity.subject if world else 'your curriculum')}, definitely start with **Concept 1: {c1.label} ({c1.concept_id})**!\\n\\n"
                            f"{c1.definition}\\n\\n"
                            f"Shall we explore {c1.label} together, or would you like to explore another concept?"
                        )
                    else:
                        return f"To begin mastering {topic_name}, start with the foundational definitions and core principles. Where would you like to start?"

                # Full learning roadmap
                if world_concepts:
                    lines = [f"Welcome to {topic_name}! Here is your complete learning roadmap for this chapter:\\n"]
                    for idx, c in enumerate(world_concepts[:8], 1):
                        lines.append(f"{idx}. 📌 **{c.label}** ({c.concept_id}): {c.definition}")
                    lines.append(f"\\nWhere would you like to start? You can ask 'What is {world_concepts[0].label}?', or choose any concept above!")
                    return "\\n".join(lines)
                else:
                    return f"Welcome to {topic_name}! What specific question or concept from this chapter would you like to explore?"'''

new_overview = '''            # Syllabus Alignment Intent ("This is in my school syllabus")
            if getattr(interp, "goal", None) == ConversationalGoal.SYLLABUS_ALIGNMENT or getattr(interp, "question_type", "") == "syllabus":
                t_name = topic_label or "your syllabus topic"
                dynamic_sections = []
                try:
                    import sqlite3
                    from backend.core.active_context import active_context_store
                    actx = active_context_store.get_context(student_id=1)
                    t_name = actx.topic_label or actx.topic_id or t_name
                    db_p = Path(__file__).resolve().parent.parent.parent / "DATABASE" / "onebuk.db"
                    with sqlite3.connect(str(db_p)) as conn:
                        cur = conn.cursor()
                        rows = cur.execute("""
                            SELECT label, definition FROM dynamic_nodes 
                            WHERE LOWER(topic) = ? OR LOWER(topic) LIKE ? OR book_id IN (
                                SELECT id FROM book_sources WHERE LOWER(title) LIKE ? OR LOWER(filename) LIKE ?
                            )
                            ORDER BY id ASC LIMIT 6
                        """, (t_name.lower(), f"%{t_name.lower()}%", f"%{t_name.lower()}%", f"%{t_name.lower()}%")).fetchall()
                        if not rows:
                            rows = cur.execute("SELECT label, definition FROM dynamic_nodes ORDER BY id DESC LIMIT 5").fetchall()
                            rows.reverse()
                        if rows:
                            dynamic_sections = rows
                except Exception:
                    pass

                if dynamic_sections:
                    lines = [
                        f"Understood! Since this is in your school syllabus, our focus is building thorough understanding, mastering textbook definitions, and preparing for school exam questions.",
                        f"\\nHere is your syllabus coverage plan for **{t_name}**:\\n"
                    ]
                    for idx, (lbl, d_def) in enumerate(dynamic_sections, 1):
                        lines.append(f"{idx}. 📌 **{lbl}**: {d_def}")
                    first_label = dynamic_sections[0][0]
                    lines.append(f"\\nWe can start right at the beginning with **{first_label}**, or jump straight to the topic your class is covering this week. Where would you like to start?")
                    return "\\n".join(lines)
                else:
                    return (
                        f"Understood! Since this is in your school syllabus, we will focus on full concept mastery and exam problem-solving for **{t_name}**. "
                        "Where would you like to begin in this chapter?"
                    )

            # Curriculum Overview / Learning Roadmap Request
            if interp.goal == ConversationalGoal.CURRICULUM_OVERVIEW or interp.question_type in ["overview", "start_first"]:
                topic_query = topic_label
                if not topic_query and conv_ctx and getattr(conv_ctx, "active_topic_id", None):
                    topic_query = conv_ctx.active_topic_id
                if not topic_query:
                    try:
                        from backend.core.active_context import active_context_store
                        actx = active_context_store.get_context(student_id=1)
                        topic_query = actx.topic_label or actx.topic_id
                        subject = subject or actx.subject
                    except Exception:
                        pass
                
                # Check keywords in student utterance
                if not topic_query or any(k in clean_ans for k in ["quadrilateral", "math", "french", "revolution", "history", "optics"]):
                    if any(k in clean_ans for k in ["quadrilateral", "geometry", "polygon"]):
                        topic_query = "quadrilateral"
                        subject = "Mathematics"
                    elif any(k in clean_ans for k in ["french", "revolution", "bastille", "history"]):
                        topic_query = "french revolution"
                        subject = "History"
                    elif any(k in clean_ans for k in ["optics", "light", "refract", "reflect"]):
                        topic_query = "optics"
                        subject = "Physics"
                    elif any(k in clean_ans for k in ["circuit", "electricity", "current", "voltage", "resistor"]):
                        topic_query = "electric circuits"
                        subject = "Physics"

                topic_query = topic_query or "curriculum"
                from backend.core.topic_world import TopicWorldManager
                world = None
                try:
                    world = TopicWorldManager.get_topic_world(topic_query)
                except Exception:
                    world = None

                topic_name = world.identity.name if world else (topic_label or topic_query.replace("_", " ").title())
                world_concepts = world.concepts if (world and world.concepts) else []

                # Fallback to dynamic nodes in database if static world is not found
                if not world_concepts:
                    try:
                        import sqlite3
                        db_p = Path(__file__).resolve().parent.parent.parent / "DATABASE" / "onebuk.db"
                        with sqlite3.connect(str(db_p)) as conn:
                            cur = conn.cursor()
                            rows = cur.execute("""
                                SELECT label, definition, concept_id FROM dynamic_nodes 
                                WHERE LOWER(topic) = ? OR LOWER(topic) LIKE ? OR book_id IN (
                                    SELECT id FROM book_sources WHERE LOWER(title) LIKE ? OR LOWER(filename) LIKE ?
                                )
                                ORDER BY id ASC LIMIT 8
                            """, (topic_query.lower(), f"%{topic_query.lower()}%", f"%{topic_query.lower()}%", f"%{topic_query.lower()}%")).fetchall()
                            if not rows:
                                rows = cur.execute("SELECT label, definition, concept_id FROM dynamic_nodes ORDER BY id DESC LIMIT 5").fetchall()
                                rows.reverse()
                            if rows:
                                from collections import namedtuple
                                DynConcept = namedtuple("DynConcept", ["label", "definition", "concept_id"])
                                world_concepts = [DynConcept(label=r[0], definition=r[1], concept_id=r[2]) for r in rows]
                    except Exception:
                        pass

                # Handle "start_first" / which concept to begin with
                if interp.question_type == "start_first" or re.search(r"\\b(which|start|first|begin|guide me)\\b", clean_ans):
                    if world_concepts:
                        c1 = world_concepts[0]
                        return (
                            f"To begin mastering **{topic_name}**, definitely start with **Section 1: {c1.label}**!\\n\\n"
                            f"{c1.definition}\\n\\n"
                            f"Shall we explore {c1.label} together, or would you like to explore another section?"
                        )
                    else:
                        return f"To begin mastering {topic_name}, start with the foundational definitions and core principles. Where would you like to start?"

                # Full learning roadmap
                if world_concepts:
                    lines = [f"Welcome to **{topic_name}**! Here is your complete learning roadmap for this chapter:\\n"]
                    for idx, c in enumerate(world_concepts[:8], 1):
                        lines.append(f"{idx}. 📌 **{c.label}**: {c.definition}")
                    lines.append(f"\\nTo begin, I recommend starting with **{world_concepts[0].label}**. Would you like to start there, or choose any topic above?")
                    return "\\n".join(lines)
                else:
                    return f"Welcome to **{topic_name}**! What specific question or concept from this chapter would you like to explore?"'''

if old_overview in content:
    content = content.replace(old_overview, new_overview)
    print("2. Replaced overview and added SYLLABUS_ALIGNMENT")
elif old_overview.replace("\n", "\r\n") in content:
    content = content.replace(old_overview.replace("\n", "\r\n"), new_overview.replace("\n", "\r\n"))
    print("2. Replaced overview (CRLF)")
else:
    print("Error: old_overview not matched!")

p.write_text(content, encoding="utf-8")
print("Finished updating coach_service.py")
