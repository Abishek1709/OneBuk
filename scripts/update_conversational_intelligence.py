"""
Updates backend/core/conversational_intelligence.py to scope reference resolver,
add SYLLABUS_ALIGNMENT goal, and provide MATT_ analogies.
"""
from pathlib import Path

p = Path("backend/core/conversational_intelligence.py")
content = p.read_text(encoding="utf-8")

# 1. Add SYLLABUS_ALIGNMENT to ConversationalGoal
if 'CURRICULUM_OVERVIEW = "CURRICULUM_OVERVIEW"\n    CLOSURE_OR_THANKS = "CLOSURE_OR_THANKS"' in content:
    content = content.replace(
        'CURRICULUM_OVERVIEW = "CURRICULUM_OVERVIEW"\n    CLOSURE_OR_THANKS = "CLOSURE_OR_THANKS"',
        'CURRICULUM_OVERVIEW = "CURRICULUM_OVERVIEW"\n    SYLLABUS_ALIGNMENT = "SYLLABUS_ALIGNMENT"\n    CLOSURE_OR_THANKS = "CLOSURE_OR_THANKS"'
    )
    print("1. Added SYLLABUS_ALIGNMENT to ConversationalGoal")
elif 'CURRICULUM_OVERVIEW = "CURRICULUM_OVERVIEW"\r\n    CLOSURE_OR_THANKS = "CLOSURE_OR_THANKS"' in content:
    content = content.replace(
        'CURRICULUM_OVERVIEW = "CURRICULUM_OVERVIEW"\r\n    CLOSURE_OR_THANKS = "CLOSURE_OR_THANKS"',
        'CURRICULUM_OVERVIEW = "CURRICULUM_OVERVIEW"\r\n    SYLLABUS_ALIGNMENT = "SYLLABUS_ALIGNMENT"\r\n    CLOSURE_OR_THANKS = "CLOSURE_OR_THANKS"'
    )
    print("1. Added SYLLABUS_ALIGNMENT (CRLF)")

# 2. Scope ReferenceResolver.resolve against cross-domain hijacking
old_resolve = '''        if not matches:
            # Check for direct entity mentions in utterance (longest key first)
            lower_utt = utterance.lower()
            for key, meta in sorted(self.KNOWN_DOMAIN_ENTITIES.items(), key=lambda x: len(x[0]), reverse=True):
                if key in lower_utt:
                    ctx.entity_registry[key] = meta["entity"]
                    ctx.current_focus_entity = meta["entity"]
                    target_concept = meta["concept_id"]
                    break
            return resolved, target_concept, None'''

new_resolve = '''        if not matches:
            lower_utt = utterance.lower()
            topic_str = str(getattr(ctx, "active_topic", "") or "").lower()
            active_cid = str(getattr(ctx, "active_concept_id", "") or getattr(ctx, "active_concept", "") or "").upper()

            for key, meta in sorted(self.KNOWN_DOMAIN_ENTITIES.items(), key=lambda x: len(x[0]), reverse=True):
                if key in lower_utt:
                    entity_topic = meta.get("topic", "")
                    # Domain scope checks: do not let unrelated domain entities hijack active topic
                    if entity_topic == "chemistry" and not any(t in topic_str or active_cid.startswith(t) for t in ["chem", "reaction", "acid"]):
                        continue
                    if entity_topic == "electricity" and not any(t in topic_str or active_cid.startswith(t) for t in ["electric", "circuit", "physics", "ec_"]):
                        continue
                    if entity_topic == "math" and not any(t in topic_str or active_cid.startswith(t) for t in ["math", "geometry", "quadrilateral", "polygon"]):
                        continue

                    ctx.entity_registry[key] = meta["entity"]
                    ctx.current_focus_entity = meta["entity"]
                    target_concept = meta["concept_id"]
                    break
            return resolved, target_concept, None'''

if old_resolve in content:
    content = content.replace(old_resolve, new_resolve)
    print("2. Scoped ReferenceResolver direct mentions")
elif old_resolve.replace("\n", "\r\n") in content:
    content = content.replace(old_resolve.replace("\n", "\r\n"), new_resolve.replace("\n", "\r\n"))
    print("2. Scoped ReferenceResolver direct mentions (CRLF)")

# 3. Add SYLLABUS_ALIGNMENT intent in interpret()
old_intent = '''        elif re.search(r"\\b(what (do )?i need to learn|what should i (learn|study|know)|where (do|should) i start|what is this (chapter|topic|page|subject) about|what topics are (here|in this)|overview of (this|the)|learning (path|goals?|roadmap)|what can i learn here|tell me what to learn|what to learn here|how do i start|what am i learning|what is here|guide me|which to start|where to start|start first|start with|which one first|begin with)\\b", lower):
            goal = ConversationalGoal.CURRICULUM_OVERVIEW
            intent = IntentType.QUESTION_INQUIRY
            question_type = "start_first" if re.search(r"\\b(which|start|first|begin|guide me)\\b", lower) else "overview"
            response_mode = RepresentationMode.TECHNICAL_DEFINITION
            response_mode_v2 = ResponseMode.GUIDED_EXPLANATION
            cross_action = {
                "action": "OPEN_BRAIN_MAP",
                "concept_id": ref_concept or ctx.active_concept_id or "EC_01",
                "label": "Open Cognitive Brain Map"
            }'''

