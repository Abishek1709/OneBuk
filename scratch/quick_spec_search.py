import re

spec_path = r"c:\Users\abish\OneDrive\Desktop\Offline_Ai\OneBuk\ONEBUK_TECHNICAL_SPEC.md"
output_path = r"c:\Users\abish\OneDrive\Desktop\Offline_Ai\scratch\spec_matches.txt"

pattern = re.compile(r"\bF\d{2}\b")
matches = []

try:
    with open(spec_path, "r", encoding="utf-8") as f:
        for idx, line in enumerate(f, 1):
            found = pattern.findall(line)
            if found:
                matches.append(f"Line {idx} (Found {found}): {line.strip()}")
except Exception as e:
    matches.append(f"Error: {e}")

with open(output_path, "w", encoding="utf-8") as f:
    f.write("\n".join(matches))

print(f"Done. Found {len(matches)} matches.")
