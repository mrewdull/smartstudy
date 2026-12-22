"""SmartStudy API: account authentication and optional AI endpoints."""
import os, sqlite3, hashlib, hmac, secrets, time
from pathlib import Path
import httpx
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = os.getenv("DATABASE_PATH", str(BASE_DIR / "smartstudy.db"))
TOKEN_SECRET = os.getenv("TOKEN_SECRET", "")
if not TOKEN_SECRET:
    # Generate a local-development secret. Set TOKEN_SECRET in Render for stable sessions.
    TOKEN_SECRET = secrets.token_urlsafe(48)

app = FastAPI(title="SmartStudy API", version="2.0")
allowed = [x.strip() for x in os.getenv("ALLOWED_ORIGINS", "https://mrewdull.github.io").split(",") if x.strip()]
app.add_middleware(CORSMiddleware, allow_origins=allowed, allow_methods=["GET", "POST", "OPTIONS"], allow_headers=["Authorization", "Content-Type"])


def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            class_level TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )""")

init_db()


def password_hash(password: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000).hex()


def make_token(user_id: int) -> str:
    # Compact signed token: user_id.expiry.signature
    expiry = int(time.time()) + 60 * 60 * 24 * 7
    payload = f"{user_id}.{expiry}"
    sig = hmac.new(TOKEN_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def current_user(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Please log in to continue.")
    try:
        uid_s, expiry_s, signature = authorization[7:].split(".")
        payload = f"{uid_s}.{expiry_s}"
        expected = hmac.new(TOKEN_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, expected) or int(expiry_s) < int(time.time()):
            raise ValueError("invalid token")
        with db() as con:
            row = con.execute("SELECT id, username, class_level FROM users WHERE id=?", (int(uid_s),)).fetchone()
        if not row:
            raise ValueError("missing user")
        return dict(row)
    except Exception:
        raise HTTPException(status_code=401, detail="Your session has expired. Please log in again.")


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(min_length=8, max_length=128)
    class_level: str = Field(pattern=r"^(6|7|8|9|10|11|12)$")

class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=32)
    password: str = Field(min_length=1, max_length=128)

class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    class_level: str = "10"

class GenerateRequest(BaseModel):
    class_level: str = "10"
    subject: str
    topic: str
    difficulty: str = "Medium"
    count: int = 5

@app.get("/api/health")
def health():
    return {"status": "ok", "ai_configured": bool(os.getenv("OPENAI_API_KEY")), "auth": "enabled"}

@app.post("/api/auth/register")
def register(req: RegisterRequest):
    username = req.username.strip()
    salt = secrets.token_bytes(16)
    hashed = password_hash(req.password, salt)
    try:
        with db() as con:
            cur = con.execute("INSERT INTO users(username,password_hash,salt,class_level) VALUES(?,?,?,?)",
                              (username, hashed, salt.hex(), req.class_level))
            uid = cur.lastrowid
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="That username is already taken. Please choose another.")
    return {"token": make_token(uid), "user": {"username": username, "class_level": req.class_level}}

@app.post("/api/auth/login")
def login(req: LoginRequest):
    with db() as con:
        row = con.execute("SELECT * FROM users WHERE username=? COLLATE NOCASE", (req.username.strip(),)).fetchone()
    if not row or not hmac.compare_digest(password_hash(req.password, bytes.fromhex(row["salt"])), row["password_hash"]):
        raise HTTPException(status_code=401, detail="Incorrect username or password.")
    return {"token": make_token(row["id"]), "user": {"username": row["username"], "class_level": row["class_level"]}}

@app.get("/api/auth/me")
def me(user=Depends(current_user)):
    return {"username": user["username"], "class_level": user["class_level"]}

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
    return response.json()["choices"][0]["message"]["content"]

@app.post("/api/ai/chat")
async def chat(req: ChatRequest, user=Depends(current_user)):
    answer = await ask_ai(f"The student is in Class {user['class_level']}. Explain this question at their level: {req.question}")
    return {"answer": answer}

@app.post("/api/ai/generate")
async def generate(req: GenerateRequest, user=Depends(current_user)):
    count = max(1, min(req.count, 20))
    prompt = (f"Create {count} original multiple-choice questions for a Class {user['class_level']} student. "
              f"Subject: {req.subject}. Topic: {req.topic}. Difficulty: {req.difficulty}. "
              'Return ONLY valid JSON: {"questions":[{"question":"...","options":["...","...","...","..."],"correct_index":0,"explanation":"..."}]}. '
              "Ensure exactly four options and one unambiguous correct answer per question.")
    return {"result": await ask_ai(prompt)}
