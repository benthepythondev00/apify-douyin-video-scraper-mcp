#!/usr/bin/env node
/**
 * Zero-dependency MIT-licensed MCP stdio server for:
 * Douyin Video Scraper & Downloader 抖音 - No Watermark, No Login on Apify.
 *
 * Actor URL: https://apify.com/benthepythondev/douyin-video-scraper
 * Hosted MCP: https://mcp.apify.com/?actors=benthepythondev/douyin-video-scraper
 * Endpoint: POST https://api.apify.com/v2/acts/benthepythondev~douyin-video-scraper/run-sync-get-dataset-items
 */

import readline from "node:readline";
import { fileURLToPath } from "node:url";

export const SERVER_NAME = "apify-douyin-video-scraper-mcp";
export const SERVER_VERSION = "1.0.0";
export const PROTOCOL_VERSION = "2025-06-18";
export const ACTOR_SLUG = "benthepythondev~douyin-video-scraper";
export const ACTOR_URL = "https://apify.com/benthepythondev/douyin-video-scraper";
export const HOSTED_MCP_URL = "https://mcp.apify.com/?actors=benthepythondev/douyin-video-scraper";
export const APIFY_SYNC_URL = `https://api.apify.com/v2/acts/${ACTOR_SLUG}/run-sync-get-dataset-items`;

export const MAX_VIDEO_URLS = 20;

const TOOL_ANNOTATIONS = {
  readOnlyHint: true,
  destructiveHint: false,
  idempotentHint: true,
  openWorldHint: true,
};

const SHARED_PROPERTIES = {
  videoUrls: {
    type: "array",
    items: { type: "string" },
    minItems: 1,
    maxItems: MAX_VIDEO_URLS,
    description:
      "Douyin (抖音) video links (douyin.com/video/...), photo note links (/note/...), modal_id URLs, share pages (iesdouyin.com/share/video/...), short app links (v.douyin.com/...), full copied share messages, or bare numeric aweme IDs (1 to 20 per call).",
  },
  includeComments: {
    type: "boolean",
    default: false,
    description:
      "Include the 10 to 20 popular share-page comments under topComments (text, likes, replyCount, createDate, authorName, ipLabel). No extra Apify event charge.",
  },
  includeAuthorDetails: {
    type: "boolean",
    default: false,
    description:
      "Add mplatformFollowersCount (cross-platform follower count) and followingCount to authorMeta. No extra Apify event charge.",
  },
  maxTotalChargeUsd: {
    type: "number",
    minimum: 0.01,
    maximum: 100,
    description: "Optional Apify run spend cap in USD passed as query parameter maxTotalChargeUsd.",
  },
};

export const TOOLS = [
  {
    name: "download_douyin_videos",
    title: "Download Douyin Videos & Photo Posts Without Watermark (No Login)",
    description:
      "Read 1 to 20 public Douyin (抖音) video links, v.douyin.com short share links, copied share messages, photo /note/ posts, or bare numeric IDs via benthepythondev/douyin-video-scraper on Apify. Returns a non-expiring no-watermark MP4 redirect up to 1080p (videoUrl), watermarked MP4, MP3 audioUrl, cover, caption, hashtags, engagement counts, creator profile, music metadata, and all renditions.",
    annotations: TOOL_ANNOTATIONS,
    inputSchema: {
      type: "object",
      properties: SHARED_PROPERTIES,
      required: ["videoUrls"],
      additionalProperties: false,
    },
  },
  {
    name: "extract_douyin_audio",
    title: "Extract Douyin MP3 Audio Tracks & Music Metadata",
    description:
      "Extract standalone MP3 audioUrl links and musicMeta (title, author, isOriginal, duration, playUrl) alongside captions and hashtags from 1 to 20 public Douyin videos for transcription, sound tracking, or editing workflows.",
    annotations: TOOL_ANNOTATIONS,
    inputSchema: {
      type: "object",
      properties: {
        videoUrls: SHARED_PROPERTIES.videoUrls,
        maxTotalChargeUsd: SHARED_PROPERTIES.maxTotalChargeUsd,
      },
      required: ["videoUrls"],
      additionalProperties: false,
    },
  },
  {
    name: "fetch_douyin_comments_and_creator",
    title: "Fetch Douyin Top Comments & Creator Follower Numbers",
    description:
      "Enrich 1 to 20 public Douyin posts with top share-page comments (topComments) and cross-platform creator follower counts (authorMeta.mplatformFollowersCount, followingCount) at $0 extra charge.",
    annotations: TOOL_ANNOTATIONS,
    inputSchema: {
      type: "object",
      properties: {
        videoUrls: SHARED_PROPERTIES.videoUrls,
        includeComments: { ...SHARED_PROPERTIES.includeComments, default: true },
        includeAuthorDetails: { ...SHARED_PROPERTIES.includeAuthorDetails, default: true },
        maxTotalChargeUsd: SHARED_PROPERTIES.maxTotalChargeUsd,
      },
      required: ["videoUrls"],
      additionalProperties: false,
    },
  },
  {
    name: "summarize_douyin_videos",
    title: "Summarize Douyin Video Batch, Qualities, Engagement & Creators",
    description:
      "Scrape 1 to 20 Douyin links or IDs and aggregate status counts (ok vs not_found/private/invalid_link/failed), videoQuality distribution (1080p/720p/540p), total duration, likes (diggCount), comments, shares, saves (collectCount), top hashtags, and per-creator totals.",
    annotations: TOOL_ANNOTATIONS,
    inputSchema: {
      type: "object",
      properties: SHARED_PROPERTIES,
      required: ["videoUrls"],
      additionalProperties: false,
    },
  },
];

