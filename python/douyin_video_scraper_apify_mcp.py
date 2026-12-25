#!/usr/bin/env python3
"""Zero-dependency MIT-licensed Python MCP stdio server for Douyin Video Scraper & Downloader on Apify.

Actor URL: https://apify.com/benthepythondev/douyin-video-scraper
Hosted MCP: https://mcp.apify.com/?actors=benthepythondev/douyin-video-scraper
Endpoint: POST https://api.apify.com/v2/acts/benthepythondev~douyin-video-scraper/run-sync-get-dataset-items
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable

SERVER_NAME = "apify-douyin-video-scraper-mcp"
SERVER_VERSION = "1.0.0"
PROTOCOL_VERSION = "2025-06-18"
ACTOR_SLUG = "benthepythondev~douyin-video-scraper"
ACTOR_URL = "https://apify.com/benthepythondev/douyin-video-scraper"
HOSTED_MCP_URL = "https://mcp.apify.com/?actors=benthepythondev/douyin-video-scraper"
APIFY_SYNC_URL = f"https://api.apify.com/v2/acts/{ACTOR_SLUG}/run-sync-get-dataset-items"

MAX_VIDEO_URLS = 20

TOOL_ANNOTATIONS = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": True,
}

SHARED_PROPERTIES: dict[str, Any] = {
    "videoUrls": {
        "type": "array",
        "items": {"type": "string"},
        "minItems": 1,
        "maxItems": MAX_VIDEO_URLS,
        "description": "Douyin video links, photo /note/ links, v.douyin.com short links, copied share messages, or numeric aweme IDs (1 to 20 per call).",
    },
    "includeComments": {
        "type": "boolean",
        "default": False,
        "description": "Include 10 to 20 top share-page comments under topComments at $0 extra charge.",
    },
    "includeAuthorDetails": {
        "type": "boolean",
        "default": False,
        "description": "Add cross-platform follower count (mplatformFollowersCount) and followingCount to authorMeta at $0 extra charge.",
    },
    "maxTotalChargeUsd": {
        "type": "number",
        "minimum": 0.01,
        "maximum": 100,
        "description": "Optional Apify run spend cap in USD.",
    },
}

TOOLS = [
    {
        "name": "download_douyin_videos",
        "title": "Download Douyin Videos & Photo Posts Without Watermark (No Login)",
        "description": "Read 1 to 20 public Douyin video links, v.douyin.com short links, copied share messages, photo /note/ posts, or bare numeric IDs via benthepythondev/douyin-video-scraper on Apify.",
        "annotations": TOOL_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "properties": SHARED_PROPERTIES,
            "required": ["videoUrls"],
            "additionalProperties": False,
        },
    },
    {
        "name": "extract_douyin_audio",
        "title": "Extract Douyin MP3 Audio Tracks & Music Metadata",
        "description": "Extract standalone MP3 audioUrl links and musicMeta (title, author, isOriginal, duration) alongside captions and hashtags from 1 to 20 public Douyin videos.",
        "annotations": TOOL_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "properties": {
                "videoUrls": SHARED_PROPERTIES["videoUrls"],
                "maxTotalChargeUsd": SHARED_PROPERTIES["maxTotalChargeUsd"],
            },
            "required": ["videoUrls"],
            "additionalProperties": False,
        },
    },
    {
        "name": "fetch_douyin_comments_and_creator",
        "title": "Fetch Douyin Top Comments & Creator Follower Numbers",
        "description": "Enrich 1 to 20 public Douyin posts with top share-page comments and cross-platform creator follower numbers at $0 extra charge.",
        "annotations": TOOL_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "properties": {
                "videoUrls": SHARED_PROPERTIES["videoUrls"],
                "includeComments": {**SHARED_PROPERTIES["includeComments"], "default": True},
                "includeAuthorDetails": {**SHARED_PROPERTIES["includeAuthorDetails"], "default": True},
                "maxTotalChargeUsd": SHARED_PROPERTIES["maxTotalChargeUsd"],
            },
            "required": ["videoUrls"],
            "additionalProperties": False,
        },
    },
    {
        "name": "summarize_douyin_videos",
        "title": "Summarize Douyin Video Batch, Qualities, Engagement & Creators",
        "description": "Scrape 1 to 20 Douyin links or IDs and aggregate status counts, videoQuality distribution, total duration, likes, comments, shares, saves, top hashtags, and creator totals.",
        "annotations": TOOL_ANNOTATIONS,
        "inputSchema": {
            "type": "object",
            "properties": SHARED_PROPERTIES,
            "required": ["videoUrls"],
            "additionalProperties": False,
        },
    },
]


def normalize_video_urls(raw: Any) -> list[str]:
    if not isinstance(raw, list):
        raise ValueError("videoUrls must be a non-empty list of Douyin URLs, share links, share messages, or numeric IDs")
    if len(raw) > MAX_VIDEO_URLS:
        raise ValueError(f"videoUrls supports at most {MAX_VIDEO_URLS} entries per call")
    cleaned = [str(item).strip() for item in raw if item is not None and str(item).strip()]
    if not cleaned:
        raise ValueError("videoUrls must contain at least one non-empty Douyin link or post ID")
    return cleaned


def build_scrape_payload(
    args: dict[str, Any] | None = None,
    *,
    include_comments_override: bool | None = None,
    include_author_details_override: bool | None = None,
) -> dict[str, Any]:
    args = args or {}
    video_urls = normalize_video_urls(args.get("videoUrls"))
    include_comments = (
        include_comments_override
        if include_comments_override is not None
        else (False if args.get("includeComments") is None else bool(args.get("includeComments")))
    )
    include_author_details = (
        include_author_details_override
        if include_author_details_override is not None
        else (False if args.get("includeAuthorDetails") is None else bool(args.get("includeAuthorDetails")))
    )
    return {
        "videoUrls": video_urls,
        "includeComments": include_comments,
        "includeAuthorDetails": include_author_details,
    }


def build_apify_url(max_total_charge_usd: Any = None) -> str:
    params = {"clean": "true", "format": "json"}
    if max_total_charge_usd is not None and max_total_charge_usd != "":
        cap = float(max_total_charge_usd)
        if cap < 0.01 or cap > 100:
            raise ValueError("maxTotalChargeUsd must be between 0.01 and 100")
        params["maxTotalChargeUsd"] = str(cap)
    return f"{APIFY_SYNC_URL}?{urllib.parse.urlencode(params)}"


def call_apify_actor(
    payload: dict[str, Any],
    *,
    token: str | None = None,
    max_total_charge_usd: Any = None,
    http_post: Callable[[str, dict[str, str], bytes], tuple[int, str]] | None = None,
) -> list[dict[str, Any]]:
    tok = (token if token is not None else os.environ.get("APIFY_TOKEN", "")).strip()
    if not tok:
        raise RuntimeError(
            "APIFY_TOKEN environment variable is required. Get a token at https://console.apify.com/settings/integrations"
        )
    url = build_apify_url(max_total_charge_usd)
    headers = {"Authorization": f"Bearer {tok}", "Content-Type": "application/json", "Accept": "application/json"}
    body = json.dumps(payload).encode("utf-8")
    if http_post is not None:
        status, text = http_post(url, headers, body)
    else:
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                status, text = resp.status, resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            status, text = exc.code, exc.read().decode("utf-8", errors="replace")
    if status < 200 or status >= 300:
        raise RuntimeError(f"Apify API error HTTP {status}: {text[:300]}")
    parsed = json.loads(text)
    if not isinstance(parsed, list):
        raise RuntimeError("Unexpected Apify dataset response: expected JSON array")
    return [row for row in parsed if isinstance(row, dict) and (row.get("status") or row.get("id") or row.get("videoUrl"))]


def extract_audio_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for row in rows:
        music = row.get("musicMeta") if isinstance(row.get("musicMeta"), dict) else {}
        author = row.get("authorMeta") if isinstance(row.get("authorMeta"), dict) else {}
        hashtags = row.get("hashtags") if isinstance(row.get("hashtags"), list) else []
        out.append(
            {
                "status": row.get("status", "unknown"),
                "statusReason": row.get("statusReason"),
                "id": row.get("id"),
                "url": row.get("url"),
                "type": row.get("type"),
                "authorName": author.get("name"),
                "authorUsername": author.get("customUsername") or author.get("username"),
                "durationSeconds": row.get("durationSeconds"),
                "audioUrl": row.get("audioUrl") or music.get("playUrl"),
                "musicId": music.get("id"),
                "musicTitle": music.get("title"),
                "musicAuthor": music.get("author"),
                "isOriginalSound": music.get("isOriginal"),
                "musicDurationSeconds": music.get("duration"),
                "text": row.get("text"),
                "hashtags": [h.get("name") for h in hashtags if isinstance(h, dict) and h.get("name")],
                "createDate": row.get("createDate"),
            }
        )
    return out


def extract_comments_and_creator_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for row in rows:
        author = row.get("authorMeta") if isinstance(row.get("authorMeta"), dict) else {}
        stats = row.get("statistics") if isinstance(row.get("statistics"), dict) else {}
        comments = row.get("topComments") if isinstance(row.get("topComments"), list) else []
        out.append(
            {
                "status": row.get("status", "unknown"),
                "statusReason": row.get("statusReason"),
                "id": row.get("id"),
                "url": row.get("url"),
                "type": row.get("type"),
                "createDate": row.get("createDate"),
                "text": row.get("text"),
                "statistics": {
                    "diggCount": stats.get("diggCount", 0),
                    "commentCount": stats.get("commentCount", 0),
                    "shareCount": stats.get("shareCount", 0),
                    "collectCount": stats.get("collectCount", 0),
                    "downloadCount": stats.get("downloadCount", 0),
                },
                "authorMeta": {
                    "id": author.get("id"),
                    "name": author.get("name"),
                    "username": author.get("username"),
                    "customUsername": author.get("customUsername"),
                    "verified": bool(author.get("verified")),
                    "verificationReason": author.get("verificationReason"),
                    "mplatformFollowersCount": author.get("mplatformFollowersCount"),
                    "followingCount": author.get("followingCount"),
                    "awemeCount": author.get("awemeCount"),
                    "totalLikesReceived": author.get("totalLikesReceived"),
                    "region": author.get("region"),
                    "url": author.get("url"),
                },
                "topCommentsCount": len(comments),
                "topComments": comments,
            }
        )
    return out


def summarize_videos(rows: list[dict[str, Any]], query: dict[str, Any] | None = None) -> dict[str, Any]:
    status_counts: dict[str, int] = {}
    quality_counts: dict[str, int] = {}
    hashtag_counts: dict[str, int] = {}
    by_creator: dict[str, dict[str, Any]] = {}
    total_duration = 0.0
    total_likes = 0
    total_comments = 0
    total_shares = 0
    total_saves = 0
    total_downloads = 0

    for row in rows:
        status = str(row.get("status") or "unknown")
        status_counts[status] = status_counts.get(status, 0) + 1

        quality = row.get("videoQuality")
        if quality:
            q = str(quality)
            quality_counts[q] = quality_counts.get(q, 0) + 1

        duration = float(row.get("durationSeconds") or 0)
        stats = row.get("statistics") if isinstance(row.get("statistics"), dict) else {}
        likes = int(stats.get("diggCount") or 0)
        comments = int(stats.get("commentCount") or 0)
        shares = int(stats.get("shareCount") or 0)
        saves = int(stats.get("collectCount") or 0)
        downloads = int(stats.get("downloadCount") or 0)

        total_duration += duration
        total_likes += likes
        total_comments += comments
        total_shares += shares
        total_saves += saves
        total_downloads += downloads

        for tag in row.get("hashtags") or []:
            if isinstance(tag, dict) and tag.get("name"):
                name = str(tag["name"]).strip()
                if name:
                    hashtag_counts[name] = hashtag_counts.get(name, 0) + 1

        author = row.get("authorMeta") if isinstance(row.get("authorMeta"), dict) else {}
        key = str(author.get("id") or author.get("customUsername") or author.get("username") or "unknown").strip() or "unknown"
        if key not in by_creator:
            by_creator[key] = {
                "authorId": author.get("id"),
                "name": author.get("name"),
                "username": author.get("customUsername") or author.get("username"),
                "verified": bool(author.get("verified")),
                "mplatformFollowersCount": author.get("mplatformFollowersCount"),
                "totalRows": 0,
                "okRows": 0,
                "totalLikes": 0,
                "totalComments": 0,
                "totalShares": 0,
                "totalSaves": 0,
            }
        bucket = by_creator[key]
        bucket["totalRows"] += 1
        if status == "ok":
            bucket["okRows"] += 1
        bucket["totalLikes"] += likes
        bucket["totalComments"] += comments
        bucket["totalShares"] += shares
        bucket["totalSaves"] += saves

    top_hashtags = [
        {"name": name, "count": count}
        for name, count in sorted(hashtag_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:15]
    ]

    sample_videos = [
        {
            "status": r.get("status"),
            "id": r.get("id"),
            "url": r.get("url"),
            "type": r.get("type"),
            "authorName": (r.get("authorMeta") or {}).get("name") if isinstance(r.get("authorMeta"), dict) else None,
            "durationSeconds": r.get("durationSeconds"),
            "videoQuality": r.get("videoQuality"),
            "diggCount": (r.get("statistics") or {}).get("diggCount") if isinstance(r.get("statistics"), dict) else None,
            "commentCount": (r.get("statistics") or {}).get("commentCount") if isinstance(r.get("statistics"), dict) else None,
            "shareCount": (r.get("statistics") or {}).get("shareCount") if isinstance(r.get("statistics"), dict) else None,
            "collectCount": (r.get("statistics") or {}).get("collectCount") if isinstance(r.get("statistics"), dict) else None,
            "videoUrl": r.get("videoUrl"),
            "audioUrl": r.get("audioUrl"),
            "createDate": r.get("createDate"),
        }
        for r in rows[:5]
    ]

    return {
        "actor": ACTOR_URL,
        "query": query or {},
        "totalRows": len(rows),
        "okCount": status_counts.get("ok", 0),
        "notFoundCount": status_counts.get("not_found", 0),
        "privateCount": status_counts.get("private", 0),
        "invalidLinkCount": status_counts.get("invalid_link", 0),
        "failedCount": status_counts.get("failed", 0),
        "statusCounts": status_counts,
        "qualityCounts": quality_counts,
        "totalDurationSeconds": round(total_duration, 2),
        "totalLikes": total_likes,
        "totalComments": total_comments,
        "totalShares": total_shares,
        "totalSaves": total_saves,
        "totalDownloads": total_downloads,
        "topHashtags": top_hashtags,
        "creatorCount": len(by_creator),
        "creators": list(by_creator.values()),
        "sampleVideos": sample_videos,
    }


def handle_tool_call(
    name: str,
    args: dict[str, Any] | None = None,
    *,
    token: str | None = None,
    http_post: Callable[[str, dict[str, str], bytes], tuple[int, str]] | None = None,
) -> dict[str, Any]:
    args = args or {}
    if name == "download_douyin_videos":
        payload = build_scrape_payload(args)
        items = call_apify_actor(payload, token=token, max_total_charge_usd=args.get("maxTotalChargeUsd"), http_post=http_post)
        return {"actor": ACTOR_URL, "query": payload, "count": len(items), "items": items}
    if name == "extract_douyin_audio":
        payload = build_scrape_payload(args, include_comments_override=False, include_author_details_override=False)
        raw = call_apify_actor(payload, token=token, max_total_charge_usd=args.get("maxTotalChargeUsd"), http_post=http_post)
        tracks = extract_audio_rows(raw)
        return {"actor": ACTOR_URL, "query": payload, "count": len(tracks), "tracks": tracks}
    if name == "fetch_douyin_comments_and_creator":
        payload = build_scrape_payload(
            args,
            include_comments_override=True if args.get("includeComments") is None else bool(args.get("includeComments")),
            include_author_details_override=True if args.get("includeAuthorDetails") is None else bool(args.get("includeAuthorDetails")),
        )
        raw = call_apify_actor(payload, token=token, max_total_charge_usd=args.get("maxTotalChargeUsd"), http_post=http_post)
        posts = extract_comments_and_creator_rows(raw)
        return {"actor": ACTOR_URL, "query": payload, "count": len(posts), "posts": posts}
    if name == "summarize_douyin_videos":
        payload = build_scrape_payload(args)
        raw = call_apify_actor(payload, token=token, max_total_charge_usd=args.get("maxTotalChargeUsd"), http_post=http_post)
        return summarize_videos(raw, payload)
    raise ValueError(f"Unknown tool: {name}")


def handle_rpc_message(
    msg: Any,
    *,
    token: str | None = None,
    http_post: Callable[[str, dict[str, str], bytes], tuple[int, str]] | None = None,
) -> dict[str, Any] | None:
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return {
            "jsonrpc": "2.0",
            "id": msg.get("id") if isinstance(msg, dict) else None,
            "error": {"code": -32600, "message": "Invalid JSON-RPC 2.0 request"},
        }
    if "id" not in msg:
        return None
    req_id = msg["id"]
    method = msg["method"]
    try:
        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                },
            }
        if method == "ping":
            return {"jsonrpc": "2.0", "id": req_id, "result": {}}
        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
        if method == "tools/call":
            params = msg.get("params") or {}
            data = handle_tool_call(params.get("name", ""), params.get("arguments") or {}, token=token, http_post=http_post)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(data, indent=2, ensure_ascii=False)}],
                    "structuredContent": data,
                    "isError": False,
                },
            }
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}
    except Exception as exc:  # noqa: BLE001
        if method == "tools/call":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": f"Error: {exc}"}], "isError": True},
            }
        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32603, "message": str(exc)}}


def main() -> int:
    for line in sys.stdin:
        trimmed = line.strip()
        if not trimmed:
            continue
        try:
            parsed = json.loads(trimmed)
        except json.JSONDecodeError:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}) + "\n")
            sys.stdout.flush()
            continue
        resp = handle_rpc_message(parsed)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
