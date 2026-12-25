import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import {
  ACTOR_URL,
  PROTOCOL_VERSION,
  SERVER_NAME,
  TOOLS,
  buildApifyUrl,
  buildScrapePayload,
  extractAudioRows,
  extractCommentsAndCreatorRows,
  handleRpcMessage,
  summarizeVideos,
} from "../src/server.mjs";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SAMPLE_PATH = path.resolve(__dirname, "../examples/live-sample-videos.json");
const SAMPLE_ROWS = JSON.parse(fs.readFileSync(SAMPLE_PATH, "utf-8"));

function mockFetch(rows = SAMPLE_ROWS) {
  const calls = [];
  const fetchImpl = async (url, init) => {
    calls.push({ url, init, body: JSON.parse(init.body) });
    return {
      ok: true,
      status: 200,
      text: async () => JSON.stringify(rows),
    };
  };
  return { fetchImpl, calls };
}

test("initialize and tools/list return four read-only tools", async () => {
  const init = await handleRpcMessage({ jsonrpc: "2.0", id: 1, method: "initialize", params: {} });
  assert.equal(init.result.protocolVersion, PROTOCOL_VERSION);
  assert.equal(init.result.serverInfo.name, SERVER_NAME);

  const listed = await handleRpcMessage({ jsonrpc: "2.0", id: 2, method: "tools/list", params: {} });
  assert.equal(listed.result.tools.length, 4);
  assert.deepEqual(
    listed.result.tools.map((t) => t.name),
    [
      "download_douyin_videos",
      "extract_douyin_audio",
      "fetch_douyin_comments_and_creator",
      "summarize_douyin_videos",
    ]
  );
  for (const tool of TOOLS) {
    assert.equal(tool.annotations.readOnlyHint, true);
    assert.equal(tool.annotations.destructiveHint, false);
  }
});

test("buildScrapePayload validates inputs, flags, and bounds", () => {
  const payload = buildScrapePayload({
    videoUrls: ["https://www.douyin.com/video/7721926200691641626", "7721933563012173083"],
    includeComments: true,
    includeAuthorDetails: true,
  });
  assert.deepEqual(payload, {
    videoUrls: ["https://www.douyin.com/video/7721926200691641626", "7721933563012173083"],
    includeComments: true,
    includeAuthorDetails: true,
  });

  assert.throws(() => buildScrapePayload({}), /non-empty/);
  assert.throws(() => buildScrapePayload({ videoUrls: [] }), /at least one/);
  assert.throws(() => buildScrapePayload({ videoUrls: Array(21).fill("7721926200691641626") }), /at most 20/);
  assert.match(buildApifyUrl(0.25), /maxTotalChargeUsd=0\.25/);
});

test("extract_douyin_audio returns MP3 audioUrl and musicMeta", async () => {
  const { fetchImpl, calls } = mockFetch();
  const resp = await handleRpcMessage(
    {
      jsonrpc: "2.0",
      id: 3,
      method: "tools/call",
      params: {
        name: "extract_douyin_audio",
        arguments: {
          videoUrls: ["7721926200691641626"],
          maxTotalChargeUsd: 0.1,
        },
      },
    },
    { token: "test-token", fetchImpl }
  );
  assert.equal(resp.result.isError, false);
  assert.equal(calls.length, 1);
  assert.equal(calls[0].body.includeComments, false);
  assert.equal(calls[0].body.includeAuthorDetails, false);
  assert.match(calls[0].url, /maxTotalChargeUsd=0\.1/);
  assert.equal(resp.result.structuredContent.count, SAMPLE_ROWS.length);
  assert.equal(resp.result.structuredContent.tracks[0].id, "7721926200691641626");
  assert.match(resp.result.structuredContent.tracks[0].audioUrl, /\.mp3/);
  assert.equal(extractAudioRows(SAMPLE_ROWS)[0].isOriginalSound, true);
});

test("fetch_douyin_comments_and_creator enables both enrichment switches by default", async () => {
  const { fetchImpl, calls } = mockFetch();
  const resp = await handleRpcMessage(
    {
      jsonrpc: "2.0",
      id: 4,
      method: "tools/call",
      params: {
        name: "fetch_douyin_comments_and_creator",
        arguments: { videoUrls: ["7721926200691641626"] },
      },
    },
    { token: "test-token", fetchImpl }
  );
  assert.equal(resp.result.isError, false);
  assert.equal(calls[0].body.includeComments, true);
  assert.equal(calls[0].body.includeAuthorDetails, true);
  const enriched = extractCommentsAndCreatorRows(SAMPLE_ROWS);
  assert.equal(enriched[0].authorMeta.mplatformFollowersCount, 6711000);
  assert.equal(enriched[0].authorMeta.verified, true);
});

test("summarize_douyin_videos aggregates live Douyin sample", () => {
  const summary = summarizeVideos(SAMPLE_ROWS, { videoUrls: ["7721926200691641626"] });
  assert.equal(summary.actor, ACTOR_URL);
  assert.equal(summary.totalRows, SAMPLE_ROWS.length);
  assert.equal(summary.okCount, SAMPLE_ROWS.length);
  assert.equal(summary.qualityCounts["1080p"], SAMPLE_ROWS.length);
  assert.ok(summary.totalLikes >= 755);
  assert.ok(summary.creatorCount >= 1);
});

test("tools/call returns isError when APIFY_TOKEN is missing", async () => {
  const resp = await handleRpcMessage(
    {
      jsonrpc: "2.0",
      id: 5,
      method: "tools/call",
      params: {
        name: "download_douyin_videos",
        arguments: { videoUrls: ["7721926200691641626"] },
      },
    },
    { token: "" }
  );
  assert.equal(resp.result.isError, true);
  assert.match(resp.result.content[0].text, /APIFY_TOKEN/);
});
