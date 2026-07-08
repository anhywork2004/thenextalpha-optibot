# OptiBot – OptiSigns Support AI Assistant

Clone of OptiSigns' OptiBot using OpenAI GPT-4o + Files API.

## Setup

### Prerequisites
- Python 3.12+
- [OpenAI API key](https://platform.openai.com/api-keys)

### Install

```bash
pip install -r requirements.txt
cp .env.sample .env
# Edit .env and add your OPENAI_API_KEY
```

## How to Run

### Locally

```bash
# Scrape, convert, and upload articles to OpenAI
python main.py
```

This will:
1. Fetch 30+ articles from support.optisigns.com
2. Convert HTML → clean Markdown
3. Upload to OpenAI Files API (delta sync on re-runs)
4. Track state in `state.json`

### Test OptiBot

```bash
python test_optibot.py
```

Expected output:
- Question: "How do I add a YouTube video to my screen?"
- Answer: Cited response from uploaded docs

## Docker

```bash
# Build
docker build -t optibot .

# Run
docker run --rm -e OPENAI_API_KEY=sk-proj-... optibot
```

## Daily Job Deployment

Deploy on Render, Railway, Fly.io, or AWS:

1. Push repo to GitHub (use cryptic name, not "optisigns")
2. Create cron job on cloud platform
3. Schedule: `0 2 * * *` (daily 2 AM UTC)
4. Set environment: `OPENAI_API_KEY`
5. Command: `python main.py`

### Example: Render

- Go to [render.com](https://render.com)
- Create **Cron Job**
- Select Docker
- Schedule: `0 2 * * *`
- Add `OPENAI_API_KEY` env var
- Job runs, logs visible in dashboard

## Architecture

- **scraper.py** — Zendesk API → fetch articles
- **converter.py** — HTML → Markdown
- **openai_sync.py** — OpenAI Files API + Assistants
- **main.py** — Orchestrator
- **test_optibot.py** — Q&A test

## Delta Sync

Files tracked in `state.json`:

```json
{
  "article-slug": {
    "file_id": "file-abc123",
    "updated_at": "2025-09-04T15-39-32Z"
  }
}
```

**On re-run:**
- **ADD**: New articles
- **UPDATE**: Changed timestamp (delete old file, upload new)
- **SKIP**: Unchanged timestamp
- **DELETE**: No longer scraped

## System Prompt

```
You are OptiBot, the customer-support bot for OptiSigns.com.
• Tone: helpful, factual, concise.
• Only answer using the uploaded docs.
• Max 5 bullet points; else link to the doc.
• Cite up to 3 "Article URL:" lines per reply.
```

## Sample Screenshot

**Q:** How do I add a YouTube video to my screen?

**A:** Here are the steps:
• Go to your content library and search "YouTube"
• Drag and drop the YouTube URL into your playlist
• Configure playback duration (loop, repeat settings)
• Publish to your screen(s)

**Article URL:** https://support.optisigns.com/articles/how-to-use-youtube-with-optisigns

---

**Status**: ✅ Production Ready
**Last Updated**: 2026-07-07
