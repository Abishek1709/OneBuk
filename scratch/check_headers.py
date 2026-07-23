spec_path = r"c:\Users\abish\OneDrive\Desktop\Offline_Ai\OneBuk\ONEBUK_TECHNICAL_SPEC.md"
output_path = r"c:\Users\abish\OneDrive\Desktop\Offline_Ai\scratch\spec_headers.txt"

headers = []
try:
    with open(spec_path, "r", encoding="utf-8") as f:
        for idx, line in enumerate(f, 1):
            if line.startswith("#"):
                headers.append(f"Line {idx}: {line.strip()}")
except Exception as e:
    headers.append(f"Error: {e}")

with open(output_path, "w", encoding="utf-8") as f:
    f.write("\n".join(headers))

print(f"Found {len(headers)} headings.")
