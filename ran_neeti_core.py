"""Core lookup, prompt construction, Gemini API integration, and report utilities for RAN-NEETI."""

from __future__ import annotations

import html
import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
SUPPORTED_GEMINI_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-flash-lite-latest",
    "gemini-3.8-flash",
]
DEPRECATED_GEMINI_MODELS = {"gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash", "gemini-flash-latest"}

SPORTS: dict[str, str] = {
    "Football / Soccer": "⚽",
    "Cricket": "🏏",
    "Basketball": "🏀",
    "Tennis": "🎾",
    "Badminton": "🏸",
    "Baseball": "⚾",
    "American Football": "🏈",
    "Rugby Union": "🏉",
    "Rugby Sevens": "🏉",
    "Ice Hockey": "🏒",
    "Field Hockey": "🏑",
    "Volleyball": "🏐",
    "Beach Volleyball": "🏐",
    "Handball": "🤾",
    "Kabaddi": "🤼",
    "Table Tennis": "🏓",
    "Squash": "🎾",
    "Pickleball": "🏓",
    "Golf": "⛳",
    "Boxing": "🥊",
    "MMA / UFC": "🥊",
    "Wrestling": "🤼",
    "Judo": "🥋",
    "Karate": "🥋",
    "Taekwondo": "🥋",
    "Fencing": "🤺",
    "Motorsport / F1": "🏎️",
    "MotoGP": "🏍️",
    "Cycling": "🚴",
    "Athletics / Track & Field": "🏃",
    "Marathon": "🏃",
    "Swimming": "🏊",
    "Diving": "🤿",
    "Gymnastics": "🤸",
    "Weightlifting": "🏋️",
    "Powerlifting": "🏋️",
    "Archery": "🏹",
    "Shooting": "🎯",
    "Rowing": "🚣",
    "Canoe / Kayak": "🛶",
    "Sailing": "⛵",
    "Surfing": "🏄",
    "Skateboarding": "🛹",
    "Snowboarding": "🏂",
    "Skiing": "⛷️",
    "Figure Skating": "⛸️",
    "Badminton Doubles": "🏸",
    "Chess": "♟️",
    "Esports": "🎮",
    "Dota 2": "🎮",
    "League of Legends": "🎮",
    "Counter-Strike": "🎯",
    "Valorant": "🎮",
    "Rocket League": "🚗",
    "Overwatch": "🎮",
    "Water Polo": "🤽",
    "Lacrosse": "🥍",
    "Netball": "🏐",
    "Softball": "🥎",
    "Bowling": "🎳",
    "Darts": "🎯",
    "Snooker": "🎱",
    "Billiards": "🎱",
    "Polo": "🐎",
    "Equestrian": "🐎",
    "Triathlon": "🏊",
    "Duathlon": "🚴",
    "Strongman": "🏋️",
    "CrossFit": "💪",
    "Floorball": "🏑",
    "Sepak Takraw": "⚽",
    "Kho Kho": "🏃",
    "Ultimate Frisbee": "🥏",
    "Competitive Dance": "💃",
    "Futsal": "⚽",
    "Beach Soccer": "⚽",
    "Indoor Cricket": "🏏",
    "Street Basketball": "🏀",
}

DRAW_CAPABLE_SPORTS = {
    "Football / Soccer",
    "Rugby Union",
    "Handball",
    "Chess",
    "Boxing",
    "Futsal",
    "Water Polo",
    "Field Hockey",
    "Kabaddi",
}

FICTION_TYPES = [
    "Anime / manga fight",
    "Anime sports match",
    "Video game fighters",
    "Comics / fictional characters",
    "Any fictional matchup",
]

BATTLE_RULES = [
    "Standard abilities; no prep time",
    "Both at strongest canon version",
    "Specific arc / version",
    "Tournament rules",
    "Anime sports rules",
    "Custom rules below",
]

SPORTS_PRESETS = [
    {
        "label": "⚽ Arsenal vs Liverpool",
        "sport": "Football / Soccer",
        "fmt": "League / tournament",
        "venue": "Home advantage matters",
        "a": "Arsenal",
        "b": "Liverpool",
        "context": "Premier League tactical matchup",
        "extras": "Focus on pressing traps, transition defence, and set-piece threats.",
    },
    {
        "label": "🏏 India vs Australia (T20)",
        "sport": "Cricket",
        "fmt": "T20",
        "venue": "Neutral venue",
        "a": "India national cricket team",
        "b": "Australia national cricket team",
        "context": "ICC T20 international clash",
        "extras": "Focus on powerplay batting, death bowling, and middle-overs spin.",
    },
    {
        "label": "🎾 Alcaraz vs Sinner",
        "sport": "Tennis",
        "fmt": "Best-of series",
        "venue": "Outdoor",
        "a": "Carlos Alcaraz",
        "b": "Jannik Sinner",
        "context": "ATP Grand Slam / Masters hard-court matchup",
        "extras": "Compare first-serve hold rate, baseline depth, and drop-shot disruption.",
    },
    {
        "label": "🏀 Celtics vs Nuggets",
        "sport": "Basketball",
        "fmt": "League / tournament",
        "venue": "Home advantage matters",
        "a": "Boston Celtics",
        "b": "Denver Nuggets",
        "context": "NBA matchup",
        "extras": "Evaluate 5-out spacing vs two-man interior pick-and-roll.",
    },
]

FICTION_PRESETS = [
    {
        "label": "🥷 Naruto vs Sasuke",
        "typ": "Anime / manga fight",
        "universe": "Naruto",
        "a": "Naruto Uzumaki",
        "b": "Sasuke Uchiha",
        "versions": "Six Paths Sage Mode Naruto vs Rinnegan Sasuke (Final Valley)",
        "rules": "Both at strongest canon version",
        "extra": "Neutral arena, no outside interference, standard canon chakra limits.",
    },
    {
        "label": "⚡ Gojo vs Sukuna",
        "typ": "Anime / manga fight",
        "universe": "Jujutsu Kaisen",
        "a": "Satoru Gojo",
        "b": "Ryomen Sukuna",
        "versions": "Shinjuku Showdown arc versions",
        "rules": "Specific arc / version",
        "extra": "Compare Domain Expansion clashes, Limitless bypass conditions, and Reverse Cursed Technique stamina.",
    },
    {
        "label": "🏐 Karasuno vs Nekoma",
        "typ": "Anime sports match",
        "universe": "Haikyuu!!",
        "a": "Karasuno High",
        "b": "Nekoma High",
        "versions": "Spring Nationals 3-set match",
        "rules": "Anime sports rules",
        "extra": "Analyse freak quick attack vs floor defence and setter mind games.",
    },
    {
        "label": "🥊 Jin Kazama vs Kazuya",
        "typ": "Video game fighters",
        "universe": "Tekken",
        "a": "Jin Kazama",
        "b": "Kazuya Mishima",
        "versions": "Tekken 8 canon showdown",
        "rules": "Tournament rules",
        "extra": "Compare Mishima style electrics, Devil Gene transformations, and defensive punishers.",
    },
]


