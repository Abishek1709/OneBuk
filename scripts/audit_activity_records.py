import sys
sys.path.insert(0, r'C:\Users\91861\.gemini\antigravity\scratch\OneBuk')
from backend.core.activity_registry import activity_registry

acts = activity_registry.get_activities_for_topic("ncert_physics_class10_electricity")
print(f"Total Electricity activities: {len(acts)}")
for a in acts[:5]:
    print(f"ID: {a.activity_id} | Type: {a.activity_type} | Title: {a.title} | Concepts: {a.concept_ids}")

acts_matter = activity_registry.get_activities_for_topic("matter")
print(f"Total Matter activities: {len(acts_matter)}")
for a in acts_matter[:5]:
    print(f"ID: {a.activity_id} | Type: {a.activity_type} | Title: {a.title} | Concepts: {a.concept_ids}")

acts_optics = activity_registry.get_activities_for_topic("ncert_physics_class10_optics")
print(f"Total Optics activities: {len(acts_optics)}")
for a in acts_optics[:5]:
    print(f"ID: {a.activity_id} | Type: {a.activity_type} | Title: {a.title} | Concepts: {a.concept_ids}")

acts_mag = activity_registry.get_activities_for_topic("ncert_physics_class10_magnetism")
print(f"Total Magnetism activities: {len(acts_mag)}")
for a in acts_mag[:5]:
    print(f"ID: {a.activity_id} | Type: {a.activity_type} | Title: {a.title} | Concepts: {a.concept_ids}")
