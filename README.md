# FlightAgent ✈️

An AI-powered flight planning assistant that combines a DIY knowledge base with live flight search to help you find cheap flights. Supports both Chinese and English.

## Features

- **KB-backed strategy advice** — sourced from flight DIY blogs covering ExpertFlyer, ITA Matrix, fare rules, stopovers, open-jaws, booking classes, and more
- **Live flight search** — Google Flights via Serpapi (prices, routes, date flexibility)
- **Price analysis** — tells you if a price is low, typical, or high vs. historical range
- **Bilingual** — ask in Chinese or English, get answers in the same language
- **Chat UI** — clean web interface with multi-turn conversation support
- **API** — FastAPI backend with session-based multi-turn support

## Architecture

```text
kb_contents/*.md  →  ingest.py  →  ChromaDB (local vector store)
                                        ↓
User query (CN/EN)  →  agent.py  →  retrieve KB chunks
                                   ↓  (if route/dates detected)
                              flights.py → Serpapi Google Flights
                                   ↓
                              Claude API → synthesised answer
                                   ↓
                              api.py → FastAPI + Chat UI
```

## Setup

### 1. Clone and create a virtual environment

```bash
git clone <repo-url>
cd FlightAgent
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure API keys

```bash
cp .env.example .env
```

Edit `.env`:

```env
ANTHROPIC_API_KEY=sk-ant-...       # console.anthropic.com
SERPAPI_KEY=your_key               # serpapi.com (100 free searches/month)
```

### 4. Ingest the knowledge base

```bash
python ingest.py
```

Downloads the embedding model (~120MB, once only) and indexes the KB into ChromaDB.

### 5. Start the server

```bash
python api.py
```

Open **<http://localhost:8000>** for the chat UI, or **<http://localhost:8000/docs>** for the API.

## Usage

### Chat UI

Open `http://localhost:8000` in your browser. Ask questions in Chinese or English:

- `如何用ExpertFlyer查子舱位余票？`
- `What is an open-jaw ticket and how can I use it to save money?`
- `我想五月份从上海飞巴黎，有什么便宜的方式？`

### API

**Single question:**

```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "什么是停留？"}'
```

**Multi-turn (pass session_id from previous response):**

```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "能举个例子吗？", "session_id": "your-session-id"}'
```

**Re-ingest KB after adding new files:**

```bash
curl -X POST http://localhost:8000/ingest
```

## Project Structure

```text
FlightAgent/
├── kb_contents/        # Knowledge base markdown files (CN + EN)
├── kb/                 # ChromaDB storage (auto-generated)
├── static/
│   └── index.html      # Chat UI
├── config.py           # Settings and env vars
├── ingest.py           # Chunk → embed → store in ChromaDB
├── flights.py          # Serpapi Google Flights client (with disk cache)
├── agent.py            # Claude tool-use agent
├── api.py              # FastAPI server
├── requirements.txt
└── .env.example
```

## API Keys

| Service | Purpose | Free Tier |
| --- | --- | --- |
| [Anthropic](https://console.anthropic.com) | Claude LLM | Pay-as-you-go (~$1–3/mo for personal use) |
| [Serpapi](https://serpapi.com) | Google Flights search | 100 searches/month |

## Enabling Live Flight Search

Flight search is disabled by default to conserve Serpapi quota. To enable it, set in `agent.py`:

```python
FLIGHT_TOOLS_ENABLED = True
```