def _clean_secret(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    if len(text) >= 2 and ((text[0] == '"' and text[-1] == '"') or (text[0] == "'" and text[-1] == "'")):
        text = text[1:-1].strip()
    return text


def resolve_gemini_config(
    secrets_obj: Any = None,
    session_key: str = "",
    session_model: str = "",
) -> dict[str, Any]:
    """Resolve Gemini API key and model cleanly from session, Streamlit secrets, or environment."""
    key_source = "Not configured"
    api_key = _clean_secret(session_key)
    if api_key:
        key_source = "Session override"

    if not api_key and secrets_obj is not None:
        try:
            sec_val = secrets_obj.get("GEMINI_API_KEY", "")
            api_key = _clean_secret(sec_val)
            if api_key:
                key_source = "Streamlit Secrets"
        except Exception:
            pass

    if not api_key:
        env_val = _clean_secret(os.getenv("GEMINI_API_KEY", ""))
        if env_val:
            api_key = env_val
            key_source = "Environment variable"

    raw_model = _clean_secret(session_model)
    if not raw_model and secrets_obj is not None:
        try:
            raw_model = _clean_secret(secrets_obj.get("GEMINI_MODEL", ""))
        except Exception:
            raw_model = ""
    if not raw_model:
        raw_model = _clean_secret(os.getenv("GEMINI_MODEL", ""))

    warning = ""
    if not raw_model:
        model = DEFAULT_GEMINI_MODEL
    elif raw_model in DEPRECATED_GEMINI_MODELS:
        warning = (
            f"Configured model '{raw_model}' is deprecated for newer keys; "
            f"automatically switched to '{DEFAULT_GEMINI_MODEL}'."
        )
        model = DEFAULT_GEMINI_MODEL
    else:
        model = raw_model

    return {
        "api_key": api_key,
        "key_source": key_source,
        "model": model,
        "warning": warning,
    }


def _generation_config(model: str, max_tokens: int, temperature: float | None = None) -> dict[str, Any]:
    cfg: dict[str, Any] = {"maxOutputTokens": max_tokens}
    if temperature is not None and "flash-lite" not in model.lower():
        cfg["temperature"] = temperature
    return cfg


def _extract_gemini_error(resp: requests.Response) -> str:
    try:
        payload = resp.json()
        msg = payload.get("error", {}).get("message")
        if msg:
            return str(msg)
    except Exception:
        pass
    return resp.text[:240].strip() or f"HTTP {resp.status_code}"


def test_gemini_connection(
    api_key: str,
    model: str = DEFAULT_GEMINI_MODEL,
    use_grounding: bool = True,
) -> dict[str, Any]:
    """Run a lightweight Gemini API ping to verify key validity, model access, and grounding."""
    clean_key = _clean_secret(api_key)
    if not clean_key:
        return {
            "ok": False,
            "status_code": 0,
            "model": model,
            "grounding_ok": False,
            "message": "No GEMINI_API_KEY found.",
            "detail": "Add GEMINI_API_KEY in Streamlit Secrets, .env, or the sidebar override field.",
        }

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    headers = {"Content-Type": "application/json", "x-goog-api-key": clean_key}
    base_body: dict[str, Any] = {
        "contents": [{"role": "user", "parts": [{"text": "Reply with exactly: CONNECTION_OK"}]}],
        "generationConfig": _generation_config(model, max_tokens=24),
    }
    if use_grounding:
        base_body["tools"] = [{"google_search": {}}]

    try:
        resp = requests.post(url, headers=headers, json=base_body, timeout=30)
        if resp.ok:
            return {
                "ok": True,
                "status_code": resp.status_code,
                "model": model,
                "grounding_ok": use_grounding,
                "message": f"Connected to {model}" + (" (Search grounding enabled)" if use_grounding else ""),
                "detail": "API key authenticated and model responded normally.",
            }

        err_msg = _extract_gemini_error(resp)
        # If grounding failed with 400/403/429 (e.g. free-tier search quota), verify base key+model works.
        if use_grounding and resp.status_code in (400, 403, 429):
            no_tool_body = {k: v for k, v in base_body.items() if k != "tools"}
            retry = requests.post(url, headers=headers, json=no_tool_body, timeout=30)
            if retry.ok:
                return {
                    "ok": True,
                    "status_code": retry.status_code,
                    "model": model,
                    "grounding_ok": False,
                    "message": f"Connected to {model} (Standard mode; Search grounding unavailable)",
                    "detail": (
                        f"API key works! Google Search grounding returned HTTP {resp.status_code} ({err_msg[:120]}), "
                        "so reports will automatically run using Gemini's standard mode."
                    ),
                }

        hint = "Check your Gemini API key, model access, and quota in Google AI Studio."
        if resp.status_code in (400, 401, 403):
            hint = "Verify GEMINI_API_KEY has no extra spaces/newlines and is active in Google AI Studio."
        elif resp.status_code == 404:
            hint = f"Model '{model}' is unavailable for this key. Switch to '{DEFAULT_GEMINI_MODEL}'."
        elif resp.status_code == 429:
            hint = "Rate limit or quota exceeded for this API key. Wait briefly or check AI Studio quota."

        return {
            "ok": False,
            "status_code": resp.status_code,
            "model": model,
            "grounding_ok": False,
            "message": f"Gemini check failed (HTTP {resp.status_code})",
            "detail": f"{err_msg} — {hint}",
        }
    except Exception as exc:
        return {
            "ok": False,
            "status_code": 0,
            "model": model,
            "grounding_ok": False,
            "message": f"Network error: {type(exc).__name__}",
            "detail": str(exc),
        }


def _clean_anilist_desc(text: str) -> str:
    cleaned = re.sub(r"~!(.*?)!~", "", text or "", flags=re.DOTALL)
    cleaned = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", cleaned)
    cleaned = cleaned.replace("__", "").replace("**", "")
    return re.sub(r"\s+", " ", cleaned).strip()


def anilist_search(name: str, limit: int = 5) -> list[dict[str, str]]:
    """Query AniList public GraphQL API for anime/manga character portraits, series banners, and bios."""
    query_name = (name or "").strip()
    if not query_name:
        return []
    gql = (
        "query($search: String, $perPage: Int) {"
        "  Page(perPage: $perPage) {"
        "    characters(search: $search, sort: FAVOURITES_DESC) {"
        "      name { full alternative }"
        "      image { large medium }"
        "      siteUrl"
        "      description(asHtml: false)"
        "      media(perPage: 2, sort: POPULARITY_DESC) {"
        "        nodes { title { english romaji } bannerImage coverImage { extraLarge } siteUrl }"
        "      }"
        "    }"
        "  }"
        "}"
    )
    try:
        resp = requests.post(
            "https://graphql.anilist.co",
            json={"query": gql, "variables": {"search": query_name, "perPage": limit}},
            timeout=(4, 8),
            headers={"User-Agent": "RAN-NEETI/2.0 (educational project)"},
        )
        if not resp.ok:
            return []
        chars = resp.json().get("data", {}).get("Page", {}).get("characters", []) or []
        results: list[dict[str, str]] = []
        for ch in chars:
            name_obj = ch.get("name") or {}
            full_name = name_obj.get("full") or query_name
            alts = [a for a in (name_obj.get("alternative") or []) if a]
            img_obj = ch.get("image") or {}
            img_url = img_obj.get("large") or img_obj.get("medium") or ""
            media_nodes = (ch.get("media") or {}).get("nodes") or []
            series_title = ""
            banner_image = ""
            cover_image = ""
            if media_nodes:
                m0 = media_nodes[0] or {}
                t_obj = m0.get("title") or {}
                series_title = t_obj.get("english") or t_obj.get("romaji") or ""
                banner_image = m0.get("bannerImage") or ""
                cover_image = (m0.get("coverImage") or {}).get("extraLarge") or ""
            subtitle = f"AniList · {series_title}" if series_title else "AniList Character"
            if alts:
                subtitle = f"AniList · AKA {', '.join(alts[:2])}"
            results.append(
                {
                    "source": "AniList",
                    "title": full_name,
                    "subtitle": subtitle,
                    "image_url": img_url,
                    "url": ch.get("siteUrl") or "",
                    "description": _clean_anilist_desc(ch.get("description") or ""),
                    "series_title": series_title,
                    "banner_image": banner_image or cover_image,
                }
            )
        return results
    except Exception:
        return []


def anime_search(name: str, limit: int = 5) -> list[dict[str, str]]:
    """Query AniList first (fast/reliable) with Jikan v4 fallback for anime character records."""
    query = (name or "").strip()
    if not query:
        return []

    results = anilist_search(query, limit=limit)
    if results:
        return results[:limit]

    seen_titles = {r["title"].casefold() for r in results}
    try:
        resp = requests.get(
            "https://api.jikan.moe/v4/characters",
            params={"q": query, "limit": limit, "order_by": "favorites", "sort": "desc"},
            timeout=(3.5, 6),
            headers={"User-Agent": "RAN-NEETI/2.0 (educational project)"},
        )
        if resp.ok:
            items = resp.json().get("data", [])
            for ch in items:
                title = ch.get("name") or query
                if title.casefold() in seen_titles:
                    continue
                imgs = ch.get("images", {}).get("jpg", {})
                img_url = imgs.get("image_url") or imgs.get("small_image_url") or ""
                nicknames = ch.get("nicknames") or []
                subtitle = "Jikan Anime Character"
                if nicknames:
                    subtitle = f"Jikan · AKA {', '.join(nicknames[:2])}"
                results.append(
                    {
                        "source": "Jikan",
                        "title": title,
                        "subtitle": subtitle,
                        "image_url": img_url,
                        "url": ch.get("url") or "",
                        "description": (ch.get("about") or "").strip(),
                    }
                )
                seen_titles.add(title.casefold())
                if len(results) >= limit:
                    break
    except Exception:
        pass
    return results


def _wiki_raw_search(query: str, limit: int = 5) -> list[dict[str, str]]:
    try:
        resp = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "generator": "search",
                "gsrsearch": query,
                "gsrlimit": limit,
                "gsrnamespace": 0,
                "prop": "pageimages|extracts|info",
                "pithumbsize": 600,
                "exintro": 1,
                "explaintext": 1,
                "inprop": "url",
                "format": "json",
            },
            timeout=9,
            headers={"User-Agent": "RAN-NEETI/2.0 (educational project)"},
        )
        if not resp.ok:
            return []
        pages = resp.json().get("query", {}).get("pages", {})
        ordered = sorted(pages.values(), key=lambda p: p.get("index", 999))
        results: list[dict[str, str]] = []
        for p in ordered:
            results.append(
                {
                    "source": "Wikipedia",
                    "title": p.get("title") or query,
                    "subtitle": "Wikipedia / MediaWiki",
                    "image_url": p.get("thumbnail", {}).get("source") or "",
                    "url": p.get("fullurl") or "",
                    "description": (p.get("extract") or "").strip(),
                }
            )
        return results
    except Exception:
        return []


