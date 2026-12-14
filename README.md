# Pathwise

**A study plan that adapts to you.** Pathwise combines React and Vite, FastAPI, MongoDB and Groq. Python grades quizzes and selects difficulty. Groq writes the learning materials. No additional runtime libraries were introduced for the redesign.

## Run the Windows workspace

From `D:\agentic\adaptive-curriculum`, with the existing environment and installed MongoDB Community Server:

```powershell
npm.cmd --prefix frontend run build
..\venv\Scripts\python.exe run_local.py
```

Open [Pathwise](http://127.0.0.1:8000). The launcher starts or reuses this project's loopback MongoDB on 27137. Data lives in `.local/mongo`. The built frontend and FastAPI share port 8000. Keep that data directory between runs. A database started by the launcher is stopped when that launcher exits normally.

For a fresh checkout, create a Python 3.12 environment, install `backend/requirements.txt`, and run `npm.cmd --prefix frontend ci`. Copy `backend/.env.example` to `backend/.env` only when creating a new configuration. The existing workspace already has its configuration.

For the configured external MongoDB, run `python -m uvicorn main:app --no-access-log --port 8000` from `backend` with the virtual environment activated. For frontend development, run `npm.cmd run dev` from `frontend`. Vite proxies `/api` to 127.0.0.1:8000. Development traffic and cookies should use one browser hostname consistently.

### Configuration

| Variable | Purpose |
|---|---|
| `GROQ_API_KEY` | Server-side provider credential for live generation |
| `GROQ_MODEL` | Defaults to `openai/gpt-oss-120b` |
| `AI_CALLS_PER_HOUR` | Per-user rolling-hour upstream request budget, default 15 |
| `MONGODB_URI`, `DB_NAME` | MongoDB connection and database name. Local launcher overrides only the URI |
| `FRONTEND_ORIGIN` | Comma-separated allowed browser origins for separate-origin development |
| `COOKIE_SECURE` | Set to 1 behind HTTPS. The loopback HTTP launcher works with 0 |
| `VITE_API_URL` | Optional frontend API base. Empty uses same origin |

Keep real credentials in the ignored backend environment file. Local-mode data is separate from any configured remote database.

### Demo data

From the backend directory while the local database is running:

```powershell
..\..\venv\Scripts\python.exe seed_demo.py --local
```

With an activated environment, `python seed_demo.py` uses the configured database instead. The script creates `demo@example.com` and prints a randomly generated password to the invoking terminal. It stores only the salt and password hash. It preserves an existing demo account on a repeated run. The two sample plans include a completed week, a graded quiz, adaptation history, activity, schedules and explanations. Seeding makes zero Groq requests.

## Pages

| URL | Use |
|---|---|
| `/`, `/how-it-works` | Landing, sample plan, FAQ and the actual Python rule table. Signed-in visitors to the landing page go to Today |
| `/login`, `/register`, `/logout` | Account access and session revocation |
| `/home` | Most recently updated unfinished plan, next incomplete week, stats, schedule, five recent events and achievements |
| `/library` | Search, level filter, recent/name/progress sorting, grid/list, progress rings and deletion |
| `/new` | Three-step builder. Choose English or Hindi, dates and study pace. Cancel stops the browser from waiting. A request already running on the server can finish and appear in the library |
| `/plans/:id` | Overview, Weeks, Progress and Settings. Learn, check off tasks, autosave notes, take graded or practice quizzes, adapt, preview a replacement week, rename, export, share or delete |
| `/plans/:id/print` | Answer-free print view for the browser's Save as PDF |
| `/progress` | Across-plan quiz trend, top weak topics, level history, achievements and 84 days of activity |
| `/settings` | Display name, password, theme, JSON data export and password-confirmed deletion |
| `/shared/:token` | Anonymous read-only curriculum outline |
| Other URLs | 404 page |

## Learning behavior

- The five-question graded attempt is locked after submission. The server compares indexes and returns the review and explanations. Unlimited practice opens after grading. Practice changes no saved result, activity, progress or adaptation decision.
- An explicit completion or a successful adaptation marks the week complete. A score alone does not. Historical adaptation records establish completion when migrating older plans. Ownerless plans require verified manual assignment.
- Feedback of “too hard” or a score below 50 lowers the level by one and requests revision. Otherwise a score of 80 or higher raises the level by one. The level stays within easy–hard. Selected or quiz-derived weak topics also request revision.
- Adaptation keeps the finished prefix. A later week containing learner work prevents replacement. Single-week regeneration holds one preview per user in server memory for ten minutes. Accept checks ownership, the original revision and graded/completed state. A server restart expires previews. This implementation targets the single-worker launcher.
- A schedule is optional. Calendar weeks start seven days apart and export as all-day events with an exclusive end date. Notes belong to their owner. A share response allowlists the title, week numbers, themes, topics and assignments with rubrics.
- Streaks use consecutive UTC dates with activity, allowing the previous day while today is still open. Achievements are computed from activity, quizzes, completion and adaptation history.
- Generation uses up to three weeks per upstream request. Each request, including retries, reserves a MongoDB quota slot. Unusable output is retried once per batch. A short provider retry interval can delay generation. The local quota returns HTTP 429 with `Retry-After`. A provider-side usage limit can still return HTTP 503.

## API reference

All plan operations require the current owner's session. Auth registration/login and reading an enabled share are public.

| Method | Path under `/api` | Result |
|---|---|---|
| POST | `/auth/register`, `/auth/login`, `/auth/logout` | Create account, start or revoke session |
| GET | `/auth/me` | Email and display name |
| POST / GET | `/plans` | Generate a plan / list owned plan summaries |
| GET / PATCH / DELETE | `/plans/{id}` | Read, rename, delete |
| GET | `/plans/{id}/progress` | Plan-specific scores, level timeline, completion and weak topics |
| POST | `/plans/{id}/adapt` | Adapt future weeks and mark the selected week completed |
| PATCH | `/plans/{id}/weeks/{week}` | Change any of task_done, status and notes |
| POST | `/plans/{id}/weeks/{week}/quiz` | Submit the one graded attempt |
| POST | `/plans/{id}/weeks/{week}/quiz/practice` | Ephemeral practice score and review |
| POST | `/plans/{id}/weeks/{week}/regenerate` | Generate a proposed week and opaque acceptance token |
| POST | `/plans/{id}/weeks/{week}/regenerate/accept` | Accept an unchanged, eligible preview |
| GET | `/plans/{id}/calendar.ics` | Download iCalendar, or HTTP 400 for an unscheduled plan |
| POST / DELETE | `/plans/{id}/share` | Enable or revoke a private share token |
| GET | `/shared/{token}` | Read public outline |
| GET | `/dashboard` | Across-plan statistics, schedule, activity, streak and achievements |
| PATCH / DELETE | `/account` | Set display name / delete account after password verification |
| POST | `/account/password` | Verify current password and set a new password |
| GET | `/account/export` | Download profile, sanitized owned plans and activity as JSON |

## Database design

| Collection | Stored fields and relationships |
|---|---|
| `users` | Normalized email as `_id`, unique `email`, optional `display_name` with a fallback, password `salt` and `hash` |
| `sessions` | Hashed opaque token as `_id`, user `email`, TTL-indexed `expires`. New HTTP-only cookie is `pathwise_session`. Sessions last seven days |
| `plans` | `owner` and indexed `owner_id` identify the user. Title, topic, goal, start/current levels, week count, history, timestamps. New scheduling fields are `start_date`, `days_per_week`, `hours_per_week` and `language` |
| Embedded weeks | Week number, theme, topics, difficulty, assignment, quiz and optional graded result. New fields are `task_done[]`, `status`, `completed_at`, `notes`, `resources[]` and each question's private `explanation`. Date range, overdue and percentage complete are derived |
| `activity` **new** | `_id`, `user_id`, `plan_id` (string), `type`, UTC `at`. Events cover plan creation, task checking, graded quiz submission, adaptation and completion |
| `shares` **new** | Plan ObjectId as `_id`, owner `user_id` and unique random `token`. Disabling sharing deletes the mapping |
| `ai_usage` **new** | User email as `_id` and `user_id`, rolling request timestamps in `calls[]` and optimistic concurrency `version` |

Indexes cover unique user email, session expiry, plan owner and descending update time (both owner field names for compatibility), activity by user and descending time, and unique share token. Achievements, practice attempts, dashboard summaries and regeneration previews create no permanent collections.

## Verification

From `backend`, run `python -m pytest tests -q` with the environment activated. From `frontend`, run `npm.cmd run build`. Tests use mongomock and deterministic provider responses. Browser verification used Edge with a real local MongoDB, seeded study data and live Groq for generation.

See [browser verification](screenshots/verification.md) for the page matrix and screenshots. Live elapsed times from one successful English arithmetic plan of each length were **12.29 s for 4 weeks** and **118.23 s for 12 weeks**. These include provider wait time and persistence. They are individual observed runs.

## PDF-grounded glossary

Open a saved plan and choose **Glossary**. Upload one to three PDFs, up to 5 MB each. The files need at least 200 extracted characters in total. The agent submits up to 24,000 characters of page text to Groq and checks the term and meaning against the cited quote. It stores the verified entries and source metadata on the private plan. Original files and full extracted text are not stored. Shared outlines, print views, and calendar exports omit the glossary.

For a success example, upload a PDF with at least 200 characters of selectable study notes and the sentence "Photosynthesis converts light energy into chemical energy." A verified entry can display **Photosynthesis**, the meaning "converts light energy into chemical energy", the source sentence, filename and page number. A blank or image-only PDF shows a selectable-text error and does not spend AI quota. A failed replacement leaves the prior glossary available. Some unreadable or textless files can be skipped when the rest provide enough text.

The owner-only endpoint is /api/plans/{id}/glossary. POST accepts multipart parts named files and returns the saved result. GET returns that result or null. DELETE removes the saved glossary. Run python -m pytest tests/test_glossary.py -q from backend for the mocked provider tests.

## Generate a study plan from a PDF

In **New plan**, select up to three PDFs of 5 MB each. The topic is optional when files are attached. Choose difficulty and duration as usual. PDFs need at least 200 selectable characters in total. Scanned documents may need OCR first.

The backend sends up to 24,000 characters of extracted text to Groq as curriculum context. It saves that excerpt privately for subsequent adaptations and single-week regeneration. The original PDF files are not stored. The plan overview shows source names and any skipped files or truncation. AI-generated plan content is structurally validated, while the Glossary feature separately verifies its quoted definitions.