export function normalizeVideoUrls(raw) {
  if (!Array.isArray(raw)) {
    throw new Error("videoUrls must be a non-empty array of Douyin URLs, share links, share messages, or numeric IDs");
  }
  if (raw.length > MAX_VIDEO_URLS) {
    throw new Error(`videoUrls supports at most ${MAX_VIDEO_URLS} entries per call`);
  }
  const cleaned = raw.map((item) => String(item ?? "").trim()).filter(Boolean);
  if (cleaned.length === 0) {
    throw new Error("videoUrls must contain at least one non-empty Douyin link or post ID");
  }
  return cleaned;
}

export function buildScrapePayload(args = {}, overrides = {}) {
  const videoUrls = normalizeVideoUrls(args.videoUrls);
  const includeComments =
    overrides.includeComments !== undefined
      ? Boolean(overrides.includeComments)
      : args.includeComments === undefined
        ? false
        : Boolean(args.includeComments);
  const includeAuthorDetails =
    overrides.includeAuthorDetails !== undefined
      ? Boolean(overrides.includeAuthorDetails)
      : args.includeAuthorDetails === undefined
        ? false
        : Boolean(args.includeAuthorDetails);

  return {
    videoUrls,
    includeComments,
    includeAuthorDetails,
  };
}

export function buildApifyUrl(maxTotalChargeUsd) {
  const params = new URLSearchParams({ clean: "true", format: "json" });
  if (maxTotalChargeUsd !== undefined && maxTotalChargeUsd !== null && maxTotalChargeUsd !== "") {
    const cap = Number(maxTotalChargeUsd);
    if (!Number.isFinite(cap) || cap < 0.01 || cap > 100) {
      throw new Error("maxTotalChargeUsd must be between 0.01 and 100");
    }
    params.set("maxTotalChargeUsd", String(cap));
  }
  return `${APIFY_SYNC_URL}?${params.toString()}`;
}

export async function callApifyActor(payload, options = {}) {
  const token = (options.token ?? process.env.APIFY_TOKEN ?? "").trim();
  if (!token) {
    throw new Error(
      "APIFY_TOKEN environment variable is required. Get a token at https://console.apify.com/settings/integrations"
    );
  }
  const fetchImpl = options.fetchImpl ?? globalThis.fetch;
  const url = buildApifyUrl(options.maxTotalChargeUsd);
  const response = await fetchImpl(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
      Accept: "application/json",
    },
    body: JSON.stringify(payload),
  });
  const text = await response.text();
  if (!response.ok) throw new Error(`Apify API error HTTP ${response.status}: ${text.slice(0, 300)}`);
  const parsed = JSON.parse(text);
  if (!Array.isArray(parsed)) throw new Error("Unexpected Apify dataset response: expected JSON array");
  return parsed.filter((row) => row && typeof row === "object" && (row.status || row.id || row.videoUrl));
}

export function extractAudioRows(rows) {
  return rows.map((row) => {
    const music = row.musicMeta && typeof row.musicMeta === "object" ? row.musicMeta : {};
    const author = row.authorMeta && typeof row.authorMeta === "object" ? row.authorMeta : {};
    return {
      status: row.status ?? "unknown",
      statusReason: row.statusReason ?? null,
      id: row.id ?? null,
      url: row.url ?? null,
      type: row.type ?? null,
      authorName: author.name ?? null,
      authorUsername: author.customUsername || author.username || null,
      durationSeconds: row.durationSeconds ?? null,
      audioUrl: row.audioUrl ?? music.playUrl ?? null,
      musicId: music.id ?? null,
      musicTitle: music.title ?? null,
      musicAuthor: music.author ?? null,
      isOriginalSound: music.isOriginal ?? null,
      musicDurationSeconds: music.duration ?? null,
      text: row.text ?? null,
      hashtags: Array.isArray(row.hashtags) ? row.hashtags.map((h) => h?.name).filter(Boolean) : [],
      createDate: row.createDate ?? null,
    };
  });
}