def wiki_search(name: str, sport_hint: str = "", limit: int = 5) -> list[dict[str, str]]:
    """Query Wikipedia with optional sport disambiguation and deduplicated candidates."""
    query = (name or "").strip()
    if not query:
        return []

    combined: list[dict[str, str]] = []
    seen_urls: set[str] = set()

    primary_sport = sport_hint.split("/")[0].strip() if sport_hint else ""
    queries: list[str] = []
    if primary_sport and primary_sport.casefold() not in query.casefold():
        queries.append(f"{query} {primary_sport}")
    queries.append(query)

    for q in queries:
        for item in _wiki_raw_search(q, limit=limit):
            key = item.get("url") or item.get("title")
            if key and key not in seen_urls:
                seen_urls.add(key)
                combined.append(item)
            if len(combined) >= limit:
                return combined
    return combined


def resolve_entity_candidates(
    name: str,
    mode: str,
    sport_hint: str = "",
    limit: int = 5,
) -> list[dict[str, str]]:
    """Return candidate entity records for user verification and portrait display."""
    clean = (name or "").strip()
    if not clean:
        return []

    if mode == "fiction":
        jikan_hits = anime_search(clean, limit=limit)
        if len(jikan_hits) >= 3:
            return jikan_hits[:limit]
        wiki_hits = wiki_search(clean, limit=limit)
        seen = {c.get("title", "").casefold() for c in jikan_hits}
        merged = list(jikan_hits)
        for item in wiki_hits:
            if item.get("title", "").casefold() not in seen:
                merged.append(item)
                seen.add(item.get("title", "").casefold())
            if len(merged) >= limit:
                break
        return merged

    return wiki_search(clean, sport_hint=sport_hint, limit=limit)


