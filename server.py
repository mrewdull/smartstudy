"""Optional SmartStudy backend. Keeps the AI API key on the server."""
import os
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

app = FastAPI(title="SmartStudy API", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

class ChatRequest(BaseModel):
    question: str
    class_level: str = "10"

class GenerateRequest(BaseModel):
    class_level: str = "10"
    subject: str
    topic: str
    difficulty: str = "Medium"
    count: int = 5

async def ask_ai(prompt: str) -> str:
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise HTTPException(status_code=503, detail="AI API is not configured. Set OPENAI_API_KEY on the server.")
    base = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    async with httpx.AsyncClient(timeout=45) as client:
        response = await client.post(base + "/chat/completions", headers={"Authorization": f"Bearer {key}"}, json={"model": model, "messages": [{"role": "system", "content": "You are SmartStudy, a patient and age-appropriate tutor for school students in classes 6–12. Explain accurately in simple language. If unsure, say so."}, {"role": "user", "content": prompt}], "temperature": 0.5})
    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail="AI provider returned an error. Check the server configuration and API account.")
    data = response.json()
    return data["choices"][0]["message"]["content"]

@app.get("/api/health")
def health():
    return {"status": "ok", "ai_configured": bool(os.getenv("OPENAI_API_KEY"))}

@app.post("/api/ai/chat")
async def chat(req: ChatRequest):
    answer = await ask_ai(f"The student is in Class {req.class_level}. Explain this question at their level: {req.question}")
    return {"answer": answer}

@app.post("/api/ai/generate")
async def generate(req: GenerateRequest):
    count = max(1, min(req.count, 20))
    prompt = (f"Create {count} original multiple-choice questions for a Class {req.class_level} student. "
              f"Subject: {req.subject}. Topic: {req.topic}. Difficulty: {req.difficulty}. "
              "Return ONLY valid JSON: {\"questions\":[{\"question\":\"...\",\"options\":[\"...\",\"...\",\"...\",\"...\"],\"correct_index\":0,\"explanation\":\"...\"}]}. "
              "Ensure exactly four options and one unambiguous correct answer per question.")
    raw = await ask_ai(prompt)
    return {"result": raw}

app.mount("/", StaticFiles(directory=".", html=True), name="static")