export function extractCommentsAndCreatorRows(rows) {
  return rows.map((row) => {
    const author = row.authorMeta && typeof row.authorMeta === "object" ? row.authorMeta : {};
    const stats = row.statistics && typeof row.statistics === "object" ? row.statistics : {};
    const comments = Array.isArray(row.topComments) ? row.topComments : [];
    return {
      status: row.status ?? "unknown",
      statusReason: row.statusReason ?? null,
      id: row.id ?? null,
      url: row.url ?? null,
      type: row.type ?? null,
      createDate: row.createDate ?? null,
      text: row.text ?? null,
      statistics: {
        diggCount: stats.diggCount ?? 0,
        commentCount: stats.commentCount ?? 0,
        shareCount: stats.shareCount ?? 0,
        collectCount: stats.collectCount ?? 0,
        downloadCount: stats.downloadCount ?? 0,
      },
      authorMeta: {
        id: author.id ?? null,
        name: author.name ?? null,
        username: author.username ?? null,
        customUsername: author.customUsername ?? null,
        verified: Boolean(author.verified),
        verificationReason: author.verificationReason ?? null,
        mplatformFollowersCount: author.mplatformFollowersCount ?? null,
        followingCount: author.followingCount ?? null,
        awemeCount: author.awemeCount ?? null,
        totalLikesReceived: author.totalLikesReceived ?? null,
        region: author.region ?? null,
        url: author.url ?? null,
      },
      topCommentsCount: comments.length,
      topComments: comments,
    };
  });
}

export function summarizeVideos(rows, query = {}) {
  const statusCounts = {};
  const qualityCounts = {};
  const hashtagCounts = {};
  const byCreator = new Map();
  let totalDurationSeconds = 0;
  let totalLikes = 0;
  let totalComments = 0;
  let totalShares = 0;
  let totalSaves = 0;
  let totalDownloads = 0;

  for (const row of rows) {
    const status = String(row.status ?? "unknown");
    statusCounts[status] = (statusCounts[status] ?? 0) + 1;

    if (row.videoQuality) {
      const q = String(row.videoQuality);
      qualityCounts[q] = (qualityCounts[q] ?? 0) + 1;
    }

    const duration = Number(row.durationSeconds ?? 0) || 0;
    const stats = row.statistics && typeof row.statistics === "object" ? row.statistics : {};
    const likes = Number(stats.diggCount ?? 0) || 0;
    const comments = Number(stats.commentCount ?? 0) || 0;
    const shares = Number(stats.shareCount ?? 0) || 0;
    const saves = Number(stats.collectCount ?? 0) || 0;
    const downloads = Number(stats.downloadCount ?? 0) || 0;

    totalDurationSeconds += duration;
    totalLikes += likes;
    totalComments += comments;
    totalShares += shares;
    totalSaves += saves;
    totalDownloads += downloads;

    if (Array.isArray(row.hashtags)) {
      for (const tag of row.hashtags) {
        const tagName = String(tag?.name ?? "").trim();
        if (tagName) hashtagCounts[tagName] = (hashtagCounts[tagName] ?? 0) + 1;
      }
    }

    const author = row.authorMeta && typeof row.authorMeta === "object" ? row.authorMeta : {};
    const creatorKey = String(author.id ?? author.customUsername ?? author.username ?? "unknown").trim() || "unknown";
    if (!byCreator.has(creatorKey)) {
      byCreator.set(creatorKey, {
        authorId: author.id ?? null,
        name: author.name ?? null,
        username: author.customUsername || author.username || null,
        verified: Boolean(author.verified),
        mplatformFollowersCount: author.mplatformFollowersCount ?? null,
        totalRows: 0,
        okRows: 0,
        totalLikes: 0,
        totalComments: 0,
        totalShares: 0,
        totalSaves: 0,
      });
    }
    const bucket = byCreator.get(creatorKey);
    bucket.totalRows += 1;
    if (status === "ok") bucket.okRows += 1;
    bucket.totalLikes += likes;
    bucket.totalComments += comments;
    bucket.totalShares += shares;
    bucket.totalSaves += saves;
  }

  const topHashtags = Object.entries(hashtagCounts)
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
    .slice(0, 15)
    .map(([name, count]) => ({ name, count }));

  const sampleVideos = rows.slice(0, 5).map((r) => ({
    status: r.status ?? null,
    id: r.id ?? null,
    url: r.url ?? null,
    type: r.type ?? null,
    authorName: r.authorMeta?.name ?? null,
    durationSeconds: r.durationSeconds ?? null,
    videoQuality: r.videoQuality ?? null,
    diggCount: r.statistics?.diggCount ?? null,
    commentCount: r.statistics?.commentCount ?? null,
    shareCount: r.statistics?.shareCount ?? null,
    collectCount: r.statistics?.collectCount ?? null,
    videoUrl: r.videoUrl ?? null,
    audioUrl: r.audioUrl ?? null,
    createDate: r.createDate ?? null,
  }));

  return {
    actor: ACTOR_URL,
    query,
    totalRows: rows.length,
    okCount: statusCounts.ok ?? 0,
    notFoundCount: statusCounts.not_found ?? 0,
    privateCount: statusCounts.private ?? 0,
    invalidLinkCount: statusCounts.invalid_link ?? 0,
    failedCount: statusCounts.failed ?? 0,
    statusCounts,
    qualityCounts,
    totalDurationSeconds: Math.round(totalDurationSeconds * 100) / 100,
    totalLikes,
    totalComments,
    totalShares,
    totalSaves,
    totalDownloads,
    topHashtags,
    creatorCount: byCreator.size,
    creators: Array.from(byCreator.values()),
    sampleVideos,
  };
}

