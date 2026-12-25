import json
import pathlib
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "python"))

import douyin_video_scraper_apify_mcp as mcp  # noqa: E402

SAMPLE_PATH = REPO_ROOT / "examples" / "live-sample-videos.json"


class TestDouyinVideoScraperPythonMcp(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sample_rows = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))

    def test_sample_dataset_shape(self) -> None:
        self.assertGreaterEqual(len(self.sample_rows), 1)
        row = self.sample_rows[0]
        self.assertEqual(row["status"], "ok")
        self.assertEqual(row["id"], "7721926200691641626")
        self.assertEqual(row["type"], "video")
        self.assertEqual(row["videoQuality"], "1080p")
        self.assertTrue(row["videoUrl"].startswith("https://"))
        self.assertTrue(row["audioUrl"].endswith(".mp3"))
        self.assertEqual(row["authorMeta"]["mplatformFollowersCount"], 6711000)

    def test_initialize_and_tools_list(self) -> None:
        init = mcp.handle_rpc_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(init["result"]["serverInfo"]["name"], mcp.SERVER_NAME)
        listed = mcp.handle_rpc_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        names = [t["name"] for t in listed["result"]["tools"]]
        self.assertEqual(
            names,
            [
                "download_douyin_videos",
                "extract_douyin_audio",
                "fetch_douyin_comments_and_creator",
                "summarize_douyin_videos",
            ],
        )

    def test_payload_validation(self) -> None:
        payload = mcp.build_scrape_payload(
            {"videoUrls": ["https://www.douyin.com/video/7721926200691641626"], "includeComments": True}
        )
        self.assertEqual(payload["videoUrls"], ["https://www.douyin.com/video/7721926200691641626"])
        self.assertTrue(payload["includeComments"])
        self.assertFalse(payload["includeAuthorDetails"])
        with self.assertRaises(ValueError):
            mcp.build_scrape_payload({})
        with self.assertRaises(ValueError):
            mcp.build_scrape_payload({"videoUrls": []})
        with self.assertRaises(ValueError):
            mcp.build_scrape_payload({"videoUrls": ["7721926200691641626"] * 21})

    def test_summarize_and_audio_tool_calls(self) -> None:
        calls = []

        def fake_post(url: str, headers: dict[str, str], body: bytes) -> tuple[int, str]:
            calls.append((url, headers, json.loads(body.decode("utf-8"))))
            return 200, json.dumps(self.sample_rows)

        resp = mcp.handle_rpc_message(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "summarize_douyin_videos",
                    "arguments": {
                        "videoUrls": ["7721926200691641626"],
                        "maxTotalChargeUsd": 0.15,
                    },
                },
            },
            token="test-token",
            http_post=fake_post,
        )
        self.assertFalse(resp["result"]["isError"])
        data = resp["result"]["structuredContent"]
        self.assertEqual(data["okCount"], len(self.sample_rows))
        self.assertGreaterEqual(data["totalLikes"], 755)
        self.assertEqual(data["qualityCounts"]["1080p"], len(self.sample_rows))
        self.assertIn("maxTotalChargeUsd=0.15", calls[0][0])

        audio = mcp.handle_tool_call(
            "extract_douyin_audio",
            {"videoUrls": ["7721926200691641626"]},
            token="test-token",
            http_post=fake_post,
        )
        self.assertEqual(audio["count"], len(self.sample_rows))
        self.assertEqual(audio["tracks"][0]["id"], "7721926200691641626")
        self.assertTrue(audio["tracks"][0]["audioUrl"].endswith(".mp3"))

        enriched = mcp.handle_tool_call(
            "fetch_douyin_comments_and_creator",
            {"videoUrls": ["7721926200691641626"]},
            token="test-token",
            http_post=fake_post,
        )
        self.assertTrue(enriched["query"]["includeComments"])
        self.assertTrue(enriched["query"]["includeAuthorDetails"])
        self.assertEqual(enriched["posts"][0]["authorMeta"]["mplatformFollowersCount"], 6711000)

    def test_manifests_and_hygiene(self) -> None:
        server_json = json.loads((REPO_ROOT / "server.json").read_text(encoding="utf-8"))
        self.assertEqual(server_json["name"], "io.github.benthepythondev00/douyin-video-scraper")
        self.assertEqual(server_json["websiteUrl"], mcp.ACTOR_URL)
        schema = json.loads((REPO_ROOT / "schema.jsonld").read_text(encoding="utf-8"))
        self.assertEqual(schema["@context"], "https://schema.org")
        self.assertEqual(schema["@graph"][0]["@type"], "SoftwareSourceCode")
        glama = json.loads((REPO_ROOT / "glama.json").read_text(encoding="utf-8"))
        self.assertIn("benthepythondev00", glama["maintainers"])


if __name__ == "__main__":
    unittest.main()
