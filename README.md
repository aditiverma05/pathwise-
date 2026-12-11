# AI-Powered Adaptive Curriculum & Assignment Generator

A full-stack web application built with **FastAPI**, **MongoDB**, **Groq (`openai/gpt-oss-120b`)**, and **React (Vite)**.

A learner enters a topic, learning goal, starting difficulty (`easy`, `medium`, or `hard`), and duration (`1–12` weeks). The backend generates a structured week-by-week curriculum, assignment, and 5-question multiple-choice quiz using the Groq API and stores it in MongoDB. After completing a week, the learner takes the auto-graded quiz (or enters a score), optionally ticks topics that felt hard, and submits feedback (`too_easy`, `just_right`, `too_hard`). Deterministic Python rules decide the next difficulty level, and the AI regenerates only the remaining weeks (revising any weak topics first). A plain-SVG Progress Dashboard tracks scores, level changes, and weak topics.

## Run this Windows workspace

From `D:\agentic\adaptive-curriculum`, run:

```powershell
npm.cmd --prefix frontend run build
..\venv\Scripts\python.exe run_local.py
```

Open http://127.0.0.1:8000 and create an account. Local mode starts the installed MongoDB Community Server on loopback port 27137 and stores data in `.local/mongo`. Keep this folder to retain local plans. Ctrl+C stops the app. Groq uses the key and optional `GROQ_MODEL` from `backend/.env`.

For the configured remote database, start FastAPI from the backend directory as described below. The same FastAPI process serves the compiled frontend. For frontend development use the Vite command below and its same-origin API proxy.

## Accounts and existing plans

Registration, login and logout use `/api/auth/register`, `/api/auth/login` and `/api/auth/logout` (POST). The browser receives a seven-day HTTP-only session cookie. GET `/api/auth/me` identifies the active account. Each plan belongs to its creator. Existing documents without an owner stay in MongoDB. After verifying ownership, a database administrator can assign their `owner` field to the registered email address in lowercase.

## API Endpoints

- `POST /api/plans` — Generate and save a new curriculum plan (quiz answer keys are stripped from responses).
- `GET /api/plans` — List saved plans (summary fields), newest first.
- `GET /api/plans/{plan_id}` — Get a full plan without quiz answer keys.
- `POST /api/plans/{plan_id}/weeks/{week}/quiz` — Submit 5 quiz answers (one attempt per week); grades in Python and returns score, weak topics, and one-time answer review.
- `POST /api/plans/{plan_id}/adapt` — Adapt remaining weeks using quiz score (or manual score), feedback, and optional `weak_topics`.
- `GET /api/plans/{plan_id}/progress` — Return weekly score series, level timeline, summary stats, and weak topic counts.
- `DELETE /api/plans/{plan_id}` — Delete a saved plan.

## Backend Setup

1. Navigate to `backend/`:
   ```bash
   cd backend
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # macOS/Linux:
   source venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env` and fill in your credentials:
   ```bash
   cp .env.example .env
   ```
   Required variables in `backend/.env`:
   - `GROQ_API_KEY`
   - `MONGODB_URI` (e.g., `mongodb://localhost:27017` or MongoDB Atlas URI)
   - `DB_NAME` (`adaptive_curriculum`)
   - `FRONTEND_ORIGIN` (`http://localhost:5173`)
5. Run the backend unit & API tests (uses `mongomock`, no internet or live MongoDB required):
   ```bash
   python -m pytest tests -q
   ```
6. Ensure MongoDB is running, then start the API server:
   ```bash
   uvicorn main:app --reload --port 8000
   ```

## Frontend Setup

1. Navigate to `frontend/`:
   ```bash
   cd frontend
   ```
2. Install packages:
   ```bash
   npm install
   ```
3. Optionally copy `.env.example` to `.env` if your backend runs on a non-default URL:
   ```bash
   cp .env.example .env
   ```
4. Start the development server:
   ```bash
   npm run dev
   ```
5. Open `http://localhost:5173` in your browser.
