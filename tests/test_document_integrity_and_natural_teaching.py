"""
OneBuk / IAECLS — Document Integrity, Natural Teaching Dialogue & Real Activity Verification
=============================================================================================
Verifies:
1. Quality gate correctly accepts clean pedagogical text and rejects corrupted/binary decodes.
2. Ingestion pipeline is idempotent and does not create duplicate book cards.
3. Extracted Class 9 Science textbook has correct 13-page count and 5 real grounded sections.
4. Reference resolver scopes domain entities, preventing CHEM_01 contamination in Matter/Physics sessions.
5. Natural conversational flows:
   - 'What do I need to learn in this PDF?' produces clean syllabus roadmaps without exposing internal IDs.
   - 'This is in my school syllabus' acknowledges alignment without generic Socratic questioning.
6. Village activities and simulation endpoints provide verified domain activities instead of DC circuit fallbacks.
"""

import pytest
import sqlite3
import hashlib
from pathlib import Path

from backend.core.pdf_extractor import LayoutAwarePDFExtractor
from backend.core.conversational_intelligence import (
    ConversationalIntelligenceEngine, ConversationContext, ConversationalGoal
)
from backend.core.coach_service import CoachService
from backend.core.pedagogy_engine import PedagogicalDirective
from backend.core.village_production_engine import village_production, ProductionJob
from backend.main import _fetch_all_books_from_db, get_book_topics, get_simulation_schema, DB_PATH


def test_quality_gate_accepts_clean_and_rejects_corrupted():
    """Verify that quality gate rejects binary byte decodes with high control character ratios."""
    extractor = LayoutAwarePDFExtractor()

    # Clean text
    clean_text = "Matter is particulate. Particles of matter have space between them and are continuously moving."
    q_clean = extractor.validate_extraction_quality(clean_text, total_pages=1)
    assert q_clean["is_valid"] is True
    assert q_clean["control_char_ratio"] == 0.0

    # Corrupted binary text (with control chars and replacement chars)
    corrupted_text = "HU\x0b V=p0kD\x159-\x03^\x0c\x19\x1c_BH5z)\x0c\x16\x0c\ufffdf!PXA@\x019\x1feJ" * 20
    q_bad = extractor.validate_extraction_quality(corrupted_text, total_pages=1)
    assert q_bad["is_valid"] is False
    assert "control characters" in q_bad["reason"].lower() or "replacement characters" in q_bad["reason"].lower()


def test_class_9_science_grounded_hierarchy():
    """Verify that Class 9 Science PDF yields 13 pages and real NCERT sections without gibberish."""
    extractor = LayoutAwarePDFExtractor()
    pdf_path = Path("DATA/books/class 9 science-11-23.pdf")
    if not pdf_path.exists():
        pytest.skip("class 9 science PDF not found in DATA/books")

    doc_tree = extractor.extract_from_pdf(pdf_path)
    assert doc_tree.total_pages == 13
    assert "Matter" in doc_tree.title

    # Must contain real NCERT sections
    section_titles = [s.title for ch in doc_tree.chapters for s in ch.sections if s.title != "Overview"]
    assert any("Physical Nature of Matter" in t for t in section_titles)
    assert any("Characteristics of Particles of Matter" in t for t in section_titles)
    assert any("States of Matter" in t for t in section_titles)
    assert any("Can Matter Change its State" in t for t in section_titles)
    assert any("Evaporation" in t for t in section_titles)

    # Ensure no control-character gibberish in section names
    for title in section_titles:
        assert not any(ord(c) < 32 for c in title)
        assert not any(bad in title for bad in ["HU\x0b", "Kl\x01", "Pq!", "Q\x1c"])


def test_no_duplicate_books_in_catalog():
    """Verify that _fetch_all_books_from_db does not produce duplicate cards for the same book."""
    books = _fetch_all_books_from_db()
    filenames = [b["filename"] for b in books if b.get("filename")]
    assert len(filenames) == len(set(filenames)), f"Duplicate book filenames found in catalog: {filenames}"

    # Verify Class 9 Science appears once with 13 pages
    c9_books = [b for b in books if "class 9 science" in b["filename"].lower() or "matter in our" in b["title"].lower()]
    assert len(c9_books) == 1
    assert c9_books[0]["total_pages"] == 13
    assert c9_books[0]["total_concepts"] >= 4


def test_reference_resolver_domain_scoping_prevents_chem_01_contamination():
    """Verify that mentions of 'reaction' in a Matter session do NOT hijack target concept to CHEM_01."""
    ci = ConversationalIntelligenceEngine()
    ctx = ConversationContext(
        session_id="sess_scoping_test",
        student_id=1,
        active_topic="Matter in Our Surroundings",
        active_concept_id="MATT_01",
        active_concept="MATT_01"
    )

    # Student asks about chemical aspect or reactions during Class 9 Science
    _, ref_cid, _ = ci.resolver.resolve("How do chemical reactions relate to particles?", ctx)
    # Must NOT switch to CHEM_01 because active domain is Matter
    assert ref_cid != "CHEM_01"


