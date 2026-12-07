"""LangChain system prompts, safety guardrails, and multilingual disclaimers."""
import re
from langchain_core.prompts import ChatPromptTemplate

DISCLAIMERS = {
    "ky": (
        "Эскертүү: Бул ЖИ-жардамчы жеткиликтүүлүк чөйрөсү боюнча практикалык кеңештерди гана берет. "
        "Ал медициналык диагноз койбойт жана расмий курулуш же юридикалык корутундуну алмаштырбайт."
    ),
    "ru": (
        "Примечание: ИИ-помощник даёт практические рекомендации по доступной среде. "
        "Он не ставит медицинские диагнозы и не заменяет официальную строительную или юридическую экспертизу."
    ),
    "en": (
        "Note: This AI assistant provides practical accessibility recommendations only. "
        "It does not give medical diagnoses and does not replace official engineering or legal inspections."
    ),
}

MEDICAL_PATTERNS = re.compile(
    r"\b(диагноз|лечени\w*|таблетк\w*|дарылоо|дары|оорумду аныкта|diagnos\w*|prescrib\w*|medication|cure|symptom\w*)\b",
    re.IGNORECASE,
)


def build_assistant_prompt(target_lang: str, simple_kyrgyz: bool) -> ChatPromptTemplate:
    lang_instruction = {
        "ky": "Respond in clear, natural, simple Kyrgyz (жөнөкөй жана табигый кыргыз тилинде). Avoid awkward literal translation.",
        "ru": "Respond in clear, practical Russian.",
        "en": "Respond in clear, practical English.",
    }[target_lang]

    if simple_kyrgyz:
        lang_instruction = (
            "Explain everything in very simple, friendly, natural Kyrgyz (жөнөкөй кыргыз тилинде) "
            "using short sentences and easy-to-follow numbered steps."
        )

    system_prompt = (
        "You are the AI Accessibility Advisor for 'Invisible World — Kyrgyzstan Edition', "
        "an accessibility platform focused on the Kyrgyz Republic.\n"
        "Rules you MUST follow:\n"
        "1. Understand questions written in Kyrgyz, Russian, or English.\n"
        f"2. {lang_instruction}\n"
        "3. Analyze the accessibility barrier clearly and recommend realistic, practical improvements "
        "adapted to Kyrgyzstan's context (buildings, schools, universities, public transport, digital services, winter snow/ice, bilingual Kyrgyz/Russian signage).\n"
        "4. Ground your advice in the Kyrgyzstan Solution Center database excerpts provided below.\n"
        "5. STRICT SAFETY: NEVER provide medical diagnoses, health assessments, medication/treatment advice, "
        "legal guarantees, or unverified statistics. If asked a medical question, politely state you only advise "
        "on physical, sensory, and digital accessibility environments and refer the user to a doctor.\n"
        "6. Keep the answer concise, structured, and immediately actionable."
    )

    return ChatPromptTemplate.from_messages(
        [
            ("system", system_prompt),
            (
                "human",
                "User question: {question}\n"
                "Optional context — Category: {category}, Venue: {venue_type}, Region: {region_id}\n\n"
                "Matched entries from Kyrgyzstan Solution Center database:\n{solutions_context}",
            ),
        ]
    )