FANDOM_HOST_MAP: dict[str, str] = {
    "one piece": "onepiece.fandom.com",
    "naruto": "naruto.fandom.com",
    "boruto": "naruto.fandom.com",
    "jujutsu kaisen": "jujutsu-kaisen.fandom.com",
    "dragon ball": "dragonball.fandom.com",
    "bleach": "bleach.fandom.com",
    "demon slayer": "kimetsu-no-yaiba.fandom.com",
    "kimetsu no yaiba": "kimetsu-no-yaiba.fandom.com",
    "attack on titan": "attackontitan.fandom.com",
    "my hero academia": "myheroacademia.fandom.com",
    "haikyuu": "haikyuu.fandom.com",
    "haikyu": "haikyuu.fandom.com",
    "hunter x hunter": "hunterxhunter.fandom.com",
    "chainsaw man": "chainsaw-man.fandom.com",
    "solo leveling": "solo-leveling.fandom.com",
    "tekken": "tekken.fandom.com",
    "street fighter": "streetfighter.fandom.com",
    "mortal kombat": "mortalkombat.fandom.com",
    "blue lock": "bluelock.fandom.com",
    "kuroko": "kurokonobasuke.fandom.com",
    "black clover": "blackclover.fandom.com",
    "fairy tail": "fairytail.fandom.com",
    "fullmetal alchemist": "fma.fandom.com",
    "tokyo ghoul": "tokyoghoul.fandom.com",
    "marvel": "marvel.fandom.com",
    "dc": "dc.fandom.com",
}


def _resolve_fandom_hosts(series_name: str) -> list[str]:
    clean = (series_name or "").strip().lower()
    if not clean:
        return []
    hosts: list[str] = []
    for key, host in FANDOM_HOST_MAP.items():
        if key in clean or clean in key:
            if host not in hosts:
                hosts.append(host)
    if not hosts:
        slug = re.sub(r"[^a-z0-9]+", "", clean)
        if len(slug) >= 3:
            hosts.append(f"{slug}.fandom.com")
        hyphen = re.sub(r"[^a-z0-9]+", "-", clean).strip("-")
        if len(hyphen) >= 3 and f"{hyphen}.fandom.com" not in hosts:
            hosts.append(f"{hyphen}.fandom.com")
    return hosts


def search_fandom_move_image(series_name: str, move_query: str) -> dict[str, str] | None:
    """Query Fandom MediaWiki API for an anime/game move or technique image."""
    q = (move_query or "").strip()
    if not q:
        return None
    for host in _resolve_fandom_hosts(series_name)[:2]:
        try:
            resp = requests.get(
                f"https://{host}/api.php",
                params={
                    "action": "query",
                    "generator": "search",
                    "gsrsearch": q,
                    "gsrlimit": 4,
                    "prop": "pageimages|info",
                    "pithumbsize": 640,
                    "inprop": "url",
                    "format": "json",
                },
                timeout=(3, 6),
                headers={"User-Agent": "RAN-NEETI/2.0 (educational project)"},
            )
            if not resp.ok:
                continue
            pages = resp.json().get("query", {}).get("pages", {})
            for p in sorted(pages.values(), key=lambda x: x.get("index", 999)):
                thumb = (p.get("thumbnail") or {}).get("source") or ""
                if not thumb:
                    continue
                low = thumb.lower()
                if any(bad in low for bad in ("site-logo", "wordmark", "placeholder", ".svg")):
                    continue
                return {
                    "image_url": thumb,
                    "title": p.get("title") or q,
                    "source_url": p.get("fullurl") or f"https://{host}",
                    "source_label": host,
                }
        except Exception:
            continue
    return None


def search_commons_action_image(query: str, sport_hint: str = "") -> dict[str, str] | None:
    """Query Wikimedia Commons for real-world sports action photos matching a move or tactic."""
    primary_sport = sport_hint.split("/")[0].strip() if sport_hint else ""
    candidates_q = []
    if query:
        candidates_q.append(f"{primary_sport} {query}".strip() if primary_sport else query)
    if primary_sport:
        candidates_q.append(f"{primary_sport} match action")

    for q in candidates_q:
        try:
            resp = requests.get(
                "https://commons.wikimedia.org/w/api.php",
                params={
                    "action": "query",
                    "generator": "search",
                    "gsrsearch": q,
                    "gsrnamespace": 6,
                    "gsrlimit": 5,
                    "prop": "imageinfo",
                    "iiprop": "url|mime",
                    "iiurlwidth": 720,
                    "format": "json",
                },
                timeout=(3, 7),
                headers={"User-Agent": "RAN-NEETI/2.0 (educational project)"},
            )
            if not resp.ok:
                continue
            pages = resp.json().get("query", {}).get("pages", {})
            for p in sorted(pages.values(), key=lambda x: x.get("index", 999)):
                ii = (p.get("imageinfo") or [{}])[0]
                mime = (ii.get("mime") or "").lower()
                if mime not in ("image/jpeg", "image/png", "image/webp"):
                    continue
                img_url = ii.get("thumburl") or ii.get("url") or ""
                if not img_url:
                    continue
                return {
                    "image_url": img_url,
                    "title": (p.get("title") or "").replace("File:", ""),
                    "source_url": ii.get("descriptionurl") or "https://commons.wikimedia.org/",
                    "source_label": "Wikimedia Commons",
                }
        except Exception:
            continue
    return None


def fetch_image_bytes(url: str) -> bytes | None:
    """Download thumbnail bytes cleanly with User-Agent so Streamlit renders without hotlink errors."""
    if not url:
        return None
    try:
        resp = requests.get(
            url,
            timeout=(3, 7),
            headers={"User-Agent": "RAN-NEETI/2.0 (educational project)"},
        )
        if resp.ok and len(resp.content) > 200 and resp.headers.get("content-type", "").startswith("image/"):
            return resp.content
    except Exception:
        pass
    return None


