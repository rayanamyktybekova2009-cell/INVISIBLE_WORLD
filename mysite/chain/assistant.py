"""LangChain + Gemini AI Assistant orchestrator."""
from typing import List
from sqlalchemy.orm import Session

from config import settings
from mysite.chain.prompts import DISCLAIMERS, MEDICAL_PATTERNS, build_assistant_prompt
from mysite.chain.search import format_solutions_context, search_local_solutions
from mysite.database.schema import AssistantRequestIn, AssistantResponseOut, SolutionOut


def _build_local_fallback_answer(
    solutions: List[SolutionOut], target_lang: str, is_medical: bool
) -> str:
    if is_medical:
        if target_lang == "ky":
            return (
                "Мен медициналык диагноз койбойм жана дарылоо сунуштабайм — мындай суроолор боюнча "
                "дарыгерге кайрылыңыз.\n\n"
                "Бирок сизге имараттардагы, транспорттогу, билим берүүдөгү же сайттардагы "
                "жеткиликтүүлүк тоскоолдуктарын чечүү боюнча практикалык кеңеш бере алам."
            )
        if target_lang == "ru":
            return (
                "Я не ставлю медицинские диагнозы и не назначаю лечение — по вопросам здоровья "
                "обратитесь к квалифицированному врачу.\n\n"
                "Я могу помочь разобрать барьеры доступной среды (здания, транспорт, учёба, сайты) "
                "и подобрать практические улучшения для Кыргызстана."
            )
        return (
            "I cannot provide medical diagnoses or treatment advice—please consult a qualified healthcare professional.\n\n"
            "I can help analyze physical, sensory, or digital accessibility barriers and recommend practical improvements for Kyrgyzstan."
        )

    lines: list[str] = []
    if target_lang == "ky":
        lines.append("Кыргызстан Чечимдер Борборунун базасы боюнча практикалык сунуштар:")
        for idx, sol in enumerate(solutions, start=1):
            lines.append(f"\n{idx}. {sol.title_ky}")
            lines.append(sol.summary_ky)
            for step in sol.steps_ky[:3]:
                lines.append(f"• {step}")
            if sol.local_context_ky:
                lines.append(f"Жергиликтүү кеңеш: {sol.local_context_ky}")
        lines.append(
            "\n(Толук Gemini + LangChain талдоосун иштетүү үчүн `.env` файлына `GEMINI_API_KEY` кошуңуз.)"
        )
    elif target_lang == "ru":
        lines.append("Практические рекомендации из базы Центра решений Кыргызстана:")
        for idx, sol in enumerate(solutions, start=1):
            lines.append(f"\n{idx}. {sol.title_ru}")
            lines.append(sol.summary_ru)
            for step in sol.steps_ru[:3]:
                lines.append(f"• {step}")
            if sol.local_context_ru:
                lines.append(f"Контекст для КР: {sol.local_context_ru}")
        lines.append(
            "\n(Чтобы включить полный анализ через LangChain + Gemini, добавьте `GEMINI_API_KEY` в файл `.env`.)"
        )
    else:
        lines.append("Practical recommendations from the Kyrgyzstan Solution Center database:")
        for idx, sol in enumerate(solutions, start=1):
            lines.append(f"\n{idx}. {sol.title_en}")
            lines.append(sol.summary_en)
            for step in sol.steps_en[:3]:
                lines.append(f"• {step}")
            if sol.local_context_en:
                lines.append(f"Kyrgyzstan context: {sol.local_context_en}")
        lines.append(
            "\n(Add `GEMINI_API_KEY` to `.env` to enable full LangChain + Gemini reasoning.)"
        )
    return "\n".join(lines)


def ask_accessibility_assistant(db: Session, req: AssistantRequestIn) -> AssistantResponseOut:
    target_lang = "ky" if req.simple_kyrgyz else req.language
    matched_solutions = search_local_solutions(
        db=db,
        question=req.question,
        category=req.category,
        venue_type=req.venue_type,
        limit=3,
    )
    is_medical = bool(MEDICAL_PATTERNS.search(req.question))

    if settings.GEMINI_API_KEY:
        try:
            from langchain_core.output_parsers import StrOutputParser
            from langchain_google_genai import ChatGoogleGenerativeAI

            prompt = build_assistant_prompt(target_lang=target_lang, simple_kyrgyz=req.simple_kyrgyz)
            llm = ChatGoogleGenerativeAI(
                model=settings.GEMINI_MODEL,
                google_api_key=settings.GEMINI_API_KEY,
                temperature=0.3,
            )
            chain = prompt | llm | StrOutputParser()
            answer = chain.invoke(
                {
                    "question": req.question,
                    "category": req.category or "not specified",
                    "venue_type": req.venue_type or "not specified",
                    "region_id": req.region_id or "Kyrgyzstan (general)",
                    "solutions_context": format_solutions_context(matched_solutions),
                }
            )
            return AssistantResponseOut(
                answer=answer.strip(),
                mode="gemini_langchain",
                model=settings.GEMINI_MODEL,
                language=target_lang,
                matched_solutions=matched_solutions,
                disclaimer=DISCLAIMERS[target_lang],
            )
        except Exception:
            pass

    fallback_answer = _build_local_fallback_answer(matched_solutions, target_lang, is_medical)
    return AssistantResponseOut(
        answer=fallback_answer,
        mode="local_knowledge_base",
        model="kyrgyzstan-solution-center-db",
        language=target_lang,
        matched_solutions=matched_solutions,
        disclaimer=DISCLAIMERS[target_lang],
    )
