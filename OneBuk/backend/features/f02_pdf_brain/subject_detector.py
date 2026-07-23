"""
Detects the primary subject matter of a book chunk or full text.
Used to select the correct domain profile (Physics, Economics, Law, etc.).
"""

import logging
from typing import Dict
from models.llm import generate_response
from config import settings

logger = logging.getLogger("onebuk.subject")

class SubjectDetector:
    SUBJECT_PROMPT = """Analyze the following text sample from a book. 
Determine the primary academic subject (e.g., Physics, Economics, History, Law, Medicine).

TEXT SAMPLE:
{text_sample}

Output ONLY the subject name as a single word."""

    async def detect(self, text_sample: str) -> str:
        """Determines subject from first 1000 words of the book."""
        subject = await generate_response(
            system_prompt="You are a librarian. Identify the subject precisely.",
            history=[],
            user_message=self.SUBJECT_PROMPT.format(text_sample=text_sample[:3000]),
            temperature=settings.TEMP_ANALYTICAL
        )
        return subject.strip().capitalize()