def _resolve_single_move_visual(
    mode: str,
    domain: str,
    actor_name: str,
    series_name: str,
    move_item: dict[str, str],
    fallback_entity: dict[str, str] | None,
) -> dict[str, str]:
    move_name = str(move_item.get("name") or "Signature Move").strip()
    search_q = str(move_item.get("search_query") or move_name).strip()
    caption = str(move_item.get("caption") or "").strip()

    hit: dict[str, str] | None = None
    if mode == "fiction":
        if series_name:
            hit = search_fandom_move_image(series_name, search_q)
        if not hit:
            hit = search_fandom_move_image(actor_name, search_q)
        if not hit:
            wiki_hits = wiki_search(f"{actor_name} {search_q}", limit=2)
            for w in wiki_hits:
                if w.get("image_url"):
                    hit = {
                        "image_url": w["image_url"],
                        "title": w["title"],
                        "source_url": w["url"],
                        "source_label": "Wikipedia",
                    }
                    break
        if not hit and fallback_entity:
            fb_img = fallback_entity.get("banner_image") or fallback_entity.get("image_url") or ""
            if fb_img:
                hit = {
                    "image_url": fb_img,
                    "title": fallback_entity.get("series_title") or actor_name,
                    "source_url": fallback_entity.get("url") or "",
                    "source_label": fallback_entity.get("source") or "Profile",
                }
    else:
        hit = search_commons_action_image(search_q, sport_hint=domain)
        if not hit and fallback_entity and fallback_entity.get("image_url"):
            hit = {
                "image_url": fallback_entity["image_url"],
                "title": fallback_entity.get("title") or actor_name,
                "source_url": fallback_entity.get("url") or "",
                "source_label": fallback_entity.get("source") or "Wikipedia",
            }

    return {
        "actor": actor_name,
        "move_name": move_name,
        "caption": caption,
        "image_url": hit["image_url"] if hit else "",
        "source_url": hit["source_url"] if hit else "",
        "source_label": hit["source_label"] if hit else "",
    }


def resolve_move_visuals(
    mode: str,
    domain: str,
    a_name: str,
    b_name: str,
    metrics: dict[str, Any] | None,
    a_resolved: dict[str, str] | None = None,
    b_resolved: dict[str, str] | None = None,
) -> dict[str, list[dict[str, str]]]:
    """Resolve up to 2 visual move/action cards per side in parallel using free public APIs."""
    m = metrics or {}
    series_a = str(m.get("series_a") or (a_resolved or {}).get("series_title") or "").strip()
    series_b = str(m.get("series_b") or (b_resolved or {}).get("series_title") or "").strip()

    moves_a = list(m.get("visual_moves_a") or [])[:2]
    moves_b = list(m.get("visual_moves_b") or [])[:2]
    if not moves_a:
        moves_a = [{"name": f"{a_name} Primary Move", "search_query": a_name, "caption": "Primary offensive option"}]
    if not moves_b:
        moves_b = [{"name": f"{b_name} Primary Move", "search_query": b_name, "caption": "Primary counter/offensive option"}]

    tasks = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for mv in moves_a:
            tasks.append(("a", pool.submit(_resolve_single_move_visual, mode, domain, a_name, series_a, mv, a_resolved)))
        for mv in moves_b:
            tasks.append(("b", pool.submit(_resolve_single_move_visual, mode, domain, b_name, series_b, mv, b_resolved)))

    out_a: list[dict[str, str]] = []
    out_b: list[dict[str, str]] = []
    for side, fut in tasks:
        try:
            res = fut.result(timeout=12)
        except Exception:
            continue
        if side == "a":
            out_a.append(res)
        else:
            out_b.append(res)
    return {"side_a": out_a, "side_b": out_b}


def build_prompt(
    mode: str,
    domain: str,
    a: str,
    b: str,
    context: str,
    format_choice: str,
    extras: str,
    a_resolved: dict[str, str] | None = None,
    b_resolved: dict[str, str] | None = None,
) -> str:
    """Construct a structured, evidence-oriented analysis prompt with optional metrics block."""
    a_hint = ""
    b_hint = ""
    if a_resolved and a_resolved.get("title"):
        a_hint = f" (Identified reference: {a_resolved['title']} [{a_resolved.get('source', '')}])"
    if b_resolved and b_resolved.get("title"):
        b_hint = f" (Identified reference: {b_resolved['title']} [{b_resolved.get('source', '')}])"

    metrics_instruction = (
        "At the very top of your response, output a compact JSON block fenced exactly as ```ran_neeti_metrics ... ``` "
        "with keys: side_a_prob (number 0-100), draw_prob (number 0-100, 0 if draws do not apply), "
        "side_b_prob (number 0-100), favored_side (string), confidence (one of: High, Medium, Low), "
        "basis_label (short label like 'Qualitative AI Estimate' or 'Subjective Feat Interpretation'), "
        "series_a (string, anime/game/franchise name if fictional else ''), "
        "series_b (string, anime/game/franchise name if fictional else ''), "
        "visual_moves_a (array of 2 objects for Side A's top moves with keys: name, search_query, caption), "
        "visual_moves_b (array of 2 objects for Side B's top moves with keys: name, search_query, caption), "
        "and key_edges (array of 3 concise strings). Make sure side_a_prob + draw_prob + side_b_prob == 100. "
        "Keep search_query short (2-4 keywords like 'Gear 5 Bajrang Gun', 'Rasenshuriken', 'corner kick', 'high pressing'). "
        "Immediately after that block, write the complete Markdown report."
    )

    if mode == "fiction":
        return (
            f"You are RAN-NEETI, an evidence-grounded fictional battle and anime-sports analyst. "
            f"Compare {a}{a_hint} versus {b}{b_hint}.\n"
            f"Matchup category: {domain}.\n"
            f"User context / rules: {context or 'Use the most widely documented canon versions; state assumptions explicitly.'}.\n"
            f"Additional instructions: {extras or 'None'}.\n\n"
            f"{metrics_instruction}\n\n"
            "Use Google Search to verify trustworthy primary or well-documented canon sources. "
            "Distinguish sourced facts from interpretation. Never invent feats, stats, or citations.\n"
            "Include these exact Markdown sections:\n"
            "## 1. Character Versions & Continuity\n"
            "## 2. Outcome Estimates & Basis\n"
            "(State clearly that percentages are subjective interpretations of canon feats and assumptions, not empirical probabilities; include a compact probability table.)\n"
            "## 3. Capabilities, Strengths & Weaknesses\n"
            "(Speed, range, durability/defence, stamina, special abilities, and key vulnerabilities.)\n"
            "## 4. Major Moves & Counter-Play\n"
            "(3–5 signature/decisive moves per side with: Trigger, Expected Impact, Opponent Counter, and Risk.)\n"
            "## 5. Critical Turning Points & Battle Sequence\n"
            "## 6. What-If Simulation\n"
            "(Show how the outcome flips if a key move fails or scenario rules change.)\n"
            "## 7. Win Conditions\n"
            "## 8. Assumptions, Unknowns & Uncertainty\n"
            "Keep content free of graphic violence. If evidence is weak or versions are ambiguous, lower confidence and explain why."
        )

    draw_rule = (
        "Draw outcomes are valid in this sport if competition rules allow them."
        if domain in DRAW_CAPABLE_SPORTS
        else "This sport/format normally decides a winner without a draw; keep draw_prob = 0 unless the user explicitly asked for a draw-capable format."
    )

    return (
        f"You are RAN-NEETI, a careful real-world sports analyst. "
        f"Analyse {a}{a_hint} versus {b}{b_hint} in {domain}.\n"
        f"Match format / competition: {format_choice}.\n"
        f"User context: {context or 'Identify the most relevant upcoming or recent matchup if identifiable; state which match/date you selected.'}.\n"
        f"Advanced settings: {extras or 'None'}.\n"
        f"{draw_rule}\n\n"
        f"{metrics_instruction}\n\n"
        "Use Google Search grounding to retrieve recent, reliable sources (official league, team, or reputable stat providers preferred). "
        "Never invent scores, injuries, statistics, or validated ML accuracy. "
        "Clearly label probabilities as qualitative AI estimates unless an actual verified statistical model figure is cited.\n"
        "Include these exact Markdown sections:\n"
        "## 1. Selected Matchup & Source Freshness\n"
        "## 2. Estimated Outcome Probabilities\n"
        "(Compact table totaling 100% + clear explanation of whether figures are qualitative AI estimates or cited market/model figures.)\n"
        "## 3. Recent Form, Roster Context & Matchup Edges\n"
        "(Strengths, weaknesses, verified venue/weather/injury notes where available.)\n"
        "## 4. Major Tactical Moves & Opponent Counters\n"
        "(3–5 decisive tactical moves per side with: Trigger, Expected Impact, Opponent Counter, and Risk.)\n"
        "## 5. Critical Turning Points & Likely Scenarios\n"
        "## 6. What-If Simulation\n"
        "(How the prediction shifts if a key tactic fails, weather/pitch changes, or a key player is unavailable.)\n"
        "## 7. Win Conditions & Uncertainty Note\n"
    )


