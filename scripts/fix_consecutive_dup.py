from pathlib import Path

p = Path("backend/core/conversational_intelligence.py")
text = p.read_text(encoding="utf-8")

crlf = "\r\n" in text
nl = "\r\n" if crlf else "\n"

old_block = f"""            if alt_content:{nl}                final_text = f"Examining this from another angle: {{alt_content}}"{nl}            else:{nl}                analogy = self.representation_switcher.ANALOGIES_DATABASE.get(interp.concept_id) or self.representation_switcher.CONCRETE_EXAMPLES.get(interp.concept_id){nl}                if analogy:{nl}                    final_text = f"Looking at this from a different perspective: {{analogy}}"{nl}                else:{nl}                    turn_num = len(ctx.recent_turns) + 1{nl}                    final_text = f"To further explore {{interp.concept_id}} (perspective {{turn_num}}): notice how physical quantities dynamically govern this behavior in real time.\""""

new_block = f"""            last_assistant_resp = ctx.recent_turns[-1].get("assistant", "").strip().lower() if ctx.recent_turns else ""{nl}            if alt_content and alt_content.strip().lower() not in last_assistant_resp:{nl}                final_text = f"Examining this from another angle: {{alt_content}}"{nl}            else:{nl}                analogy = self.representation_switcher.ANALOGIES_DATABASE.get(interp.concept_id) or self.representation_switcher.CONCRETE_EXAMPLES.get(interp.concept_id){nl}                if analogy and analogy.strip().lower() not in last_assistant_resp:{nl}                    final_text = f"Looking at this from a different perspective: {{analogy}}"{nl}                else:{nl}                    turn_num = len(ctx.recent_turns) + 1{nl}                    final_text = f"To further explore {{interp.concept_id}} (step {{turn_num}}): notice how the physical properties directly determine its behavior.\""""

if old_block in text:
    text = text.replace(old_block, new_block)
    p.write_text(text, encoding="utf-8")
    print("Updated successfully!")
else:
    print("WARNING: old_block not found!")
