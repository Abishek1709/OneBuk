import os
import re

search_dir = r"c:\Users\abish\OneDrive\Desktop\Offline_Ai"
patterns = [
    re.compile(r"F\d{2}"),  # e.g., F01, F03
    re.compile(r"module", re.IGNORECASE),
    re.compile(r"OneBuk", re.IGNORECASE)
]

exclude_dirs = {".git", ".venv", "ai_env", "__pycache__", "scratch", "node_modules"}

results = []

for root, dirs, files in os.walk(search_dir):
    # filter out excluded dirs
    dirs[:] = [d for d in dirs if d not in exclude_dirs]
    for file in files:
        if file.endswith((".py", ".json", ".txt", ".md")):
            path = os.path.join(root, file)
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    for line_no, line in enumerate(f, 1):
                        for p in patterns:
                            if p.search(line):
                                rel_path = os.path.relpath(path, search_dir)
                                results.append((rel_path, line_no, line.strip()))
                                break
            except Exception as e:
                pass

print(f"Total matches found: {len(results)}")
for r in results[:100]: # limit to top 100
    print(f"{r[0]}:{r[1]}: {r[2][:120]}")
