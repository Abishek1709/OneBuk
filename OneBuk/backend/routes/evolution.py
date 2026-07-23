import re
from fastapi import APIRouter, HTTPException
from pathlib import Path
from typing import List, Dict

router = APIRouter(prefix="/api/evolution", tags=["evolution"])

EVOLUTION_FILE = Path(__file__).resolve().parent.parent.parent / "SYSTEM_EVOLUTION.md"

@router.get("")
async def get_evolution() -> List[Dict]:
    """Parses SYSTEM_EVOLUTION.md and returns a structured roadmap."""
    if not EVOLUTION_FILE.exists():
        return []

    try:
        content = EVOLUTION_FILE.read_text(encoding="utf-8")
        
        # Split by Dates (## [2026-05-12])
        date_blocks = re.split(r'##\s+\[(.*?)\]\s+(.*)', content)
        
        milestones = []
        
        # date_blocks[0] is header info, then pairs of (date, title, features_content)
        for i in range(1, len(date_blocks), 3):
            date_str = date_blocks[i].strip()
            wave_title = date_blocks[i+1].strip()
            features_raw = date_blocks[i+2].strip()
            
            # Split features_raw by (### 1. Feature)
            feature_blocks = re.split(r'###\s+\d+\.\s+(.*)', features_raw)
            
            for j in range(1, len(feature_blocks), 2):
                feature_name = feature_blocks[j].strip()
                feature_details = feature_blocks[j+1].strip()
                
                # Extract What, Architectural Changes, Reasoning
                what = re.search(r'-\s+\*\*What\*\*:\s*(.*)', feature_details)
                arch = re.search(r'-\s+\*\*Architectural Changes\*\*:\s*([\s\S]*?)(?=-\s+\*\*Reasoning\*\*|$)', feature_details)
                reason = re.search(r'-\s+\*\*Reasoning\*\*:\s*([\s\S]*?)(?=$)', feature_details)
                
                milestones.append({
                    "date": date_str,
                    "wave": wave_title,
                    "title": feature_name,
                    "what": what.group(1).strip() if what else "",
                    "changes": arch.group(1).strip() if arch else "",
                    "reasoning": reason.group(1).strip() if reason else ""
                })
        
        return milestones

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse evolution log: {str(e)}")
