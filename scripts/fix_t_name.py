from pathlib import Path

p = Path("backend/core/coach_service.py")
content = p.read_text(encoding="utf-8")

old_block = """            # Syllabus Alignment Intent ("This is in my school syllabus")
            if getattr(interp, "goal", None) == ConversationalGoal.SYLLABUS_ALIGNMENT or getattr(interp, "question_type", "") == "syllabus":
                t_name = topic_label or "your syllabus topic"
                dynamic_sections = []
                try:
                    import sqlite3
                    from backend.core.active_context import active_context_store
                    actx = active_context_store.get_context(student_id=1)
                    t_name = actx.topic_label or actx.topic_id or t_name"""

new_block = """            # Syllabus Alignment Intent ("This is in my school syllabus")
            if getattr(interp, "goal", None) == ConversationalGoal.SYLLABUS_ALIGNMENT or getattr(interp, "question_type", "") == "syllabus":
                t_name = topic_label
                if not t_name:
                    try:
                        from backend.core.active_context import active_context_store
                        actx = active_context_store.get_context(student_id=1)
                        t_name = actx.topic_label or actx.topic_id
                    except Exception:
                        pass
                t_name = t_name or "your syllabus topic"
                dynamic_sections = []
                try:
                    import sqlite3"""

if old_block in content:
    content = content.replace(old_block, new_block)
    p.write_text(content, encoding="utf-8")
    print("Fixed t_name successfully (LF)")
elif old_block.replace("\n", "\r\n") in content:
    content = content.replace(old_block.replace("\n", "\r\n"), new_block.replace("\n", "\r\n"))
    p.write_text(content, encoding="utf-8")
    print("Fixed t_name successfully (CRLF)")
else:
    print("Block not found!")