export async function handleToolCall(name, args = {}, options = {}) {
  if (name === "download_douyin_videos") {
    const payload = buildScrapePayload(args);
    const items = await callApifyActor(payload, { ...options, maxTotalChargeUsd: args.maxTotalChargeUsd });
    return { actor: ACTOR_URL, query: payload, count: items.length, items };
  }
  if (name === "extract_douyin_audio") {
    const payload = buildScrapePayload(args, { includeComments: false, includeAuthorDetails: false });
    const raw = await callApifyActor(payload, { ...options, maxTotalChargeUsd: args.maxTotalChargeUsd });
    const tracks = extractAudioRows(raw);
    return { actor: ACTOR_URL, query: payload, count: tracks.length, tracks };
  }
  if (name === "fetch_douyin_comments_and_creator") {
    const payload = buildScrapePayload(args, {
      includeComments: args.includeComments === undefined ? true : Boolean(args.includeComments),
      includeAuthorDetails: args.includeAuthorDetails === undefined ? true : Boolean(args.includeAuthorDetails),
    });
    const raw = await callApifyActor(payload, { ...options, maxTotalChargeUsd: args.maxTotalChargeUsd });
    const posts = extractCommentsAndCreatorRows(raw);
    return { actor: ACTOR_URL, query: payload, count: posts.length, posts };
  }
  if (name === "summarize_douyin_videos") {
    const payload = buildScrapePayload(args);
    const raw = await callApifyActor(payload, { ...options, maxTotalChargeUsd: args.maxTotalChargeUsd });
    return summarizeVideos(raw, payload);
  }
  throw new Error(`Unknown tool: ${name}`);
}

export async function handleRpcMessage(msg, options = {}) {
  if (!msg || msg.jsonrpc !== "2.0" || typeof msg.method !== "string") {
    return { jsonrpc: "2.0", id: msg?.id ?? null, error: { code: -32600, message: "Invalid JSON-RPC 2.0 request" } };
  }
  if (msg.id === undefined) return null;
  try {
    if (msg.method === "initialize") {
      return {
        jsonrpc: "2.0",
        id: msg.id,
        result: {
          protocolVersion: PROTOCOL_VERSION,
          capabilities: { tools: {} },
          serverInfo: { name: SERVER_NAME, version: SERVER_VERSION },
        },
      };
    }
    if (msg.method === "ping") return { jsonrpc: "2.0", id: msg.id, result: {} };
    if (msg.method === "tools/list") return { jsonrpc: "2.0", id: msg.id, result: { tools: TOOLS } };
    if (msg.method === "tools/call") {
      const data = await handleToolCall(msg.params?.name, msg.params?.arguments ?? {}, options);
      return {
        jsonrpc: "2.0",
        id: msg.id,
        result: {
          content: [{ type: "text", text: JSON.stringify(data, null, 2) }],
          structuredContent: data,
          isError: false,
        },
      };
    }
    return { jsonrpc: "2.0", id: msg.id, error: { code: -32601, message: `Method not found: ${msg.method}` } };
  } catch (err) {
    if (msg.method === "tools/call") {
      return {
        jsonrpc: "2.0",
        id: msg.id,
        result: { content: [{ type: "text", text: `Error: ${err.message}` }], isError: true },
      };
    }
    return { jsonrpc: "2.0", id: msg.id, error: { code: -32603, message: err.message } };
  }
}

function startStdioServer() {
  const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
  rl.on("line", async (line) => {
    const trimmed = line.trim();
    if (!trimmed) return;
    let parsed;
    try {
      parsed = JSON.parse(trimmed);
    } catch {
      process.stdout.write(
        JSON.stringify({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "Parse error" } }) + "\n"
      );
      return;
    }
    const response = await handleRpcMessage(parsed);
    if (response !== null) process.stdout.write(JSON.stringify(response) + "\n");
  });
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  startStdioServer();
}