def test_curriculum_overview_roadmap_does_not_expose_internal_ids():
    """Verify that 'What do I need to learn in this PDF?' produces a clean roadmap without raw IDs."""
    ci = ConversationalIntelligenceEngine()
    coach = CoachService()

    ctx = ConversationContext(
        session_id="sess_roadmap_test",
        student_id=1,
        active_topic="Matter in Our Surroundings",
        active_concept_id="MATT_01",
        active_concept="MATT_01"
    )

    interp = ci.interpreter.interpret("What do I need to learn in this PDF?", ctx)
    assert interp.goal == ConversationalGoal.CURRICULUM_OVERVIEW

    directive = PedagogicalDirective(
        strategy="SOCRATIC_QUESTION",
        action_type="QUESTION",
        target_concept="MATT_01",
        allow_direct_answer=False,
        scaffolding_level="MODERATE",
        instruction_for_coach="",
        target_task_type="SOCRATIC_EXPLANATION"
    )

    resp = coach.construct_socratic_prompt(
        directive=directive,
        concept_name="Physical Nature of Matter",
        student_answer="What do I need to learn in this PDF?",
        interp=interp,
        conv_ctx=ctx,
        topic_label="Matter in Our Surroundings"
    )

    # Must contain roadmap sections
    assert "Physical Nature of Matter" in resp
    assert "States of Matter" in resp
    assert "Evaporation" in resp

    # Must NEVER expose internal concept IDs like (MATT_01) or (CLAS_01) as topic labels
    assert "(MATT_01)" not in resp
    assert "(CLAS_01)" not in resp
    assert "(CHEM_01)" not in resp


def test_school_syllabus_intent_acknowledgment():
    """Verify that 'This is in my school syllabus' adapts the plan without interrogating why."""
    ci = ConversationalIntelligenceEngine()
    coach = CoachService()

    ctx = ConversationContext(
        session_id="sess_syllabus_test",
        student_id=1,
        active_topic="Matter in Our Surroundings",
        active_concept_id="MATT_01",
        active_concept="MATT_01"
    )

    interp = ci.interpreter.interpret("This is in my school syllabus", ctx)
    assert interp.goal == ConversationalGoal.SYLLABUS_ALIGNMENT

    directive = PedagogicalDirective(
        strategy="SOCRATIC_QUESTION",
        action_type="QUESTION",
        target_concept="MATT_01",
        allow_direct_answer=False,
        scaffolding_level="MODERATE",
        instruction_for_coach="",
        target_task_type="SOCRATIC_EXPLANATION"
    )

    resp = coach.construct_socratic_prompt(
        directive=directive,
        concept_name="Physical Nature of Matter",
        student_answer="This is in my school syllabus",
        interp=interp,
        conv_ctx=ctx,
        topic_label="Matter in Our Surroundings"
    )

    # Must acknowledge syllabus and exam focus
    assert "syllabus" in resp.lower() or "exam" in resp.lower()
    # Must NOT ask generic 'why do you want to learn this?'
    assert "why do you want to learn this" not in resp.lower()
    assert "what interests you" not in resp.lower()


def test_village_activity_and_simulation_no_circuit_fallback_for_matter():
    """Verify that Village activities and simulation schemas for Matter use particle kinetics, not circuits."""
    job_sim = ProductionJob(
        priority=1,
        job_id="job_sim_matter_test",
        book_id="39",
        topic_id="Matter in Our Surroundings",
        concept_id="MATT_03",
        activity_type="SIMULATION"
    )

    payload_sim = village_production._generate_deterministic_fallback(job_sim)
    assert payload_sim["engine_type"] == "chemistry"
    assert "Particle" in payload_sim["title"]
    assert "default_voltage" not in payload_sim  # No fake circuit parameters

    # Test QUIZ fallback
    job_quiz = ProductionJob(
        priority=1,
        job_id="job_quiz_matter_test",
        book_id="39",
        topic_id="Matter in Our Surroundings",
        concept_id="MATT_01",
        activity_type="QUIZ"
    )
    payload_quiz = village_production._generate_deterministic_fallback(job_quiz)
    assert "kinetic energy" in payload_quiz["question"].lower()
    assert "Ohm's Law" not in payload_quiz["explanation"]  # No Ohm's law leakage

    # Test GET /api/simulation/MATT_03 schema
    sim_schema = get_simulation_schema("MATT_03")
    assert sim_schema["engine_type"] == "chemistry"
    assert sim_schema["simulation_type"] == "chemistry"
    assert "temperature" in [v["id"] for v in sim_schema["variables"]]
