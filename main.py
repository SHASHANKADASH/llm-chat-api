import json
from typing import Literal

from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from ollama import AsyncClient, Client
from pydantic import BaseModel, Field

OLLAMA_HOST = "http://192.168.1.2:11434"
SYSTEM_PROMPT = "You are a coding assistant. Code in java language."

app = FastAPI()
client = Client(
    host = OLLAMA_HOST,
)
async_client = AsyncClient(
    host = OLLAMA_HOST,
)

class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=1000)

class ChatReqest(BaseModel):
    messages: list[Message] = Field(min_length=1, max_length=30)
    temperature: float = Field(default=0.2, ge=0.0, le=1.5)

class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=1, max_legth=1000)
    temperature: float = Field(default=0.2, ge=0.0, le=1.5)

def sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"
    # return f"{data['content']}"

@app.get("/")
async def root():
    return {"name" : "John Doe"}


@app.post("/generate")
def generate(body: GenerateRequest):
    response = client.chat(
        model="qwen3:0.6b",
        messages=[{"role": "user", "content": body.prompt}],
        options={"temperature": body.temperature}
    )
    return {"response": response["message"]["content"]}

@app.post("/generate/stream")
def generate_stream(body: GenerateRequest, request: Request):
    async def event_generator():
        stream = await async_client.chat(
            model="qwen3:0.6b",
            messages=[{"role": "user", "content": body.prompt}],
            options={"temperature": body.temperature},
            stream=True
        )
        async for chunk in stream:
            if await request.is_disconnected():
                break
            content = chunk["message"]["content"]
            if content:
                yield sse("message", {"content": content})
        yield sse("done", {"content": ""})
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"},
    )

@app.post("/chat/stream")
async def chat_stream(body: ChatReqest, request: Request):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + [
        m.model_dump() for m in body.messages
    ]

    async def event_generator():
        stream = await async_client.chat(
            model="qwen-fast:latest",
            messages = messages,
            options={"temperature": body.temperature},
            stream=True
        )
        async for chunk in stream:
            if await request.is_disconnected():
                break
            content = chunk["message"]["content"]
            if content:
                yield sse("message", {"content": content})
        yield sse("done", {})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
