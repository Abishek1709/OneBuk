import os

keywords = ['stimulation', 'misconception', 'level', 'future', 'stimulation lab', 'see the future']
files_found = []

for root, dirs, files in os.walk('OneBuk/frontend/src'):
    for file in files:
        if file.endswith(('.jsx', '.js', '.css')):
            path = os.path.join(root, file)
            try:
                content = open(path, 'r', encoding='utf-8', errors='ignore').read().lower()
                matched = [kw for kw in keywords if kw in content]
                if matched:
                    files_found.append(f"{path}: {matched}")
            except Exception as e:
                pass

print("Search results in OneBuk:")
for f in files_found:
    print(f)
