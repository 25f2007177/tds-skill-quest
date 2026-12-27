---
name: tds-video-search
description: Search official IIT Madras Tools in Data Science video transcripts and return relevant YouTube timestamps.
---

# TDS Video Search

Use this skill to find moments in official IIT Madras Tools in Data Science videos.

## Search API

The search API will be hosted at:

https://YOUR-RENDER-SERVICE.onrender.com

Send a GET request to:

/search?q=YOUR_SEARCH_QUERY&limit=5

Example:

/search?q=Google+Cloud+deployment&limit=5

The API returns JSON containing:
- question: the search query
- count: number of results
- results: matching transcript chunks
- each result includes title, video_id, timestamp_seconds, text, and youtube_url

## Instructions

1. Understand the user's question and identify its main technical concepts.
2. Search the transcript API using a concise query.
3. If needed, try a second query using relevant synonyms or related technical terms.
4. Examine the returned transcript text. Prefer results that actually discuss the requested topic.
5. Use the supplied YouTube URL and timestamp. Do not invent timestamps.
6. Return no more than five links, with the most relevant first.
7. If no relevant transcript is found, return an empty links array.

## Required response format

Return only valid JSON:

{
  "question": "the user's question",
  "links": [
    "https://www.youtube.com/watch?v=VIDEO_ID&t=123s"
  ]
}
