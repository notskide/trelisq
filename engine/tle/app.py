import asyncio
import json
import os
import signal
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

ROOT = Path(os.environ.get("TLE_ROOT", "/home/trelisq/trelisq-engine"))
MODEL_DIR = Path(os.environ.get("TLE_MODEL_DIR", str(ROOT / "models")))
BIN = Path(os.environ.get("TLE_LLAMA_SERVER", str(ROOT / "src/llama.cpp/build/bin/llama-server")))
PROMPT_DIR = Path(os.environ.get("TLE_PROMPT_DIR", str(ROOT / "config/prompts")))
PROJECT_INFO = Path(os.environ.get("TLE_PROJECT_INFO", str(ROOT / "config/project-info.txt")))
API_KEY = os.environ.get("TLE_API_KEY", "")
HOST = os.environ.get("TLE_BIND_HOST", "127.0.0.1")
PORT_SWIFT = int(os.environ.get("TLE_SWIFT_PORT", "9931"))
PORT_RAVEN = int(os.environ.get("TLE_RAVEN_PORT", "9932"))
CTX_SIZE = int(os.environ.get("TLE_CTX_SIZE", "4096"))
THREADS = int(os.environ.get("TLE_THREADS", "4"))
MAX_TOKENS = int(os.environ.get("TLE_MAX_TOKENS", "1024"))
STARTUP_TIMEOUT = float(os.environ.get("TLE_STARTUP_TIMEOUT", "240"))

MODELS = {
    "trelisq-swift": {"file": MODEL_DIR / "trelisq-swift.gguf", "prompt": PROMPT_DIR / "swift.txt", "port": PORT_SWIFT},
    "trelisq-raven": {"file": MODEL_DIR / "trelisq-raven.gguf", "prompt": PROMPT_DIR / "raven.txt", "port": PORT_RAVEN},
}
processes: dict[str, asyncio.subprocess.Process] = {}
request_tasks: dict[str, asyncio.Task] = {}
model_locks = {name: asyncio.Lock() for name in MODELS}
http = httpx.AsyncClient(timeout=httpx.Timeout(connect=10, read=None, write=30, pool=10))


class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    model: str
    messages: list[Message]
    max_tokens: int = Field(default=512, ge=1, le=MAX_TOKENS)
    temperature: float = Field(default=0.7, ge=0, le=2)
    stream: bool = False


def error(code: str, message: str, status: int):
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


def authorize(value: str | None):
    if not API_KEY:
        raise HTTPException(status_code=503, detail="TLE_API_KEY is not configured")
    if value != f"Bearer {API_KEY}":
        raise HTTPException(status_code=401, detail={"code": "AUTHENTICATION_FAILED", "message": "Authentication failed."})


def build_messages(model: str, messages: list[Message]):
    prompt = MODELS[model]["prompt"].read_text(encoding="utf-8")
    project = PROJECT_INFO.read_text(encoding="utf-8") if PROJECT_INFO.exists() else ""
    system = prompt + ("\n\nSHARED PROJECT CONTEXT\n" + project if project else "")
    result = [{"role": m.role, "content": m.content} for m in messages]
    if result and result[0]["role"] == "system":
        result[0]["content"] = system + "\n\nAdditional conversation instructions:\n" + result[0]["content"]
    else:
        result.insert(0, {"role": "system", "content": system})
    return result


async def start_model(model: str):
    async with model_locks[model]:
        cfg = MODELS[model]
        proc = processes.get(model)
        if proc and proc.returncode is None:
            return
        if not cfg["file"].is_file() or not BIN.is_file():
            raise RuntimeError("Model file or llama-server binary is missing")
        (ROOT / "logs").mkdir(parents=True, exist_ok=True)
        log = open(ROOT / "logs" / f"{model}.log", "ab", buffering=0)
        args = [
            str(BIN), "--model", str(cfg["file"]), "--alias", model,
            "--host", HOST, "--port", str(cfg["port"]),
            "--ctx-size", str(CTX_SIZE), "--parallel", "1",
            "--threads", str(THREADS), "--jinja",
        ]
        proc = await asyncio.create_subprocess_exec(
            *args, stdout=log, stderr=asyncio.subprocess.STDOUT, start_new_session=True
        )
        processes[model] = proc
        base = f"http://{HOST}:{cfg['port']}"
        deadline = time.monotonic() + STARTUP_TIMEOUT
        while time.monotonic() < deadline:
            if proc.returncode is not None:
                raise RuntimeError(f"{model} llama-server exited with code {proc.returncode}")
            try:
                response = await http.get(base + "/health", timeout=2)
                if response.status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            await asyncio.sleep(1)
        os.killpg(proc.pid, signal.SIGTERM)
        raise RuntimeError(f"{model} did not become ready in time")


