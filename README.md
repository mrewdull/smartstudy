# SmartStudy — AI-Powered Student Learning Platform

A demonstration MVP for students in Classes 6–12.

## Features in this MVP
- Student account registration and username/password login
- Server-side password hashing (PBKDF2-SHA256) and signed, expiring login tokens
- Protected AI endpoints that require an authenticated student
- Student dashboard and subject/chapter navigation
- Sample study notes
- Timed multiple-choice practice tests
- Automatic scoring and explanations
- Browser-local attempt history and illustrative analytics
- AI tutor interface with a demo fallback
- Optional FastAPI backend for real AI API calls

## Run locally
1. Install Python 3.10 or later.
2. In this folder, run:
   ```bash
   pip install -r requirements.txt
   ```
3. Optional: configure an AI API key on the server (never in frontend code):
   - Windows PowerShell: `$env:OPENAI_API_KEY="your-key"`
   - macOS/Linux: `export OPENAI_API_KEY="your-key"`
4. Start the app:
   ```bash
   uvicorn server:app --reload
   ```
5. Open http://127.0.0.1:8000

The backend is required for account creation and login. Without an AI API key, AI-generated quiz creation and the live AI tutor are unavailable; built-in sample quizzes still work after login.

## Publish the frontend with GitHub Pages
1. Create a **public** GitHub repository named `smartstudy`.
2. Upload `index.html`, `README.md`, `server.py`, `requirements.txt`, and `.gitignore` to the repository root.
3. Open **Settings → Pages**.
4. Under **Build and deployment**, choose **Deploy from a branch**.
5. Select branch **main**, folder **/(root)**, then Save.
6. Wait for GitHub Pages to publish. The URL will look like:
   `https://YOUR-GITHUB-USERNAME.github.io/smartstudy/`

GitHub Pages hosts only the static frontend. Username/password login requires the separate backend below; after deployment, set the backend URL in `index.html` and republish the frontend.

## Deploy the authentication + AI backend on Render
1. Create a **Web Service** on Render and connect this repository.
2. Runtime: **Python**.
3. Build command: `pip install -r requirements.txt`.
4. Start command: `uvicorn server:app --host 0.0.0.0 --port $PORT`.
5. Add these Render environment variables:
   - `TOKEN_SECRET`: a long random secret (keep it private; changing it signs out existing sessions).
   - `ALLOWED_ORIGINS`: `https://mrewdull.github.io` (replace with your exact GitHub Pages origin if different).
   - `OPENAI_API_KEY`: optional; required only for live AI features.
   - `OPENAI_MODEL`: optional, defaults to `gpt-4o-mini`.
6. Deploy and copy the Render service URL, e.g. `https://your-service.onrender.com`.
7. In `index.html`, replace `https://YOUR-RENDER-SERVICE.onrender.com` in the `API_BASE` line with your real Render URL.
8. Commit the updated `index.html` to GitHub. GitHub Pages will republish automatically.

### Authentication behaviour
- Students choose **Create an account** once, using a unique username, a password of at least 8 characters, and their class (6–12).
- Returning students use **Log in** with the same username and password.
- Passwords are salted and hashed on the server; the original password is never saved in the database.
- The API issues a signed token valid for 7 days. The AI endpoints require that token.

### Data and deployment notes
- The SQLite database is stored at `smartstudy.db` by default. A Render instance with an ephemeral filesystem can lose accounts when the service is replaced/redeployed. For persistent student accounts, attach a persistent disk and set `DATABASE_PATH` to a path on that disk, or migrate to managed PostgreSQL before real use.
- Quiz attempts and progress are still stored in each browser's local storage; they are not yet synced to the account or shared across devices.
- This is an MVP authentication implementation, not a production-ready student identity system. Before real student/minor use, add HTTPS-only deployment, database backups, rate limiting, account recovery, abuse monitoring, privacy/consent controls, and a managed persistent database.

## Demo limitations — please disclose these accurately
- Authentication is an MVP implementation; complete production security and privacy review before real student use.
- Student data and quiz attempts are stored in browser local storage, not a shared server database.
- Sample questions and notes are illustrative.
- Analytics and recommendations are basic demonstrations.
- The AI endpoints require a valid provider API key and a deployed backend.
- Do not enter real student personal data. This is not ready for production use with minors.