def grounded_analysis(
    prompt: str,
    api_key: str,
    model: str = DEFAULT_GEMINI_MODEL,
    use_grounding: bool = True,
) -> tuple[dict[str, Any] | None, str | None]:
    """Call Gemini generateContent API with optional Google Search grounding and safe fallbacks."""
    clean_key = _clean_secret(api_key)
    if not clean_key:
        return None, (
            "No Gemini API key configured. Add GEMINI_API_KEY in Streamlit Secrets, a local .env file, "
            "or paste a temporary session key in the sidebar."
        )

    headers = {"Content-Type": "application/json", "x-goog-api-key": clean_key}
    notes: list[str] = []

    def _post(target_model: str, with_grounding: bool) -> requests.Response:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{target_model}:generateContent"
        body: dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": _generation_config(target_model, max_tokens=2600, temperature=0.35),
        }
        if with_grounding:
            body["tools"] = [{"google_search": {}}]
        return requests.post(url, headers=headers, json=body, timeout=55)

    active_model = model
    try:
        resp = _post(active_model, use_grounding)

        # If configured model is unavailable (404), overloaded (503), or out of quota (429), fall back cleanly.
        if resp.status_code in (404, 429, 503) and active_model != DEFAULT_GEMINI_MODEL:
            # First try same model without grounding if grounding caused 429
            if use_grounding and resp.status_code == 429:
                retry_same = _post(active_model, False)
                if retry_same.ok:
                    resp = retry_same
                    notes.append(
                        "Google Search grounding was unavailable or out of quota on this API tier, "
                        "so this analysis ran using standard Gemini generation without live web search."
                    )
            if not resp.ok:
                notes.append(
                    f"Model '{active_model}' returned HTTP {resp.status_code}; "
                    f"switched automatically to '{DEFAULT_GEMINI_MODEL}'."
                )
                active_model = DEFAULT_GEMINI_MODEL
                resp = _post(active_model, False)

        # If Google Search grounding tool is rejected or has 0 free-tier quota (400/403/429), retry cleanly without tool.
        if not resp.ok and use_grounding and resp.status_code in (400, 403, 429):
            retry = _post(active_model, False)
            if retry.ok:
                resp = retry
                notes.append(
                    "Google Search grounding was unavailable or out of quota on this API tier, "
                    "so this analysis ran using standard Gemini generation without live web search."
                )

        if not resp.ok:
            err_msg = _extract_gemini_error(resp)
            if resp.status_code in (400, 401, 403):
                return None, f"Authentication or request error ({resp.status_code}): {err_msg}"
            if resp.status_code == 404:
                return None, f"Model '{active_model}' unavailable (404): {err_msg}."
            if resp.status_code == 429:
                return None, f"API quota / rate limit reached (429): {err_msg}. Please wait and retry."
            return None, f"AI research request failed ({resp.status_code}): {err_msg}"

        data = resp.json()
        candidates = data.get("candidates", [])
        if not candidates:
            block_reason = data.get("promptFeedback", {}).get("blockReason")
            return None, f"No response candidate returned by Gemini ({block_reason or 'empty response'})."

        candidate = candidates[0]
        parts = candidate.get("content", {}).get("parts", [])
        text = "\n".join(p.get("text", "") for p in parts if p.get("text")).strip()
        if not text:
            finish = candidate.get("finishReason", "UNKNOWN")
            return None, f"Gemini returned empty text (finishReason: {finish})."

        grounding = candidate.get("groundingMetadata", {})
        sources: list[dict[str, str]] = []
        seen_urls: set[str] = set()
        for chunk in grounding.get("groundingChunks", []):
            web = chunk.get("web", {})
            uri = web.get("uri")
            if uri and uri not in seen_urls:
                seen_urls.add(uri)
                sources.append({"title": web.get("title") or uri, "url": uri})

        search_queries = grounding.get("webSearchQueries", []) or []

        return {
            "text": text,
            "sources": sources,
            "search_queries": search_queries,
            "model": active_model,
            "grounding_note": " ".join(notes),
        }, None
    except requests.Timeout:
        if active_model != DEFAULT_GEMINI_MODEL:
            try:
                fallback_resp = _post(DEFAULT_GEMINI_MODEL, False)
                if fallback_resp.ok:
                    data = fallback_resp.json()
                    parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                    text = "\n".join(p.get("text", "") for p in parts if p.get("text")).strip()
                    if text:
                        return {
                            "text": text,
                            "sources": [],
                            "search_queries": [],
                            "model": DEFAULT_GEMINI_MODEL,
                            "grounding_note": (
                                f"Model '{active_model}' timed out; switched automatically to '{DEFAULT_GEMINI_MODEL}'."
                            ),
                        }, None
            except Exception:
                pass
        return None, (
            f"The AI service ({active_model}) timed out after 55 seconds. "
            "Try switching to 'gemini-3.5-flash-lite' in the sidebar for faster responses."
        )
    except Exception as exc:
        return None, f"Could not reach the AI service ({type(exc).__name__}). Try again later."


