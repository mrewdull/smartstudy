# SmartStudy — AI-Powered Student Learning Platform

A demonstration MVP for students in Classes 6–12.

## Features in this MVP
- Demo student sign-in (name + class; no password or real authentication)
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

Without an API key, the AI tutor uses a clearly limited demo fallback and AI-generated quiz creation is unavailable. The built-in sample quiz still works.

## Publish the student-facing demo with GitHub Pages
1. Create a **public** GitHub repository named `smartstudy`.
2. Upload `index.html`, `README.md`, `server.py`, `requirements.txt`, and `.gitignore` to the repository root.
3. Open **Settings → Pages**.
4. Under **Build and deployment**, choose **Deploy from a branch**.
5. Select branch **main**, folder **/(root)**, then Save.
6. Wait for GitHub Pages to publish. The URL will look like:
   `https://YOUR-GITHUB-USERNAME.github.io/smartstudy/`

The GitHub Pages version supports the demo login, sample notes, quizzes, scoring, and browser-local progress. It does not run the Python backend.

## Optional: deploy the real AI backend on Render
1. Create a new **Web Service** on Render and connect this GitHub repository.
2. Use:
   - Runtime: Python
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn server:app --host 0.0.0.0 --port $PORT`
3. Add environment variable `OPENAI_API_KEY` in Render. Optionally add `OPENAI_MODEL`.
4. Deploy and copy the backend URL, for example `https://YOUR-SERVICE.onrender.com`.
5. In `index.html`, replace the first line inside the script:
   ```js
   const API_BASE = window.SMARTSTUDY_API_BASE || '';
   ```
   with:
   ```js
   const API_BASE = 'https://YOUR-SERVICE.onrender.com';
   ```
6. Commit and push the updated `index.html` to GitHub. GitHub Pages will republish automatically.

The backend currently allows cross-origin requests for this MVP. For production, restrict CORS to the actual website domain and add authentication, database persistence, rate limits, monitoring and privacy controls.

## Demo limitations — please disclose these accurately
- Login is a demonstration sign-in, not secure authentication.
- Student data and quiz attempts are stored in browser local storage, not a shared server database.
- Sample questions and notes are illustrative.
- Analytics and recommendations are basic demonstrations.
- The AI endpoints require a valid provider API key and a deployed backend.
- Do not enter real student personal data. This is not ready for production use with minors.
