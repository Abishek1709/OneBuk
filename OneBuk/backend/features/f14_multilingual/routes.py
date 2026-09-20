from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import logging
from core.language_service import LanguageService

logger = logging.getLogger("onebuk.features.f14.translate")
router = APIRouter(prefix="/api/translate", tags=["F14 Multilingual Translator"])
lang_service = LanguageService()

SUPPORTED_LANGUAGES = [
    {"code": "hi", "name": "Hindi", "native": "हिन्दी", "flag": "🇮🇳"},
    {"code": "ta", "name": "Tamil", "native": "தமிழ்", "flag": "🇮🇳"},
    {"code": "te", "name": "Telugu", "native": "తెలుగు", "flag": "🇮🇳"},
    {"code": "kn", "name": "Kannada", "native": "ಕನ್ನಡ", "flag": "🇮🇳"},
    {"code": "bn", "name": "Bengali", "native": "বাংলা", "flag": "🇮🇳"},
    {"code": "mr", "name": "Marathi", "native": "मराठी", "flag": "🇮🇳"},
    {"code": "es", "name": "Spanish", "native": "Español", "flag": "🇪🇸"},
    {"code": "fr", "name": "French", "native": "Français", "flag": "🇫🇷"},
    {"code": "de", "name": "German", "native": "Deutsch", "flag": "🇩🇪"}
]

GLOSSARY_DATA: Dict[str, Dict[str, Any]] = {
    "EC_05": {
        "concept_id": "EC_05",
        "english_term": "Ohm's Law (V = IR)",
        "english_def": "The electric current through a conductor between two points is directly proportional to the voltage across the two points and inversely proportional to the resistance.",
        "translations": {
            "hi": {
                "term": "ओम का नियम",
                "phonetic": "Ohm ka Niyam",
                "definition": "किसी चालक के सिरों के बीच का विभवान्तर उसमें प्रवाहित विद्युत धारा के समानुपाती होता है (V = I × R)।",
                "analogy": "जल प्रवाह सादृश्य: जैसे पानी का दबाव पाइप में जल प्रवाह को बढ़ाता है, वैसे ही वोल्टेज धारा को बढ़ाता है।"
            },
            "ta": {
                "term": "ஓம் விதி",
                "phonetic": "Ohm Vidhi",
                "definition": "ஒரு கடத்தியின் வழியே பாயும் மின்னோட்டம் அதன் முனைகளுக்கு இடைப்பட்ட மின்னழுத்த வேறுபாட்டிற்கு நேர்விகிதத்தில் இருக்கும்.",
                "analogy": "நீர் அழுத்த ஒப்புமை: அழுத்த வேறுபாடு அதிகமானால் நீர் வேகமாகப் பாயும்."
            },
            "te": {
                "term": "ఓమ్ నియమం",
                "phonetic": "Ohm Niyamam",
                "definition": "స్థిర ఉష్ణోగ్రత వద్ద ఒక వాహకం గుండా ప్రవహించే విద్యుత్ ప్రవాహం దాని చివరల మధ్య ఉన్న పొటెన్షియల్ భేదానికి అనులోమానుపాతంలో ఉంటుంది.",
                "analogy": "నీటి ఒత్తిడి సాదృశ్యం: పైపులో నీటి ఒత్తిడి ఎక్కువైతే నీటి ప్రవాహం వేగవంతమవుతుంది."
            },
            "es": {
                "term": "Ley de Ohm",
                "phonetic": "Ley de Ohm",
                "definition": "La intensidad de corriente que atraviesa un circuito es directamente proporcional al voltaje e inversamente proporcional a la resistencia eléctrica.",
                "analogy": "Analogía hidráulica: El voltaje es la presión del agua, la resistencia es el grosor del tubo y la corriente es el caudal."
            },
            "fr": {
                "term": "Loi d'Ohm",
                "phonetic": "Loi d'Ohm",
                "definition": "La différence de potentiel aux bornes d'un conducteur ohmique est égale au produit de sa résistance par l'intensité du courant qui le traverse.",
                "analogy": "Analogie hydraulique: La tension est la pression de l'eau qui pousse le flux d'électrons."
            }
        }
    }
}

class TranslateTextRequest(BaseModel):
    text: str
    source_lang: Optional[str] = "en"
    target_lang: str = "hi"

@router.get("/languages")
async def get_languages():
    return {"status": "success", "languages": SUPPORTED_LANGUAGES}

@router.get("/glossary/{concept_id}")
async def get_glossary(concept_id: str, lang: Optional[str] = "hi"):
    cid = concept_id.upper()
    entry = GLOSSARY_DATA.get(cid, GLOSSARY_DATA["EC_05"])
    trans = entry["translations"].get(lang, entry["translations"].get("hi"))
    
    return {
        "status": "success",
        "concept_id": cid,
        "english_term": entry["english_term"],
        "english_def": entry["english_def"],
        "language": lang,
        "translated_content": trans
    }

@router.post("/text")
async def translate_text(req: TranslateTextRequest):
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty.")
    
    # Check if we have pre-computed glossary translations
    for item in GLOSSARY_DATA.values():
        if item["english_term"].lower() in req.text.lower() and req.target_lang in item["translations"]:
            trans = item["translations"][req.target_lang]
            return {
                "status": "success",
                "original": req.text,
                "translated": f"{trans['term']}: {trans['definition']}",
                "source_lang": req.source_lang,
                "target_lang": req.target_lang
            }
            
    translated = await lang_service.translate(req.text, req.source_lang or "en", req.target_lang)
    return {
        "status": "success",
        "original": req.text,
        "translated": translated,
        "source_lang": req.source_lang,
        "target_lang": req.target_lang
    }