def parse_metrics_from_report(
    raw_text: str,
    a_name: str,
    b_name: str,
    supports_draw: bool = False,
) -> tuple[dict[str, Any] | None, str]:
    """Extract structured metrics block from AI output and return (metrics, clean_markdown)."""
    text = raw_text or ""
    pattern = re.compile(r"```ran_neeti_metrics\s*(\{.*?\})\s*```", re.DOTALL | re.IGNORECASE)
    match = pattern.search(text)
    clean_text = pattern.sub("", text).strip()

    if match:
        try:
            data = json.loads(match.group(1))
            a_prob = float(data.get("side_a_prob", 50))
            d_prob = float(data.get("draw_prob", 0)) if supports_draw or float(data.get("draw_prob", 0)) > 0 else 0.0
            b_prob = float(data.get("side_b_prob", 50))
            total = a_prob + d_prob + b_prob
            if total > 0:
                a_prob = round(a_prob * 100.0 / total, 1)
                d_prob = round(d_prob * 100.0 / total, 1)
                b_prob = round(100.0 - a_prob - d_prob, 1)
            return {
                "side_a_prob": a_prob,
                "draw_prob": d_prob,
                "side_b_prob": b_prob,
                "favored_side": str(data.get("favored_side") or (a_name if a_prob >= b_prob else b_name)),
                "confidence": str(data.get("confidence") or "Medium"),
                "basis_label": str(data.get("basis_label") or "Qualitative AI Estimate"),
                "series_a": str(data.get("series_a") or ""),
                "series_b": str(data.get("series_b") or ""),
                "visual_moves_a": [m for m in (data.get("visual_moves_a") or []) if isinstance(m, dict)][:2],
                "visual_moves_b": [m for m in (data.get("visual_moves_b") or []) if isinstance(m, dict)][:2],
                "key_edges": [str(x) for x in (data.get("key_edges") or [])[:4]],
            }, clean_text
        except Exception:
            pass

    return None, clean_text