async def stop_models():
    for proc in processes.values():
        if proc.returncode is None:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
    for proc in processes.values():
        if proc.returncode is None:
            try:
                await asyncio.wait_for(proc.wait(), timeout=10)
            except asyncio.TimeoutError:
                proc.kill()
    await http.aclose()


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not API_KEY:
        raise RuntimeError("TLE_API_KEY must be configured")
    missing = [name for name, cfg in MODELS.items() if not cfg["file"].is_file()]
    if missing:
        raise RuntimeError("Missing model files: " + ", ".join(missing))
    yield
    await stop_models()


app = FastAPI(title="Trelisq Inference Engine", version="1.0.0", lifespan=lifespan)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "tle"}


@app.get("/api/v1/models")
async def models(authorization: str | None = Header(default=None)):
    authorize(authorization)
    return {"models": [
        {"id": name, "available": cfg["file"].is_file() and bool(processes.get(name) and processes[name].returncode is None)}
        for name, cfg in MODELS.items()
    ]}


@app.post("/api/v1/chat")
async def chat(body: ChatRequest, request: Request, authorization: str | None = Header(default=None)):
    authorize(authorization)
    if body.model not in MODELS:
        return error("MODEL_NOT_FOUND", "The requested model does not exist.", 404)
    if not body.messages or any(m.role not in {"system", "user", "assistant"} for m in body.messages):
        return error("INVALID_REQUEST", "Provide messages using supported roles.", 400)
    request_id = "tle_" + uuid.uuid4().hex
    task = asyncio.current_task()
    if task:
        request_tasks[request_id] = task
    cfg = MODELS[body.model]
    base = f"http://{HOST}:{cfg['port']}"
    try:
        await start_model(body.model)
        payload = {
            "model": body.model, "messages": build_messages(body.model, body.messages),
            "max_tokens": min(body.max_tokens, MAX_TOKENS), "temperature": body.temperature,
            "stream": body.stream,
        }
        if body.stream:
            async def events():
                usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
                finish = "stop"
                try:
                    async with http.stream("POST", base + "/v1/chat/completions", json=payload) as upstream:
                        if upstream.status_code >= 400:
                            yield "event: error\ndata: " + json.dumps({"error": {"code": "GENERATION_FAILED", "message": "Model generation failed."}}) + "\n\n"
                            return
                        async for line in upstream.aiter_lines():
                            if await request.is_disconnected():
                                return
                            if not line.startswith("data: "):
                                continue
                            raw = line[6:]
                            if raw == "[DONE]":
                                continue
                            try:
                                chunk = json.loads(raw)
                            except json.JSONDecodeError:
                                continue
                            if chunk.get("usage"):
                                u = chunk["usage"]
                                usage = {k: int(u.get(k, 0)) for k in ("prompt_tokens", "completion_tokens", "total_tokens")}
                            choices = chunk.get("choices") or []
                            if choices:
                                choice = choices[0]
                                content = (choice.get("delta") or {}).get("content")
                                if content:
                                    yield "event: token\ndata: " + json.dumps({"text": content}, ensure_ascii=False) + "\n\n"
                                if choice.get("finish_reason"):
                                    finish = choice["finish_reason"]
                    yield "event: completed\ndata: " + json.dumps({"finish_reason": finish, "usage": usage}) + "\n\n"
                except asyncio.CancelledError:
                    raise
                except Exception:
                    yield "event: error\ndata: " + json.dumps({"error": {"code": "GENERATION_FAILED", "message": "Model generation failed."}}) + "\n\n"
                finally:
                    request_tasks.pop(request_id, None)
            return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Request-ID": request_id})
        response = await http.post(base + "/v1/chat/completions", json=payload)
        if response.status_code >= 400:
            return error("GENERATION_FAILED", "Model generation failed.", 502)
        data = response.json()
        choice = (data.get("choices") or [{}])[0]
        usage = data.get("usage") or {}
        message = choice.get("message") or {}
        return {
            "id": request_id, "model": body.model,
            "message": {"role": "assistant", "content": message.get("content", "")},
            "usage": {k: int(usage.get(k, 0)) for k in ("prompt_tokens", "completion_tokens", "total_tokens")},
            "finish_reason": choice.get("finish_reason") or "stop",
        }
    except RuntimeError as exc:
        return error("MODEL_UNAVAILABLE", str(exc), 503)
    except httpx.HTTPError:
        return error("GENERATION_FAILED", "Model generation failed.", 502)
    finally:
        if not body.stream:
            request_tasks.pop(request_id, None)


@app.post("/api/v1/chat/cancel")
async def cancel(body: dict[str, Any], authorization: str | None = Header(default=None)):
    authorize(authorization)
    request_id = body.get("request_id")
    if not isinstance(request_id, str) or not request_id.startswith("tle_"):
        return error("INVALID_REQUEST", "A valid request_id is required.", 400)
    task = request_tasks.get(request_id)
    if task and task is not asyncio.current_task():
        task.cancel()
        return {"cancelled": True, "request_id": request_id}
    return {"cancelled": False, "request_id": request_id}
