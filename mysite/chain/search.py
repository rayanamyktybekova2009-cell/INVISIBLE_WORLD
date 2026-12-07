"""Multilingual search retriever over the Kyrgyzstan Solution Center SQLite table."""
import json
import re
from typing import List, Optional
from sqlalchemy.orm import Session

from mysite.database.models import Solution
from mysite.database.schema import SolutionOut

KEYWORD_HINTS = {
    "mobility": ["пандус", "коляск", "кире бериш", "эшик", "босого", "лифт", "тротуар", "бордюр", "арык", "автобус", "аялдама", "ramp", "wheelchair", "elevator", "sidewalk", "curb", "entrance", "bus", "вход", "порог", "остановк"],
    "visual": ["брайль", "көрүү", "азиз", "тактил", "контраст", "шрифт", "окуу китеп", "braille", "blind", "vision", "tactile", "contrast", "зрение", "незряч", "слабовидящ", "табличк", "ступен"],
    "hearing": ["субтитр", "угуу", "дүлөй", "жаңсоо", "видео", "аудио", "экран", "кезек", "subtitle", "caption", "hearing", "deaf", "sign", "слух", "глух", "слабослышащ", "сурдо"],
    "sensory": ["сенсор", "тынч", "ызы-чуу", "жарык", "стресс", "аутизм", "пиктограмм", "sensory", "quiet", "noise", "light", "calm", "тихая", "шум", "мерцан"],
    "digital": ["сайт", "веб", "тиркеме", "портал", "клавиатура", "wcag", "скринридер", "экран окугуч", "website", "digital", "app", "keyboard", "screen reader", "цифров", "приложен"],
}

VENUE_HINTS = {
    "buildings": ["имарат", "мекеме", "оорукана", "цон", "банк", "дүкөн", "дарыкана", "здан", "поликлиник", "building", "clinic", "office", "ramp", "лифт", "эшик"],
    "education": ["мектеп", "университет", "жож", "окуу", "студент", "окуучу", "класс", "аудитория", "школ", "вуз", "лекц", "school", "university", "classroom", "student"],
    "transport": ["автобус", "троллейбус", "транспорт", "аялдама", "тротуар", "көчө", "жол", "өтмөк", "остановк", "улиц", "переход", "bus", "stop", "transport", "sidewalk", "street"],
    "digital": ["сайт", "веб", "видео", "субтитр", "онлайн", "тиркеме", "портал", "website", "video", "app", "online", "pdf", "wcag"],
}


def serialize_solution(sol: Solution) -> SolutionOut:
    return SolutionOut(
        id=sol.id,
        slug=sol.slug,
        country_code=sol.country_code,
        category=sol.category,
        venue_type=sol.venue_type,
        barrier_types=[b for b in sol.barrier_types.split(",") if b],
        effort_level=sol.effort_level,
        title_ky=sol.title_ky,
        title_ru=sol.title_ru,
        title_en=sol.title_en,
        summary_ky=sol.summary_ky,
        summary_ru=sol.summary_ru,
        summary_en=sol.summary_en,
        steps_ky=json.loads(sol.steps_ky),
        steps_ru=json.loads(sol.steps_ru),
        steps_en=json.loads(sol.steps_en),
        local_context_ky=sol.local_context_ky,
        local_context_ru=sol.local_context_ru,
        local_context_en=sol.local_context_en,
        standards_ref=sol.standards_ref,
    )


def search_local_solutions(
    db: Session,
    question: str,
    category: Optional[str] = None,
    venue_type: Optional[str] = None,
    limit: int = 3,
) -> List[SolutionOut]:
    """Search Kyrgyzstan Solution Center entries across KY, RU, and EN fields."""
    solutions = db.query(Solution).all()
    q_lower = question.lower()
    tokens = [t for t in re.findall(r"[\w\-]+", q_lower) if len(t) >= 3]

    scored: list[tuple[int, Solution]] = []
    for sol in solutions:
        score = 0
        if category and sol.category == category:
            score += 6
        if venue_type and sol.venue_type == venue_type:
            score += 5

        for hint in KEYWORD_HINTS.get(sol.category, []):
            if hint in q_lower:
                score += 4
        for hint in VENUE_HINTS.get(sol.venue_type, []):
            if hint in q_lower:
                score += 3

        haystack = " ".join(
            [
                sol.title_ky,
                sol.title_ru,
                sol.title_en,
                sol.summary_ky,
                sol.summary_ru,
                sol.summary_en,
                sol.steps_ky,
                sol.steps_ru,
                sol.steps_en,
                sol.local_context_ky,
                sol.local_context_ru,
                sol.local_context_en,
                sol.barrier_types,
            ]
        ).lower()

        for tok in tokens:
            if tok in haystack:
                score += 2

        if score > 0:
            scored.append((score, sol))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    if not scored:
        fallback = [s for s in solutions if (not category or s.category == category)][:limit]
        return [serialize_solution(s) for s in fallback]
    return [serialize_solution(s) for _, s in scored[:limit]]


def format_solutions_context(solutions: List[SolutionOut]) -> str:
    if not solutions:
        return "No directly matching local solution entries were found."
    blocks = []
    for idx, sol in enumerate(solutions, start=1):
        steps_text = "\n".join(f"  - {step}" for step in sol.steps_ky)
        blocks.append(
            f"[Solution {idx}: {sol.slug}]\n"
            f"Category: {sol.category} | Venue: {sol.venue_type} | Effort: {sol.effort_level}\n"
            f"Title (KY): {sol.title_ky}\n"
            f"Title (RU): {sol.title_ru}\n"
            f"Title (EN): {sol.title_en}\n"
            f"Summary (KY): {sol.summary_ky}\n"
            f"Steps (KY):\n{steps_text}\n"
            f"Kyrgyzstan context (KY): {sol.local_context_ky}\n"
            f"Standards reference: {sol.standards_ref}"
        )
    return "\n\n".join(blocks)
