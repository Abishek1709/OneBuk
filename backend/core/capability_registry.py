"""
OneBuk / IAECLS — Village Capability Registry
=============================================
Maintains an authoritative registry of all 23 OneBuk OS applications,
their supported subjects, activity types, input schemas, and execution routes.
Allows the Village Production Engine to route generated activities to their
rightful destination applications.
"""

from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field


class ModuleCapability(BaseModel):
    module_id: str
    name: str
    supported_subjects: List[str]  # e.g. ["Science", "Physics", "Chemistry"]
    supported_activity_types: List[str]  # e.g. ["SIMULATION", "EXPERIMENT"]
    input_schema: Dict[str, Any] = Field(default_factory=dict)
    output_types: List[str] = Field(default_factory=list)
    topic_scope: str = "GLOBAL"  # "TOPIC_BOUND", "LESSON_BOUND", "GLOBAL"
    evidence_contract: str = "EVIDENCE_V2"
    execution_route: str
    description: str = ""
    status: str = "ACTIVE"


class VillageCapabilityRegistry:
    """Registry of capabilities across all OneBuk modules."""

    def __init__(self):
        self._registry: Dict[str, ModuleCapability] = {}
        self._register_default_capabilities()

    def _register_default_capabilities(self):
        defaults = [
            ModuleCapability(
                module_id="f01_companion",
                name="Companion (Bramble)",
                supported_subjects=["All"],
                supported_activity_types=["WELLNESS", "REFLECTION", "AFFECTIVE_COACH"],
                topic_scope="GLOBAL",
                execution_route="/pet",
                description="Contextual 3D companion providing intuition, emotional reset, and guidance."
            ),
            ModuleCapability(
                module_id="f02_pdf_brain",
                name="PDF Brain",
                supported_subjects=["All"],
                supported_activity_types=["DOCUMENT_INGEST", "GRAPH_EXTRACTION"],
                topic_scope="GLOBAL",
                execution_route="/ingest",
                description="Ingests curriculum textbooks and extracts concept graphs and knowledge packs."
            ),
            ModuleCapability(
                module_id="f03_simulation_lab",
                name="Simulation Lab",
                supported_subjects=["Science", "Physics", "Chemistry"],
                supported_activity_types=["SIMULATION", "EXPERIMENT", "PREDICTION_TASK"],
                topic_scope="TOPIC_BOUND",
                execution_route="/lab/{concept_id}",
                description="Interactive virtual laboratory with real-time variable manipulation and MNA solvers."
            ),
            ModuleCapability(
                module_id="f04_writing_workshop",
                name="Writing Workshop",
                supported_subjects=["English", "Social Science", "Science"],
                supported_activity_types=["ESSAY", "SCIENTIFIC_EXPLANATION", "ARGUMENTATION"],
                topic_scope="TOPIC_BOUND",
                execution_route="/writing/{concept_id}",
                description="AI-guided writing and editorial feedback on conceptual explanations."
            ),
            ModuleCapability(
                module_id="f05_challenge_arena",
                name="Challenge Arena",
                supported_subjects=["All"],
                supported_activity_types=["CHALLENGE", "QUIZ", "COMPETITIVE_DRILL"],
                topic_scope="TOPIC_BOUND",
                execution_route="/arena",
                description="Asynchronous 1v1 concept duels against peer ghost profiles."
            ),
            ModuleCapability(
                module_id="f06_talent_stage",
                name="Talent Stage",
                supported_subjects=["All"],
                supported_activity_types=["SHOWCASE", "PEER_FEEDBACK"],
                topic_scope="GLOBAL",
                execution_route="/stage",
                description="Platform to publish student creations, circuit topologies, and explanations."
            ),
            ModuleCapability(
                module_id="f07_brain_map",
                name="Brain Map",
                supported_subjects=["All"],
                supported_activity_types=["GRAPH_INSPECTION", "MASTERY_VISUALIZATION"],
                topic_scope="TOPIC_BOUND",
                execution_route="/brainmap?topic={topic_id}",
                description="Topological DAG graph of concepts, prerequisites, and live BKT mastery scores."
            ),
            ModuleCapability(
                module_id="f08_story_mode",
                name="Story Mode",
                supported_subjects=["Science", "Social Science", "English"],
                supported_activity_types=["STORY", "ROLEPLAY", "BRANCHING_NARRATIVE"],
                topic_scope="TOPIC_BOUND",
                execution_route="/story",
                description="Immersive narrative learning where conceptual decisions determine story outcomes."
            ),
            ModuleCapability(
                module_id="f09_exam_coach",
                name="Exam Coach",
                supported_subjects=["All"],
                supported_activity_types=["MOCK_EXAM", "TIMED_DRILL", "DIAGNOSTIC_ASSESSMENT"],
                topic_scope="TOPIC_BOUND",
                execution_route="/exam",
                description="Curriculum-aligned mock tests and diagnostic weakness targeting."
            ),
            ModuleCapability(
                module_id="f10_voice_mode",
                name="Voice Mode",
                supported_subjects=["All"],
                supported_activity_types=["VOICE_DIALOGUE", "PRONUNCIATION"],
                topic_scope="GLOBAL",
                execution_route="/voice",
                description="Hands-free voice interface for Socratic dialogue."
            ),
            ModuleCapability(
                module_id="f11_daily_spark",
                name="Daily Spark",
                supported_subjects=["All"],
                supported_activity_types=["ANALOGY", "INTUITION_STARTER"],
                topic_scope="TOPIC_BOUND",
                execution_route="/spark",
                description="Bite-sized daily intuition starter connecting concepts to real-world phenomena."
            ),
            ModuleCapability(
                module_id="f12_parent_window",
                name="Parent Window",
                supported_subjects=["All"],
                supported_activity_types=["REPORTING", "COGNITIVE_SUMMARY"],
                topic_scope="GLOBAL",
                execution_route="/parent",
                description="Digest of learner progress, cognitive strain, and mastery milestones."
            ),
            ModuleCapability(
                module_id="f13_peer_tutor",
                name="Peer Tutor",
                supported_subjects=["All"],
                supported_activity_types=["PEER_MATCHING", "PROTEGE_TEACHING"],
                topic_scope="TOPIC_BOUND",
                execution_route="/peer-tutor",
                description="Algorithmic matching between struggling learners and peer mentors."
            ),
            ModuleCapability(
                module_id="f14_multilingual",
                name="Translator",
                supported_subjects=["All"],
                supported_activity_types=["TRANSLATION", "LOCAL_LANGUAGE_AUDIO"],
                topic_scope="GLOBAL",
                execution_route="/translate",
                description="Offline vernacular translation of academic concepts."
            ),
            ModuleCapability(
                module_id="f15_admin",
                name="Command Dashboard",
                supported_subjects=["All"],
                supported_activity_types=["SYSTEM_TELEMETRY", "CLASSROOM_ANALYTICS"],
                topic_scope="GLOBAL",
                execution_route="/admin",
                description="Educator telemetry and classroom mastery heatmaps."
            ),
            ModuleCapability(
                module_id="f16_game_library",
                name="Game Library",
                supported_subjects=["All"],
                supported_activity_types=["GAME", "MATCH_PAIRS", "CONCEPT_SORTER"],
                topic_scope="TOPIC_BOUND",
                execution_route="/games",
                description="Subject-aware educational mini-games targeting rapid recall and pattern matching."
            ),
            ModuleCapability(
                module_id="f17_formula_forge",
                name="Formula Forge",
                supported_subjects=["Science", "Physics", "Chemistry", "Mathematics"],
                supported_activity_types=["FORMULA_DRILL", "EQUATION_BALANCING"],
                topic_scope="TOPIC_BOUND",
                execution_route="/formula",
                description="Interactive algebraic derivations and step-by-step formula drills."
            ),
            ModuleCapability(
                module_id="f18_debate_club",
                name="Debate Club",
                supported_subjects=["Science", "Social Science"],
                supported_activity_types=["DEBATE", "COUNTEREXAMPLE_PROBE"],
                topic_scope="TOPIC_BOUND",
                execution_route="/debate",
                description="Structured argumentation defending scientific or historical claims."
            ),
            ModuleCapability(
                module_id="f19_time_machine",
                name="Time Machine",
                supported_subjects=["All"],
                supported_activity_types=["SPACED_RETRIEVAL", "PROGRESS_PLAYBACK"],
                topic_scope="TOPIC_BOUND",
                execution_route="/timeline",
                description="Spaced retrieval scheduler and cognitive journey playback."
            ),
            ModuleCapability(
                module_id="f20_curiosity_corner",
                name="Curiosity Corner",
                supported_subjects=["All"],
                supported_activity_types=["OPEN_INQUIRY", "THOUGHT_EXPERIMENT"],
                topic_scope="GLOBAL",
                execution_route="/curiosity",
                description="Socratic exploration of out-of-syllabus and advanced inquiries."
            ),
            ModuleCapability(
                module_id="f21_update_engine",
                name="Update Engine",
                supported_subjects=["All"],
                supported_activity_types=["MESH_SYNC", "PACKAGE_DISTRIBUTION"],
                topic_scope="GLOBAL",
                execution_route="/system",
                description="Local peer-to-peer sneakernet synchronization."
            ),
            ModuleCapability(
                module_id="f22_mindful_pause",
                name="Mindful Pause",
                supported_subjects=["All"],
                supported_activity_types=["AFFECTIVE_RESET", "BREATHING_EXERCISE"],
                topic_scope="GLOBAL",
                execution_route="/pause",
                description="Guided breathing and emotional reset when cognitive overload is detected."
            ),
            ModuleCapability(
                module_id="f23_class_radio",
                name="Class Radio",
                supported_subjects=["All"],
                supported_activity_types=["BROADCAST", "CONCEPT_OF_THE_DAY"],
                topic_scope="GLOBAL",
                execution_route="/radio",
                description="Teacher mesh broadcasts and classroom-wide audio transmissions."
            ),
            ModuleCapability(
                module_id="core_learn",
                name="Learn (Socratic Coach)",
                supported_subjects=["All"],
                supported_activity_types=["SOCRATIC_COACH", "REPRESENTATION_SWITCHING"],
                topic_scope="TOPIC_BOUND",
                execution_route="/learn/{concept_id}",
                description="Central conversational orchestrator coordinating dialogue, suggestions, and reflections."
            )
        ]
        for cap in defaults:
            self._registry[cap.module_id] = cap

    def get_capability(self, module_id: str) -> Optional[ModuleCapability]:
        return self._registry.get(module_id)

    def find_matching_modules(self, subject: str, activity_type: str) -> List[ModuleCapability]:
        matches = []
        for cap in self._registry.values():
            subj_match = "All" in cap.supported_subjects or any(s.lower() == subject.lower() for s in cap.supported_subjects)
            act_match = any(a.lower() == activity_type.lower() for a in cap.supported_activity_types)
            if subj_match and act_match:
                matches.append(cap)
        return matches

    def list_all_capabilities(self) -> List[Dict[str, Any]]:
        return [cap.dict() for cap in self._registry.values()]

    def is_app_ready(self, module_id: str, topic_id: str = '', concept_id: str = '') -> bool:
        cap = self._registry.get(module_id)
        if not cap or cap.status != 'ACTIVE':
            return False
        if module_id == 'f03_simulation_lab':
            c_str = str(concept_id).upper()
            t_str = str(topic_id).lower()
            return any([
                c_str.startswith('MATT') or 'matter' in t_str,
                c_str.startswith('OPT') or 'optic' in t_str or 'light' in t_str,
                c_str.startswith('EC') or 'circuit' in t_str or 'electric' in t_str,
                c_str.startswith('MAG') or 'magnet' in t_str,
                c_str.startswith('CHEM') or 'chem' in t_str,
                c_str.startswith('QUAD') or 'math' in t_str or 'geometry' in t_str
            ])
        return True

    def build_launch_route(self, module_id: str, concept_id: str = 'EC_01', topic_id: str = '', student_id: int = 1) -> str:
        cap = self._registry.get(module_id)
        if not cap:
            return f'/learn/{concept_id}'
        route = cap.execution_route.replace('{concept_id}', str(concept_id)).replace('{topic_id}', str(topic_id))
        if module_id == 'f03_simulation_lab':
            c_str = str(concept_id).upper()
            t_str = str(topic_id).lower()
            if c_str.startswith('MATT') or 'matter' in t_str:
                facility = 'particle_kinetics'
            elif c_str.startswith('OPT') or 'optic' in t_str or 'light' in t_str:
                facility = 'ray_optics'
            elif c_str.startswith('MAG') or 'magnet' in t_str:
                facility = 'lorentz_field'
            elif c_str.startswith('CHEM') or 'chem' in t_str:
                facility = 'reaction_kinetics'
            elif c_str.startswith('QUAD') or 'math' in t_str or 'geometry' in t_str:
                facility = 'geometry_sandbox'
            else:
                facility = 'circuit_lab'
            return f'/lab/{concept_id}?facility={facility}'
        return route

    def build_suggestion_card(
        self,
        module_id: str,
        concept_id: str,
        topic_id: str = '',
        rationale: str = '',
        label: str = None
    ) -> Dict[str, Any]:
        cap = self._registry.get(module_id)
        name = cap.name if cap else module_id
        desc = cap.description if cap else ''
        route = self.build_launch_route(module_id, concept_id=concept_id, topic_id=topic_id)
        card_label = label or f'Launch {name}'
        return {
            'action': 'SUGGEST_ACTIVITY',
            'action_type': 'SUGGEST_ACTIVITY',
            'module_id': module_id,
            'title': name,
            'description': desc,
            'route': route,
            'target_concept': concept_id,
            'topic_id': topic_id,
            'rationale': rationale or f'Interactive {name} activity to strengthen your grasp of {concept_id}.',
            'status': 'PENDING_APPROVAL',
            'label': card_label
        }

    def resolve_activity_suggestion(
        self,
        utterance: str,
        concept_id: str,
        topic_id: str = '',
        subject: str = ''
    ) -> Optional[Dict[str, Any]]:
        lower = utterance.lower()
        unsupported_keywords = ['vr', 'virtual reality', 'dissection', '3d scan', 'robot', 'quantum']
        if any(uk in lower for uk in unsupported_keywords):
            return {
                'action': 'UNSUPPORTED_CAPABILITY',
                'action_type': 'UNSUPPORTED_CAPABILITY',
                'requested': utterance,
                'reason': 'This capability is not currently available in OneBuk OS.',
                'supported_alternatives': ['f03_simulation_lab', 'f04_writing_workshop', 'f05_challenge_arena'],
                'status': 'UNAVAILABLE'
            }
        if any(k in lower for k in ['simulation', 'lab', 'experiment', 'visualize', 'show me', 'bench']):
            if self.is_app_ready('f03_simulation_lab', topic_id=topic_id, concept_id=concept_id):
                return self.build_suggestion_card(
                    module_id='f03_simulation_lab',
                    concept_id=concept_id,
                    topic_id=topic_id,
                    rationale=f'Interactive simulation lab to test and observe {concept_id} in real-time.'
                )
        if any(k in lower for k in ['brain map', 'concept map', 'knowledge graph', 'prerequisites', 'progress map']):
            return self.build_suggestion_card(
                module_id='f07_brain_map',
                concept_id=concept_id,
                topic_id=topic_id,
                rationale='Topological graph of concepts and prerequisites for this syllabus chapter.'
            )
        if any(k in lower for k in ['quiz', 'challenge', 'test me', 'duel', 'arena', 'battle']):
            return self.build_suggestion_card(
                module_id='f05_challenge_arena',
                concept_id=concept_id,
                topic_id=topic_id,
                rationale='Timed diagnostic challenge against peer ghost profiles to verify your mastery.'
            )
        if any(k in lower for k in ['writing', 'essay', 'explain in words', 'paragraph', 'argument']):
            return self.build_suggestion_card(
                module_id='f04_writing_workshop',
                concept_id=concept_id,
                topic_id=topic_id,
                rationale='Structured writing workshop to articulate your conceptual understanding with AI feedback.'
            )
        if any(k in lower for k in ['formula forge', 'derive formula', 'equation drill', 'balance equation']):
            return self.build_suggestion_card(
                module_id='f17_formula_forge',
                concept_id=concept_id,
                topic_id=topic_id,
                rationale='Interactive algebraic equation derivations and variable balancing.'
            )
        if any(k in lower for k in ['story', 'narrative', 'adventure', 'roleplay']):
            return self.build_suggestion_card(
                module_id='f08_story_mode',
                concept_id=concept_id,
                topic_id=topic_id,
                rationale='Immersive branching narrative exploring this concept through storytelling.'
            )
        if any(k in lower for k in ['game', 'play a game', 'match pairs', 'mini game', 'sort']):
            return self.build_suggestion_card(
                module_id='f16_game_library',
                concept_id=concept_id,
                topic_id=topic_id,
                rationale='Subject-aware mini-game targeting rapid recall and pattern matching.'
            )
        if any(k in lower for k in ['debate', 'counterexample', 'argumentation', 'defend']):
            return self.build_suggestion_card(
                module_id='f18_debate_club',
                concept_id=concept_id,
                topic_id=topic_id,
                rationale='Structured scientific debate defending claims and testing counterexamples.'
            )
        return None


# Singleton
village_capabilities = VillageCapabilityRegistry()