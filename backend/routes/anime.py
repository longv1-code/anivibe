'''
Department of the application
Everything anime search related
'''

from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from services import anilist, gemini, reranker
import os
from pydantic import BaseModel

class SearchRequest(BaseModel):
    prompt: str

class FilterRequest(BaseModel):
    filters: dict

router = APIRouter() # creates APIRouter instance

@router.post("/anime/search") # POST to send data to server, cleaner URLs, semantically correct 
async def search_anime(request: SearchRequest):
    try:
        try:
            params = await gemini.extract_search_params(request.prompt) # calls gemini, returns Python dict
            themes = params.pop("themes", None)
            vibes = params.pop("vibes", None)
            intent = params.pop("intent", None)
        except Exception as e:
            # fallback: if Gemini isn't configured or returns invalid JSON, treat prompt as direct query
            print("Gemini extractor failed, falling back to raw query:", e)
            params = {"query": request.prompt}
            themes = vibes = intent = None
        # sanitize and map extractor params to allowed AniList service args
        allowed = {"query", "genres", "min_score", "max_score", "type", "status", "min_episodes", "max_episodes", "sort", "page", "perPage", "target_count"}
        key_map = {"order_by": "sort", "search": "query"}
        clean_params = {}
        for k, v in params.items():
            mapped = key_map.get(k, k)
            if mapped in allowed and v is not None:
                clean_params[mapped] = v

        # anilist.search_anime returns shaped AniList-like media dicts
        results = await anilist.search_anime(**clean_params)
        try:
            results = await reranker.rerank(results, intent, themes, vibes)
        except Exception as e:
            print("Reranker failed, using original order:", e)
        return {"results": results, "params": clean_params}
    except Exception as e:
        print("ERROR:", e)
        raise HTTPException(status_code=500, detail=str(e))
    