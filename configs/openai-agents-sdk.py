"""Connect OpenAI Agents SDK to the local Douyin Video Scraper MCP stdio server."""
import asyncio
import os
from agents import Agent, Runner
from agents.mcp import MCPServerStdio


async def main() -> None:
    token = os.environ["APIFY_TOKEN"]
    async with MCPServerStdio(
        params={
            "command": "node",
            "args": ["/ABSOLUTE/PATH/TO/apify-douyin-video-scraper-mcp/src/server.mjs"],
            "env": {"APIFY_TOKEN": token},
        }
    ) as server:
        agent = Agent(
            name="Douyin Video Analyst",
            instructions="Use the Douyin Video Scraper MCP tools to extract no-watermark Douyin MP4 links, MP3 audio tracks, top comments, and creator metadata.",
            mcp_servers=[server],
        )
        result = await Runner.run(
            agent,
            "Download https://www.douyin.com/video/7721926200691641626 and return id, authorMeta.name, videoQuality, videoUrl, audioUrl, and statistics.",
        )
        print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())
