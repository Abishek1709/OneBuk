import re

def extract_topic_metadata(document_text: str, ui_index: int) -> dict:
    """
    Parses document text to extract chapter headings and titles.
    Uses ui_index to select the specific chapter.
    """
    # Pattern to match "CHAPTER N" followed by a title on the next line or same line
    # Matches: CHAPTER 1, Chapter 1:, Chapter One, etc.
    # Followed by a non-empty title string
    # Pattern to match "CHAPTER N" followed by a title
    pattern = re.compile(r"(?i)CHAPTER\s+(\d+|[A-Za-z]+)[:.]?\s*(.*)")
    
    matches = []
    lines = document_text.split('\n')
    for i, line in enumerate(lines):
        line = line.strip()
        if not line: continue
        
        match = pattern.search(line)
        if match:
            chap_num_raw = match.group(1)
            chap_title = match.group(2).strip()
            
            # If title is empty or a fragment, check the next line
            if (not chap_title or len(chap_title) < 5 or chap_title.lower().startswith('will')) and i + 1 < len(lines):
                next_line = lines[i+1].strip()
                if next_line and not pattern.search(next_line):
                    chap_title = next_line
            
            # Convert roman/word numbers to int if possible (simplified for now)
            try:
                chap_num = int(chap_num_raw)
            except:
                chap_num = chap_num_raw
                
            matches.append({
                "chapter_number": chap_num,
                "chapter_title": chap_title or "Untitled",
                "full_label": f"Chapter {chap_num}: {chap_title or 'Untitled'}"
            })

    # If we found matches, use ui_index to select
    if matches and 0 <= ui_index < len(matches):
        return matches[ui_index]
    
    # Fallback
    return {
        "full_label": "Unknown Chapter", 
        "chapter_number": None, 
        "chapter_title": None
    }
