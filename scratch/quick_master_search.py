import re

master_path = r"c:\Users\abish\OneDrive\Desktop\Offline_Ai\OneBuk\ONEBUK_MASTER.md"
output_path = r"c:\Users\abish\OneDrive\Desktop\Offline_Ai\scratch\master_matches.txt"

pattern = re.compile(r"F\d{2}")
matches = []

try:
    with open(master_path, "r", encoding="utf-8", errors="ignore") as f:
        for idx, line in enumerate(f, 1):
            found = pattern.findall(line)
            if found:
                matches.append(f"Line {idx} ({found}): {line.strip()}")
except Exception as e:
    matches.append(f"Error: {e}")

with open(output_path, "w", encoding="utf-8") as f:
    f.write("\n".join(matches))

print(f"Done. Found {len(matches)} matches.")
