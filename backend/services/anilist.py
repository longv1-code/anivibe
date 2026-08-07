'''
AniList API logic
'''

import httpx
import re

ANILIST_BASE_URL = "https://graphql.anilist.co"

RESULTS_PER_PAGE = 30
MAX_PAGES_TO_FETCH = 4  # hard ceiling so a strict filter can't loop forever

SEARCH_QUERY = """
query (
    $page: Int,
    $perPage: Int,
    $search: String,
    $genres: [String],
    $episodes_greater: Int,
    $episodes_lesser: Int,
    $averageScore_greater: Int,
    $averageScore_lesser: Int,
    $format: MediaFormat,
    $status: MediaStatus,
    $sort: [MediaSort]
) {
    Page(page: $page, perPage: $perPage) {
        pageInfo {
            hasNextPage
        }
        media(
            search: $search,
            genre_in: $genres,
            episodes_greater: $episodes_greater,
            averageScore_greater: $averageScore_greater,
            averageScore_lesser: $averageScore_lesser,
            episodes_lesser: $episodes_lesser,
            format: $format,
            status: $status,
            sort: $sort,
            type: ANIME
        ) {
            id
            idMal
            title {
                romaji
                english
            }
            averageScore
            siteUrl
            format
            episodes
            status
            genres
            coverImage {
                large
            }
            description
            studios(isMain: true) {
                nodes {
                    name
                }
            }
        }
    }
}
"""


def _clean_synopsis(raw_description: str) -> str:
    if not raw_description:
        return "N/A"
    return re.sub(r"<[^>]+>", "", raw_description).strip()


def _shape_anime(anime: dict) -> dict:
    mal_id = anime.get("idMal")
    anilist_id = anime.get("id")
    return {
        "id": anilist_id,
        "idMal": mal_id,
        # prefer a proper MAL link when we have idMal, otherwise fall back to AniList siteUrl
        "mal_url": (f"https://myanimelist.net/anime/{mal_id}" if mal_id else anime.get("siteUrl")),
        "anilist_url": anime.get("siteUrl"),
        "title": anime["title"],
        "averageScore": anime.get("averageScore"),
        "type": anime.get("format"),
        "episodes": anime.get("episodes"),
        "status": anime.get("status"),
        "genres": anime.get("genres"),
        "coverImage": anime.get("coverImage"),
        "description": anime.get("description"),
        "synopsis": _clean_synopsis(anime.get("description")),
        "studios": [s["name"] for s in anime.get("studios", {}).get("nodes", [])]
    }

async def search_anime(
    query: str = None,
    genres: list = None,
    min_score: float = None,
    max_score: float = None,
    type: str = None,
    status: str = None,
    min_episodes: int = None,
    max_episodes: int = None,
    sort: str = "POPULARITY_DESC",
    target_count: int = RESULTS_PER_PAGE,
):
    variables = {"perPage": RESULTS_PER_PAGE, "sort": [sort]}

    if query:
        variables["search"] = query
    if genres:
        variables["genres"] = [g.title() for g in genres]
    if type:
        variables["format"] = type.upper()
    if status:
        variables["status"] = status.upper()

    # server-side episode filtering supported via AniList; map min/max episodes
    if min_episodes is not None:
        variables["episodes_greater"] = min_episodes
    if max_episodes is not None:
        variables["episodes_lesser"] = max_episodes

    # map score filters to AniList server-side filters
    if min_score is not None:
        # AniList averageScore is 0-100 ints
        variables["averageScore_greater"] = int(min_score * 10) if isinstance(min_score, float) else int(min_score)
    if max_score is not None:
        variables["averageScore_lesser"] = int(max_score * 10) if isinstance(max_score, float) else int(max_score)

    matched_results = []
    page = 1

    try:
        async with httpx.AsyncClient() as client:
            while True:
                variables["page"] = page
                response = await client.post(
                    ANILIST_BASE_URL,
                    json={"query": SEARCH_QUERY, "variables": variables}
                )
                response.raise_for_status()
                data = response.json()

                page_data = data["data"]["Page"]
                shaped = [_shape_anime(anime) for anime in page_data["media"]]

                matched_results.extend(shaped)

                enough_results = len(matched_results) >= target_count
                more_pages_exist = page_data["pageInfo"]["hasNextPage"]
                hit_page_ceiling = page >= MAX_PAGES_TO_FETCH

                if enough_results or not more_pages_exist or hit_page_ceiling:
                    break

                page += 1

            return matched_results[:target_count]

    except httpx.RequestError:
        raise Exception("Could not connect to AniList API")
    except httpx.HTTPStatusError:
        raise Exception("AniList API returned an error")