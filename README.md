# YouTube Scraper

Fetch YouTube videos, Shorts, live streams, and channel metadata through the hosted Actor. The Python, Node.js, curl, n8n, and MCP examples call [`deepmine/youtube-scraper`](https://apify.com/deepmine/youtube-scraper) on Apify.

**GitHub topics:** `apify` `apify-actor` `web-scraping` `youtube-scraper` `youtube-api` `youtube-data` `youtube-transcript` `youtube-shorts` `ai-agents` `mcp` `n8n`

<!-- price-sync: actor=deepmine/youtube-scraper -->
> **All-in price, checked December 15, 2026:** [YouTube Scraper](https://apify.com/deepmine/youtube-scraper) costs $0.25 on Free and $0.19 on Business per 1,000 videos, native subtitles included, with no start fee.
>
> For comparison, `streamers/youtube-scraper` lists $4.00 on Free and $2.40 on Business per 1,000 results.
>
> **Running 100k+ rows a month?** Email [enterprise@preternix.com](mailto:enterprise@preternix.com) for a free 1,000-row side-by-side test and a Business plan cost projection.

## Copy-paste quickstart

Each snippet runs [YouTube Scraper](https://apify.com/deepmine/youtube-scraper) by its permanent Actor ID, `5VwXmeTWZgeo0fxXf`, which stays the same even if the Actor is renamed. `maxTotalChargeUsd` stops the run at $0.05, well above what this small test costs at the price above.

Copy your `APIFY_TOKEN` from the [Apify integrations settings](https://console.apify.com/settings/integrations) first.

**Python** (`pip install "apify-client>=3"`)

```python
import os
from decimal import Decimal

from apify_client import ApifyClient

client = ApifyClient(os.environ["APIFY_TOKEN"])
run = client.actor("5VwXmeTWZgeo0fxXf").call(  # YouTube Scraper
    run_input={
        "searchQueries": ["sourdough starter tutorial"],
        "maxResults": 10,
    },
    max_total_charge_usd=Decimal("0.05"),
)
for item in client.dataset(run.default_dataset_id).iterate_items():
    print(item)
```

**Node.js or TypeScript** (`npm install apify-client`, save as `quickstart.mjs` or `quickstart.ts`)

```typescript
import { ApifyClient } from 'apify-client';

const client = new ApifyClient({ token: process.env.APIFY_TOKEN });
const run = await client.actor('5VwXmeTWZgeo0fxXf').call( // YouTube Scraper
  {
    searchQueries: ['sourdough starter tutorial'],
    maxResults: 10,
  },
  { maxTotalChargeUsd: 0.05 },
);
const { items } = await client.dataset(run.defaultDatasetId).listItems();
console.log(items);
```

**cURL** (waits for the run, then prints the dataset as JSON)

```bash
curl -sS -X POST "https://api.apify.com/v2/acts/5VwXmeTWZgeo0fxXf/run-sync-get-dataset-items?maxTotalChargeUsd=0.05" \
  -H "Authorization: Bearer $APIFY_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"searchQueries":["sourdough starter tutorial"],"maxResults":10}'
```

Ready inputs in [examples/presets](examples/presets), each checked against the Actor's input schema on December 15, 2026:

- [`quickstart.json`](examples/presets/quickstart.json): the input above, 10 videos for one search.
- [`channel-latest-videos.json`](examples/presets/channel-latest-videos.json): the 20 newest videos of one channel.
- [`videos-with-subtitles.json`](examples/presets/videos-with-subtitles.json): 10 videos with English subtitles as plain text.

The same ID is on the Actor's **API** tab in Apify Console. The name `deepmine/youtube-scraper` works too (`deepmine~youtube-scraper` in REST URLs).

## How it works

Use keyword search to collect videos by topic, or pass a channel URL to collect videos from a specific creator. The quick start requests regular videos only and leaves captions off.

The three command line examples run the Actor and print its default dataset as a JSON array. Apify stores the results under your account, so you can inspect the dataset later or pass the JSON to another program.

## Quick start

Set `APIFY_TOKEN` in your shell using a token from [Apify integrations](https://console.apify.com/settings/integrations). Run one command from the repository root. Each command starts a separate run.

| Client | Requirement | Command |
| --- | --- | --- |
| [Python](examples/python/run.py) | Python 3.10+ | `python3 examples/python/run.py` |
| [Node.js](examples/node/run.mjs) | Node.js 20+ | `node examples/node/run.mjs` |
| [curl](examples/curl/run.sh) | Bash and curl 7.55+ | `bash examples/curl/run.sh` |

Append `--dry-run` to print the input without a token or API call, or pass the path to your JSON input. For long jobs, use the [asynchronous runs API](https://docs.apify.com/api/v2/act-runs-post) and fetch the completed run's dataset. The synchronous endpoint waits up to 300 seconds.

## Actor input

The commands and n8n workflow use this [example input](examples/input.json):

```json
{
  "searchQueries": [
    "sourdough starter tutorial"
  ],
  "maxResults": 10,
  "maxResultsShorts": 0,
  "maxResultStreams": 0,
  "subtitlesMode": "NONE"
}
```

Find more options in the [hosted input form](https://apify.com/deepmine/youtube-scraper/input-schema). Set a small result limit while testing. Runs are billed under your Apify account.

## MCP for Claude Desktop and Cursor

These snippets launch the official [Apify MCP server](https://docs.apify.com/mcp) with `npx` and select this Actor as a tool. The MCP server requires Node.js 22 or later. Merge the `mcpServers` entry into the configuration for [Claude Desktop](mcp/claude_desktop_config.json) or [Cursor](mcp/cursor_mcp.json). Replace `YOUR_APIFY_TOKEN` in your local copy and restart the client.

Example prompt:

> Find up to 10 regular videos for sourdough starter tutorial. Return titles, URLs, view counts, and channels.

## n8n workflow

Import [workflow.json](n8n/workflow.json) in n8n. In the **Run Actor** HTTP Request node, create or select a **Header Auth** credential with name `Authorization` and value `Bearer YOUR_APIFY_TOKEN`, using your actual token. Run **Manual Trigger** to fetch the default dataset. Edit the JSON body to change the search.

## Output fields

This sample is a real dataset item from the November 27, 2026 benchmark, with only the fields below shown. Values vary by result.

```json
{
  "id": "-9Osn7JsP1Y",
  "type": "video",
  "title": "Easy Sourdough Starter Guide: Just Flour & Water!",
  "url": "https://www.youtube.com/watch?v=-9Osn7JsP1Y",
  "viewCount": 3381977,
  "durationSeconds": 482,
  "channelName": "Natashas Kitchen",
  "numberOfSubscribers": 4160000
}
```

| Field | Meaning |
| --- | --- |
| `id` | YouTube video ID. |
| `type` | Result type, such as `video`. |
| `title` | Video title. |
| `url` | Video watch URL. |
| `viewCount` | Observed view count. |
| `durationSeconds` | Running time in seconds. |
| `channelName` | Name of the publishing channel. |
| `numberOfSubscribers` | Subscriber count reported for the channel. |

See the [Actor page](https://apify.com/deepmine/youtube-scraper) for more fields. Apify datasets can also be exported as CSV or XLSX.

## Pricing

USD per 1,000 results or events, checked against [Apify pricing](https://apify.com/deepmine/youtube-scraper/pricing) on December 15, 2026 (UTC). The table uses the API's tier names. Your Apify account tier determines the rate.

| Event | FREE | BRONZE | SILVER | GOLD |
| --- | ---: | ---: | ---: | ---: |
| Base (videos) | $0.25 | $0.25 | $0.22 | $0.19 |

The video event covers a regular video, Short, or live stream. Requested subtitles are included when available. See the Store page for current rates.

## Benchmark

Historical Apify cloud measurements, November 27, 2026. One sourdough keyword search and one NASA channel browse. Both requested regular videos with subtitles off. The suite targeted 10 rows per case. Times are means for reported runs; field fill is the share of selected fields that had values. N/A means there was no measurement.

| Actor | Mean time | Field fill | Complete cases |
| --- | ---: | ---: | ---: |
| `deepmine/youtube-scraper` | 5.31 s | 88.2% | 2/2 |
| `streamers/youtube-scraper` | 31.91 s | 82.4% | 2/2 |
| `apidojo/youtube-scraper` | 9.48 s | 87.9% | 2/2 |

Inspect the [historical inputs](bench/cases.json) with `python3 bench/reproduce.py --dry-run`. Run `python3 bench/reproduce.py` to replay both inputs on the current build and measure wall time and row count. Replay starts two billable runs. Times and results can change as sources update.

## FAQ

### Do I need a YouTube Data API key?

No. These examples use an Apify API token.

### Can I pull Shorts without regular videos?

Set `maxResults` and `maxResultStreams` to zero. Set `maxResultsShorts` to the number you want per source.

### How do I download subtitles?

Set `subtitlesMode` to `ALWAYS_SUBTITLES` and select a `subtitlesLanguage`. Check `subtitlesStatus` to see whether captions were available.

### Can I search by channel or by keyword?

Put terms in `searchQueries`, or put channel URLs in `startUrls` as objects with a `url` field. The benchmark inputs demonstrate both.

### How much do 5,000 videos cost?

The video events cost $1.25 on BRONZE or $0.95 on GOLD. Requested subtitles are included when available.

## Local checks

Install `pytest` and `jsonschema`, then run `python3 -m pytest -q` with Node.js and Bash on your path. The tests use captured schema constraints and do not run the Actor. Set `COMPANION_CHECK_LIVE=1` to also compare the examples and pricing snapshot with public Apify metadata.

The companion code is available under the [MIT License](LICENSE).
