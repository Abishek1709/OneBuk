import os

keywords = ['stimulation', 'misconception', 'level', 'future']
files_found = []

for root, dirs, files in os.walk('.'):
    # Skip python envs
    if '.venv' in root or 'ai_env' in root or '__pycache__' in root:
        continue
    for file in files:
        if file.endswith(('.html', '.js', '.css')):
            path = os.path.join(root, file)
            try:
                content = open(path, 'r', encoding='utf-8', errors='ignore').read().lower()
                matched = [kw for kw in keywords if kw in content]
                if matched:
                    files_found.append(f"{path}: {matched}")
            except Exception as e:
                pass

print("Search results:")
for f in files_found:
    print(f)
