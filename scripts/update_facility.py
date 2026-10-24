from pathlib import Path

p = Path("backend/core/conversational_intelligence.py")
content = p.read_text(encoding="utf-8")

old_block = """            is_optics = c_str.startswith("OPT") or "optic" in t_str or any(k in lower or k in str(resolved_refs) for k in ["optics", "refraction", "light", "lens", "ray", "mirror", "snell"])
            is_magnetism = c_str.startswith("MAG") or "magnet" in t_str or any(k in lower or k in str(resolved_refs) for k in ["magnet", "lorentz", "solenoid", "flux", "field line"])
            is_chemistry = c_str.startswith("CHEM") or "chem" in t_str or any(k in lower or k in str(resolved_refs) for k in ["reaction", "acid", "base", "metal", "kinetics"])

            if is_magnetism:
                facility = "lorentz_field"
            elif is_optics:
                facility = "ray_optics"
            elif is_chemistry:
                facility = "reaction_kinetics"
            else:
                facility = "circuit_lab" """

new_block = """            is_optics = c_str.startswith("OPT") or "optic" in t_str or any(k in lower or k in str(resolved_refs) for k in ["optics", "refraction", "light", "lens", "ray", "mirror", "snell"])
            is_magnetism = c_str.startswith("MAG") or "magnet" in t_str or any(k in lower or k in str(resolved_refs) for k in ["magnet", "lorentz", "solenoid", "flux", "field line"])
            is_matter = c_str.startswith("MATT") or "matter" in t_str or any(k in lower or k in str(resolved_refs) for k in ["matter", "states of matter", "particle", "solid", "liquid", "gas", "evaporat"])
            is_chemistry = c_str.startswith("CHEM") or "chem" in t_str or any(k in lower or k in str(resolved_refs) for k in ["reaction", "acid", "base", "metal", "kinetics"])
            is_geometry = c_str.startswith("QUAD") or "math" in t_str or "geometry" in t_str or any(k in lower for k in ["quadrilateral", "polygon", "angle", "triangle"])

            if is_matter:
                facility = "particle_kinetics"
            elif is_magnetism:
                facility = "lorentz_field"
            elif is_optics:
                facility = "ray_optics"
            elif is_chemistry:
                facility = "reaction_kinetics"
            elif is_geometry:
                facility = "geometry_sandbox"
            else:
                facility = "circuit_lab" """

# Strip trailing spaces on lines to match accurately
for l_old, l_new in [(old_block.strip(), new_block.strip())]:
    if l_old in content:
        content = content.replace(l_old, l_new)
        print("Replaced facility (LF)")
    elif l_old.replace("\n", "\r\n") in content:
        content = content.replace(l_old.replace("\n", "\r\n"), l_new.replace("\n", "\r\n"))
        print("Replaced facility (CRLF)")
    else:
        print("Facility old block not found!")

p.write_text(content, encoding="utf-8")