def build_demo_report(mode: str, domain: str, a_name: str, b_name: str) -> dict[str, Any]:
    """Return a clearly labeled offline demonstration report so users can preview the full UI without an API key."""
    if mode == "fiction":
        text = f"""## 1. Character Versions & Continuity
- **Side A:** {a_name} (commonly cited peak canon / standard tournament interpretation)
- **Side B:** {b_name} (commonly cited peak canon / standard tournament interpretation)
- **Basis Notice:** This is an **offline UI demonstration report**. Configure `GEMINI_API_KEY` for live source-grounded analysis.

## 2. Outcome Estimates & Basis
| Outcome | Subjective Estimate | Basis |
|---|---:|---|
| {a_name} Win | 52.0% | Offline demo placeholder (not live AI research) |
| {b_name} Win | 48.0% | Offline demo placeholder (not live AI research) |

## 3. Capabilities, Strengths & Weaknesses
- **{a_name}:** High burst output, strong versatility, and rapid adaptation; vulnerable if forced into prolonged attrition.
- **{b_name}:** Tactical precision, strong counter-timing, and high defensive poise; vulnerable to multi-angle overload.

## 4. Major Moves & Counter-Play
| Side | Major Move | Trigger | Expected Impact | Opponent Counter | Risk |
|---|---|---|---|---|---|
| {a_name} | Opening Tempo Blitz | Immediate start | Forces defensive cooldowns | Evasive spacing & guard reset | Over-extension |
| {b_name} | Precision Counter-Strike | Mid-range commitment | Punishes recovery frames | Feint & layered decoy | Timing misread |
| {a_name} | Signature Ultimate | Momentum shift | High burst pressure | Defensive barrier / disruption | Heavy stamina drain |

## 5. Critical Turning Points & Battle Sequence
1. **Opening Exchange:** Both sides test speed and defensive reactions.
2. **Mid-Fight Escalation:** First major technique forces a defensive adaptation.
3. **Deciding Moment:** Whoever retains resource control after the main clash controls the finish.

## 6. What-If Simulation
- **If {a_name}'s primary opener is negated early:** Win balance shifts sharply toward {b_name}'s counter-play.
- **If {b_name} loses positional control:** {a_name}'s multi-angle pressure closes out faster.

## 7. Win Conditions
- **{a_name}:** Maintain pace advantage and overwhelm before counters lock in.
- **{b_name}:** Survive the opening burst, bait commitment, and punish recovery windows.

## 8. Assumptions, Unknowns & Uncertainty
This preview uses static sample text to demonstrate layout, Tekken-style cards, probability bars, and report export. Connect a valid `GEMINI_API_KEY` for live Gemini + Google Search grounded analysis."""
        metrics = {
            "side_a_prob": 52.0,
            "draw_prob": 0.0,
            "side_b_prob": 48.0,
            "favored_side": a_name,
            "confidence": "Demo Only",
            "basis_label": "Offline UI Preview (Not Live AI)",
            "series_a": "",
            "series_b": "",
            "visual_moves_a": [
                {"name": "Opening Tempo Blitz", "search_query": a_name, "caption": "Immediate high-speed pressure"},
                {"name": "Signature Ultimate", "search_query": a_name, "caption": "Peak finisher move"},
            ],
            "visual_moves_b": [
                {"name": "Precision Counter-Strike", "search_query": b_name, "caption": "Punishes recovery frames"},
                {"name": "Defensive Guard & Trap", "search_query": b_name, "caption": "Controls mid-range spacing"},
            ],
            "key_edges": [
                "Live portraits resolved via AniList / Jikan / Wikipedia",
                "Interactive move-and-counter layout preview",
                "Add GEMINI_API_KEY for live Gemini intelligence",
            ],
        }
    else:
        supports_draw = domain in DRAW_CAPABLE_SPORTS
        draw_p = 24.0 if supports_draw else 0.0
        a_p = 44.0 if supports_draw else 56.0
        b_p = round(100.0 - a_p - draw_p, 1)
        draw_row = f"| Draw | {draw_p:.1f}% | Offline demo placeholder |\n" if supports_draw else ""
        text = f"""## 1. Selected Matchup & Source Freshness
- **Sport:** {domain}
- **Matchup:** {a_name} vs {b_name}
- **Basis Notice:** This is an **offline UI demonstration report**. Configure `GEMINI_API_KEY` for live match research and current team news.

## 2. Estimated Outcome Probabilities
| Outcome | Estimate | Basis |
|---|---:|---|
| {a_name} Win | {a_p:.1f}% | Offline demo placeholder |
{draw_row}| {b_name} Win | {b_p:.1f}% | Offline demo placeholder |

## 3. Recent Form, Roster Context & Matchup Edges
- **{a_name}:** Structured build-up and high-tempo phases; depends on availability of key playmakers.
- **{b_name}:** Compact shape and dangerous transition speed; sensitive to early set-piece pressure.

## 4. Major Tactical Moves & Opponent Counters
| Side | Major Move | Trigger | Expected Impact | Opponent Counter | Risk |
|---|---|---|---|---|---|
| {a_name} | High Press Trap | Opponent build-up | Forces turnovers in dangerous zones | Direct vertical release into space | Space left behind |
| {b_name} | Fast Counter-Attack | Ball/possession recovery | Attacks unsettled defensive line | Tactical foul / rest-defence cover | Turnover if isolated |
| {a_name} | Set-Piece Overload | Corners & free kicks | High-percentage chance creation | Zonal + blocker marking | Counter-transition |

## 5. Critical Turning Points & Likely Scenarios
- **First 20 minutes:** Determines whether {a_name} dictates tempo or {b_name} settles into transition traps.
- **Substitutions / Late Phase:** Fatigue opens spaces for decisive finishing or tactical adjustments.

## 6. What-If Simulation
- **If {a_name} fails to convert early pressure:** {b_name}'s counter-attacking probability rises significantly.
- **If key star players are rested/injured:** Match balance shifts immediately toward the deeper bench.

## 7. Win Conditions & Uncertainty Note
- **{a_name}:** Control territory, protect against transitions, and convert set pieces.
- **{b_name}:** Absorb early pressure cleanly and strike decisively on fast breaks.
- **Uncertainty:** Offline demo placeholder only; not a live statistical or ML prediction."""
        metrics = {
            "side_a_prob": a_p,
            "draw_prob": draw_p,
            "side_b_prob": b_p,
            "favored_side": a_name,
            "confidence": "Demo Only",
            "basis_label": "Offline UI Preview (Not Live AI)",
            "series_a": "",
            "series_b": "",
            "visual_moves_a": [
                {"name": "High Press Trap", "search_query": "high pressing", "caption": "Forces turnovers in opponent build-up"},
                {"name": "Set-Piece Overload", "search_query": "corner kick", "caption": "Creates high-percentage box chances"},
            ],
            "visual_moves_b": [
                {"name": "Fast Counter-Attack", "search_query": "counter attack", "caption": "Attacks unsettled defensive lines"},
                {"name": "Compact Mid-Block", "search_query": "defense tackle", "caption": "Closes central lanes and triggers breaks"},
            ],
            "key_edges": [
                "Tekken-style Side A vs Side B entity resolution",
                "Major tactical moves & counter-play matrix",
                "Add GEMINI_API_KEY for live Gemini intelligence",
            ],
        }

    return {
        "text": text,
        "metrics": metrics,
        "sources": [],
        "search_queries": [],
        "model": "offline-demo",
        "grounding_note": "Offline Demo Preview active — configure GEMINI_API_KEY for live search-grounded AI reports.",
    }


def format_report_markdown(rep: dict[str, Any]) -> str:
    """Format a stored session report as downloadable Markdown."""
    lines = [
        f"# RAN-NEETI Report: {rep['title']}",
        f"- **Arena:** {rep['type']}",
        f"- **Domain / Category:** {rep['sport']}",
        f"- **Generated:** {rep['time']}",
        f"- **Model:** {rep.get('model', DEFAULT_GEMINI_MODEL)}",
        "",
        rep["text"],
    ]
    sources = rep.get("sources") or []
    if sources:
        lines.extend(["", "## Sources"])
        for s in sources:
            lines.append(f"- [{s['title']}]({s['url']})")
    return "\n".join(lines)


def format_report_html(rep: dict[str, Any]) -> str:
    """Format a stored session report as a standalone dark-themed printable HTML document."""
    title = html.escape(rep["title"])
    arena = html.escape(rep["type"])
    sport = html.escape(rep["sport"])
    when = html.escape(rep["time"])
    body_escaped = html.escape(rep["text"]).replace("\n", "<br>")
    src_items = "".join(
        f'<li><a href="{html.escape(s["url"])}" target="_blank">{html.escape(s["title"])}</a></li>'
        for s in (rep.get("sources") or [])
    )
    src_block = f"<h2>Sources</h2><ul>{src_items}</ul>" if src_items else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>RAN-NEETI — {title}</title>
<style>
body{{background:#050b17;color:#eaf4ff;font-family:Segoe UI,Inter,sans-serif;max-width:920px;margin:32px auto;padding:24px;line-height:1.65}}
.card{{background:#0b1628;border:1px solid rgba(53,217,255,.35);border-radius:16px;padding:28px}}
h1{{color:#5be6ff;margin-top:0}} .meta{{color:#9ab6d1;font-size:14px;margin-bottom:20px}}
a{{color:#35d9ff}}
</style>
</head>
<body>
<div class="card">
<h1>RAN-NEETI: {title}</h1>
<div class="meta">{arena} · {sport} · {when}</div>
<div>{body_escaped}</div>
{src_block}
</div>
</body>
</html>"""
