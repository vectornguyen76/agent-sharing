from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import json
from typing import AsyncGenerator

from config import settings
from agent import chat_agent

app = FastAPI(title=settings.APP_TITLE)
templates = Jinja2Templates(directory="templates")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Render the chat interface."""
    return templates.TemplateResponse(request=request, name="index.html")


class ChatRequest(BaseModel):
    message: str


@app.post("/api/chat", response_class=StreamingResponse)
async def streaming_chat(data: ChatRequest):
    """Stream chat response with tool support."""
    
    generator = chat_agent.stream_response(user_message=data.message)

    async def stream(stream_response: AsyncGenerator):
        async for item in stream_response:
            yield json.dumps(item)
            yield "\n"

    return StreamingResponse(stream(generator), media_type="text/event-stream")

