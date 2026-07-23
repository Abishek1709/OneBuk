import os

search_dir = r"c:\Users\abish\OneDrive\Desktop\Offline_Ai"
output_path = r"c:\Users\abish\OneDrive\Desktop\Offline_Ai\scratch\folder_search_results.txt"
results = []

for root, dirs, files in os.walk(search_dir):
    # Skip standard big directories
    if any(p in root for p in [".git", ".venv", "ai_env", "__pycache__", "scratch", "node_modules"]):
        continue
    for file in files:
        if file.endswith((".py", ".json", ".txt", ".md")):
            path = os.path.join(root, file)
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    for line_no, line in enumerate(f, 1):
                        if "23_modules" in line or "23 modules" in line.lower():
                            results.append(f"{os.path.relpath(path, search_dir)}:{line_no}: {line.strip()}")
            except Exception as e:
                pass

with open(output_path, "w", encoding="utf-8") as f:
    f.write("\n".join(results))

print(f"Search done. Found {len(results)} matches.")
