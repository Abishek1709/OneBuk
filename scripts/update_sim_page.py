from pathlib import Path

p = Path("OneBuk/frontend/src/features/simulation_lab/SimulationPage.jsx")
content = p.read_text(encoding="utf-8")

old_block = """        if (res.data.engine_type === 'stimulation') {
          setActiveTab('stimulation');
        } else if (res.data.simulation_type === 'circuit' || isCircuitConcept) {
          setActiveTab('circuit');
        }"""

new_block = """        const eng = res.data.engine_type || res.data.simulation_type;
        if (eng === 'chemistry' || eng === 'particle_kinetics') {
          setActiveTab('chemistry');
        } else if (eng === 'optics' || eng === 'ray_optics') {
          setActiveTab('optics');
        } else if (eng === 'magnetism' || eng === 'lorentz') {
          setActiveTab('magnetism');
        } else if (eng === 'stimulation') {
          setActiveTab('stimulation');
        } else if (eng === 'circuit' || isCircuitConcept) {
          setActiveTab('circuit');
        } else {
          setActiveTab('physics');
        }"""

if old_block in content:
    content = content.replace(old_block, new_block)
    p.write_text(content, encoding="utf-8")
    print("Updated SimulationPage.jsx (LF)")
elif old_block.replace("\n", "\r\n") in content:
    content = content.replace(old_block.replace("\n", "\r\n"), new_block.replace("\n", "\r\n"))
    p.write_text(content, encoding="utf-8")
    print("Updated SimulationPage.jsx (CRLF)")
else:
    print("Old block not found!")
