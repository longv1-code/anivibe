import os
import json
from google import genai
from fastapi import HTTPException

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

def _resolve_title(title):
    if isinstance(title, str):
        return title
    if isinstance(title, dict):
        return title.get("english") or title.get("romaji") or "N/A"
    return "N/A"

async def rerank(results, intent, themes, vibes):
    truncated = [
        {
            "id": anime["id"],
            "title" : _resolve_title(anime.get("title")),
            "score": anime["averageScore"] / 10 if anime["averageScore"] is not None else "N/A",
            "synopsis" : anime["synopsis"][:300] if anime["synopsis"] else "N/A"
        }
        for anime in results
    ]

    response = await client.aio.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents=f"""
        Intent: {intent}
        Themes: {themes}
        Vibes: {vibes}
        Anime List: {json.dumps(truncated)}
        """,
        config={
            "system_instruction": 
            """
            You are a semantic anime re-ranker. Given a user's intent, themes, vibes and a list of anime, score each anime from 0-10 based on how well it matches the user's intent.

            Consider:
            - How closely the synopsis matches the intent and themes
            - Whether the vibe and tone matches
            - MAL score as a tiebreaker only

            Return ONLY a raw JSON array sorted by score descending:
            [
            {"id": 12345, "score": 9.2},
            {"id": 67890, "score": 8.1}
            ]

            Do NOT include markdown, backticks, or explanation. Return raw JSON only.
            """
        }
    )
    result = response.text.strip()
    if result.startswith("```"):
        result = result.split("```")[1]
        if result.startswith("json"):
            result = result[4:]
    try:
        scored_list = json.loads(result)
        results_map = {anime["id"]: anime for anime in results}
        reranked = [
            results_map[item["id"]]
            for item in scored_list
            if item["id"] in results_map
        ]
        return reranked
    except Exception as e:
        print("ERROR:", str(e))
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))