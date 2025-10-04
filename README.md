# Agent Sharing

A minimal framework for building and sharing AI agents with real-time streaming. This repo includes a slide deck (`AgentSharing.pdf`) and an example agent (Weather Agent).

## Features

These features reflect the included Weather Agent example.

- 🚀 Real-time streaming responses
- 🌤️ Weather tools: temperature, humidity, precipitation (by `location`)
- 🔍 Web search via Tavily
- ⚡ FastAPI backend, simple HTML/JS frontend

## Slides

- See the slide deck: `AgentSharing.pdf`

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set your API keys:
```bash
export OPENAI_API_KEY="your-openai-api-key"
export TAVILY_API_KEY="your-tavily-api-key"
```

Or create a `.env` file:
```
OPENAI_API_KEY=your-openai-api-key
TAVILY_API_KEY=your-tavily-api-key
```

Get your Tavily API key from: https://tavily.com

3. Run the application:
```bash
uvicorn app:app --reload
```

4. Open your browser and navigate to:
```
http://localhost:8000
```

## Usage (Weather Agent example)

- Enter a location (e.g., "Hà Nội", "Ho Chi Minh City, Vietnam")
- Ask: "nhiệt độ", "độ ẩm", or "lượng mưa"
- Responses stream live with units (°C, %RH, mm)

## Configuration (Weather Agent example)

Edit `config.py` to customize:
- `OPENAI_MODEL`: GPT model
- `SYSTEM_PROMPT`: system prompt
- `APP_TITLE`: page/app title

## API Endpoints (Weather Agent example)

- `GET /` - Chat interface
- `POST /api/chat` - Streaming chat with SSE

## Tech Stack (Weather Agent example)

- **Backend**: FastAPI, OpenAI Python SDK, Langchain Tavily
- **Frontend**: Vanilla JavaScript, HTML5, CSS3
- **Streaming**: Server-Sent Events (SSE)
- **Search**: Tavily Web Search API

## How It Works (Weather Agent example)

The agent streams tokens from OpenAI. When a weather tool is invoked, it builds a Tavily query from the provided `location` and streams the result back.