new_intent = '''        elif re.search(r"\\b(in my school syllabus|school syllabus|part of my syllabus|for my syllabus|in our syllabus|for school exam|for exam|in my syllabus|syllabus)\\b", lower):
            goal = ConversationalGoal.SYLLABUS_ALIGNMENT
            intent = IntentType.QUESTION_INQUIRY
            question_type = "syllabus"
            response_mode = RepresentationMode.TECHNICAL_DEFINITION
            response_mode_v2 = ResponseMode.GUIDED_EXPLANATION
            cross_action = {
                "action": "OPEN_BRAIN_MAP",
                "concept_id": ref_concept or ctx.active_concept_id,
                "label": "Open Cognitive Brain Map"
            }

        elif re.search(r"\\b(what (do )?i need to learn|what should i (learn|study|know)|where (do|should) i start|what is this (chapter|topic|page|subject) about|what topics are (here|in this)|overview of (this|the)|learning (path|goals?|roadmap)|what can i learn here|tell me what to learn|what to learn here|how do i start|what am i learning|what is here|guide me|which to start|where to start|start first|start with|which one first|begin with)\\b", lower):
            goal = ConversationalGoal.CURRICULUM_OVERVIEW
            intent = IntentType.QUESTION_INQUIRY
            question_type = "start_first" if re.search(r"\\b(which|start|first|begin|guide me)\\b", lower) else "overview"
            response_mode = RepresentationMode.TECHNICAL_DEFINITION
            response_mode_v2 = ResponseMode.GUIDED_EXPLANATION
            cross_action = {
                "action": "OPEN_BRAIN_MAP",
                "concept_id": ref_concept or ctx.active_concept_id,
                "label": "Open Cognitive Brain Map"
            }'''

if old_intent in content:
    content = content.replace(old_intent, new_intent)
    print("3. Added SYLLABUS_ALIGNMENT interpretation")
elif old_intent.replace("\n", "\r\n") in content:
    content = content.replace(old_intent.replace("\n", "\r\n"), new_intent.replace("\n", "\r\n"))
    print("3. Added SYLLABUS_ALIGNMENT interpretation (CRLF)")

# 4. Add MATT_ analogies to RepresentationSwitcher
old_ana = '''        # Chemistry
        "CHEM_01": "Think of a chemical reaction like rearranging Lego bricks: atoms are never created or destroyed, only unclipped from reactant molecules and reassembled into new product structures.",
        "CHEM_02": "Think of acids and bases like chemical proton donors and acceptors: an acid hands over a hydrogen ion (H⁺) while a base grabs it to form water in a neutralization handshake.",'''

new_ana = '''        # Chemistry & Matter
        "MATT_01": "Think of matter like a beach made of millions of tiny grains of sand: from far away it appears smooth and continuous, but up close it is composed of countless individual particles with empty space between them.",
        "MATT_02": "Think of particles of matter like people in an active crowded room: they are constantly moving, possess kinetic energy that accelerates with heat, and attract one another.",
        "MATT_03": "Think of the three states of matter like students in school: in solids they are locked arm-in-arm in a rigid grid; in liquids they walk freely through hallways; in gases they sprint across an open athletic field in all directions.",
        "MATT_04": "Think of heating matter like giving runners energy boosters: thermal energy increases particle vibration until attractive forces are overcome, changing states from solid to liquid and liquid to gas.",
        "MATT_05": "Think of evaporation like energetic runners jumping over a hurdle: the highest-kinetic-energy particles escape from the liquid surface into the air, leaving cooler particles behind.",
        "CHEM_01": "Think of a chemical reaction like rearranging Lego bricks: atoms are never created or destroyed, only unclipped from reactant molecules and reassembled into new product structures.",
        "CHEM_02": "Think of acids and bases like chemical proton donors and acceptors: an acid hands over a hydrogen ion (H⁺) while a base grabs it to form water in a neutralization handshake.",'''

if old_ana in content:
    content = content.replace(old_ana, new_ana)
    print("4. Added MATT_ analogies")
elif old_ana.replace("\n", "\r\n") in content:
    content = content.replace(old_ana.replace("\n", "\r\n"), new_ana.replace("\n", "\r\n"))
    print("4. Added MATT_ analogies (CRLF)")

p.write_text(content, encoding="utf-8")
print("Finished updating conversational_intelligence.py")
