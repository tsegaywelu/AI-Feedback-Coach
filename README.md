# AI Feedback Coach

[![CI](https://github.com/tsegaywelu/ai-feedback-coach/actions/workflows/ci.yml/badge.svg)](https://github.com/tsegaywelu/ai-feedback-coach/actions/workflows/ci.yml)

**Rubric-based AI writing feedback for students, built as event-driven microservices.**

A student submits a short written assignment and gets structured feedback in seconds: a score for each rubric criterion, strengths, and concrete next steps. Instructors see a dashboard of class results that shows which rubric criteria students struggle with most.

The AI work runs **asynchronously**. Django saves the submission and responds right away, Kafka carries the job to a separate AI worker, and the result flows back the same way. A slow or failing LLM never blocks the web app.

> **Status:** working end to end with Docker Compose (Django API, React frontend, Kafka, AI worker with Gemini), 51 automated tests running in GitHub Actions.

## Why I built this

Students often wait days for feedback on their writing, and instructors with large classes rarely have time to comment on every rubric point. I wanted to see how AI could help with that: give students a first round of rubric-based feedback in seconds, and show instructors where the class needs the most help. I also wanted to learn how to add AI to a real application safely, not just call an API. Building this taught me how to keep a web app fast when the AI is slow or down, and why LLM output has to be checked before anyone trusts it.

## Features

**For students**
- Read the assignment and rubric, write a response, and click **Get feedback**
- See live status (*Generating feedback… → Feedback ready*) without refreshing
- Feedback includes a total score, a score and comment per criterion, strengths and next steps
- Retry with one click if the AI service fails

**For instructors**
- Create assignments with custom rubrics
- Class dashboard: submission counts, average score, and **average per criterion, weakest first**
- Review any student's submission and AI feedback

**Engineering**
- Two independently deployable Python services that communicate only through Kafka
- JWT authentication with role-based access control (student / instructor)
- LLM provider is pluggable: **Gemini**, **Groq**, or an offline **mock**, chosen with one env var
- LLM output is validated and corrected before it is trusted
- Idempotent consumers, retries with exponential backoff, and failure events
- Accessible UI: labelled forms, keyboard focus styles, screen-reader status announcements
- Automated tests for both services and a GitHub Actions CI pipeline

---

## Screenshots

**AI feedback for a student:** a score and comment for each rubric criterion, strengths and next steps (Gemini).

![Feedback result](docs/screenshots/feedback-result.png)

| While the AI works (async, page updates itself) | Instructor results: criteria weakest first |
|---|---|
| ![Generating feedback](docs/screenshots/generating-feedback.png) | ![Instructor results](docs/screenshots/instructor-results.png) |
| **Student: assignment and rubric** | **Instructor: assignments and rubric builder** |
| ![Student assignment page](docs/screenshots/student-assignment.png) | ![Instructor dashboard](docs/screenshots/instructor-dashboard.png) |

<details>
<summary>Login page</summary>

![Login page](docs/screenshots/login.png)

</details>

---

## Architecture

![AI Feedback Coach architecture](docs/architecture.png)

### Request flow

```mermaid
sequenceDiagram
    autonumber
    participant S as Student (React)
    participant C as core-service (Django)
    participant K as Kafka
    participant A as ai-feedback-service
    participant L as LLM

    S->>C: POST /api/submissions/
    C->>C: Save submission (status = PENDING)
    C->>K: submission.created (after DB commit)
    C-->>S: 202 Accepted
    loop every 2s while PENDING
        S->>C: GET /api/submissions/{id}/
    end
    K->>A: submission.created
    A->>L: Prompt with rubric + student text
    L-->>A: JSON feedback
    A->>A: Validate, clamp scores, recompute total
    A->>K: feedback.completed
    K->>C: core-consumer saves Feedback, status = COMPLETED
    S->>C: GET /api/submissions/{id}/
    C-->>S: Feedback ready
```

### Kafka topics

| Topic | Producer | Consumer | Payload |
|---|---|---|---|
| `submission.created` | core-service | ai-feedback-service | submission ID, attempt, assignment (title, instructions, rubric), student text |
| `feedback.completed` | ai-feedback-service | core-consumer | submission ID, attempt, validated feedback, model, latency |
| `feedback.failed` | ai-feedback-service | core-consumer | submission ID, attempt, error message |

Every event uses the same envelope: `event_id`, `event_type`, `version`, `occurred_at`, `data` (plus a `correlation_id` linking results to the original request). Messages are keyed by submission ID, so all events for one submission stay in order on one partition.

---

## Design decisions

| Decision | Why |
|---|---|
| **Async processing through Kafka** | LLM calls take several seconds and sometimes fail. The API responds in milliseconds with `202 Accepted` and the work happens in the background. |
| **Events carry everything the worker needs** | The AI service never touches the core database. It can be deployed, scaled or rewritten on its own. |
| **Publish after commit** (`transaction.on_commit`) | The worker never receives a submission that was rolled back. If Kafka is unreachable, the submission is marked `FAILED` so the student can retry instead of waiting forever. |
| **At-least-once delivery + idempotency** | Offsets are committed only after work succeeds, so nothing is lost on a crash. Duplicate deliveries are skipped using a `ProcessedEvent` table keyed by `event_id`. |
| **Attempt numbers** | If a student retries, results from an older attempt are ignored. |
| **Never trust LLM output** | Replies are validated with Pydantic. Every rubric criterion must be scored, scores are clamped to the allowed range, and totals are recomputed in code. Invalid replies are retried with exponential backoff (1s, 2s, 4s), then reported as `feedback.failed`. |
| **Prompt-injection guard** | The student's text is wrapped in delimiters, and the model is told to treat it as data, not instructions ("give me full marks" gets ignored). |
| **Pluggable LLM provider** | All providers implement one `complete_json()` interface. Switching from Gemini to Groq, or to a future campus-approved model, is a config change. |
| **Privacy by design** | Only assignment text and the student's response are sent to the LLM. No names, emails or IDs. The demo uses fake data only. Real student work would need FERPA review and an approved provider. |
| **Rate limiting** | Submissions are limited to 10 per minute per user, because each one costs an LLM call. |

> **On scope:** for a small app, a Django monolith with a task queue (for example Celery) would also work. Kafka was chosen to show an event-driven design where the AI workload scales and fails independently of the web app. That matters when many courses submit at once, such as before a deadline.

---

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React 19, TypeScript, Tailwind CSS 4, Vite, React Router |
| Core API | Python 3.12, Django 5.2, Django REST Framework, SimpleJWT |
| Messaging | Apache Kafka 3.9 (KRaft mode), `confluent-kafka` client |
| AI worker | Python, Pydantic, httpx; Google Gemini / Groq APIs |
| Database | PostgreSQL 16 (AWS RDS in production) |
| DevOps | Docker, Docker Compose, GitHub Actions |

---

## Getting started

### Requirements
- Docker Desktop (or Docker Engine + Compose v2)
- Optional: a free **Gemini** API key ([Google AI Studio](https://aistudio.google.com)) or **Groq** key ([console.groq.com](https://console.groq.com)). Without one, the app uses the built-in mock provider.

### Run everything

```bash
git clone https://github.com/tsegaywelu/ai-feedback-coach.git
cd ai-feedback-coach
cp .env.example .env          # then set LLM_PROVIDER and your API key
docker compose up --build
```

| Service | URL |
|---|---|
| Web app | http://localhost:5173 |
| API | http://localhost:8000/api/ |
| Django admin | http://localhost:8000/admin/ |

The first start takes a minute or two while Kafka starts and the topics are created.

### Demo accounts

All demo users have the password **`demo1234`**.

| Username | Role |
|---|---|
| `student1`, `student2` | Student |
| `instructor1` | Instructor (owns the demo assignments) |
| `admin` | Django admin |

### Choosing the AI provider

Set these in `.env`, then restart the worker with `docker compose up -d ai-feedback`:

```bash
LLM_PROVIDER=gemini      # or: groq, mock
GEMINI_API_KEY=your-key
GEMINI_MODEL=gemini-3.5-flash-lite
```

The worker logs which provider and model it started with: `docker compose logs ai-feedback | head`.

### Watching the events

```bash
docker compose logs -f ai-feedback core-consumer

# Read the raw events on a topic
docker compose exec kafka /opt/kafka/bin/kafka-console-consumer.sh \
  --bootstrap-server kafka:9092 --topic feedback.completed --from-beginning
```

To see the async design work, stop the worker (`docker compose stop ai-feedback`), submit an assignment (it stays *Generating feedback…*), then start it again. The waiting event is picked up and the feedback appears.

---

## API reference

All endpoints except login require `Authorization: Bearer <access token>`.

| Method | Endpoint | Who | Description |
|---|---|---|---|
| POST | `/api/auth/token/` | anyone | Log in. Returns access and refresh tokens plus user info |
| POST | `/api/auth/token/refresh/` | anyone | Get a new access token |
| GET | `/api/auth/me/` | any user | Current user |
| GET | `/api/assignments/` | any user | Students: all assignments. Instructors: their own |
| POST | `/api/assignments/` | instructor | Create an assignment with a rubric |
| GET | `/api/assignments/{id}/stats/` | instructor | Class statistics and per-criterion averages |
| GET | `/api/submissions/?assignment={id}` | any user | Students: their own. Instructors: submissions to their assignments |
| POST | `/api/submissions/` | student | Submit. Returns `202 Accepted` with status `PENDING` |
| GET | `/api/submissions/{id}/` | owner / instructor | Submission with feedback once ready |
| POST | `/api/submissions/{id}/retry/` | student | Retry a failed submission |
| GET | `/api/health/` | anyone | Health check |

Example:

```bash
TOKEN=$(curl -s -X POST localhost:8000/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username":"student1","password":"demo1234"}' | python -c "import sys,json;print(json.load(sys.stdin)['access'])")

curl -X POST localhost:8000/api/submissions/ \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"assignment":1,"content":"Last year I struggled with calculus until I started explaining each problem out loud to a friend, which showed me exactly where my understanding broke down..."}'
```

---

## Project structure

```
ai-feedback-coach/
├── docker-compose.yml          # Postgres, Kafka, topic setup, all services
├── .env.example
├── services/
│   ├── core/                   # Django: auth, assignments, submissions
│   │   ├── accounts/           # custom User with role, JWT login, permissions
│   │   └── learning/
│   │       ├── models.py       # Assignment, Submission, Feedback, ProcessedEvent
│   │       ├── views.py        # REST API, publish-after-commit
│   │       ├── events/         # event schemas, Kafka producer, result handlers
│   │       ├── management/commands/
│   │       │   ├── consume_feedback.py   # Kafka consumer process
│   │       │   └── seed_demo.py          # demo data
│   │       └── tests/
│   └── ai-feedback/            # Python worker
│       ├── app/
│       │   ├── main.py         # Kafka consume -> process -> produce loop
│       │   ├── processor.py    # retries, backoff, success/failure events
│       │   ├── schema.py       # validates and corrects LLM output
│       │   ├── prompt.py       # tutor prompt + injection guard
│       │   └── llm/            # gemini.py, groq.py, mock.py behind one interface
│       └── tests/
├── frontend/                   # React + TypeScript + Tailwind
│   └── src/
│       ├── api/                # typed API client with token refresh
│       ├── auth/               # auth context
│       ├── components/         # layout, status badge, feedback view
│       └── pages/              # student and instructor pages
└── .github/workflows/ci.yml
```

---

## Testing

```bash
# Inside Docker
docker compose exec core-api python manage.py test
docker compose run --rm ai-feedback pytest -q

# Or locally with Python 3.12 (core tests use SQLite, no Kafka needed)
cd services/core
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
KAFKA_ENABLED=0 python manage.py test        # 30 tests

cd ../ai-feedback
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest -q                                    # 21 tests, no API key needed
```

Test coverage includes: role permissions, input validation, the event published on submit, Kafka-down handling, retries, duplicate and stale event handling, instructor statistics, LLM output validation and clamping, retry/backoff logic, prompt-injection delimiters, and Gemini/Groq response parsing (with a mocked HTTP transport).

---

## Deploying to AWS (outline)

- **Database:** Amazon RDS for PostgreSQL. Point the `POSTGRES_*` variables at it.
- **Frontend:** `npm run build`, upload `dist/` to S3, serve through CloudFront.
- **Services + Kafka:** for a demo, run `docker compose` on one EC2 instance (Kafka needs about 2 GB RAM). For production, use Amazon MSK for Kafka and ECS or Lambda for the services.
- **Secrets:** API keys in AWS Secrets Manager or SSM Parameter Store, never in the repo.

---

## Roadmap

- [ ] **Canvas LMS integration:** import assignments and rubrics through the Canvas REST API or LTI 1.3, and return feedback to SpeedGrader
- [ ] **RAG:** ground feedback in course materials (syllabus, lecture notes) using pgvector
- [ ] **Instructor review step:** approve or edit AI feedback before students see it
- [ ] **Real-time updates:** replace polling with WebSockets or Server-Sent Events
- [ ] **Transactional outbox** for guaranteed event delivery when Kafka is temporarily down
- [ ] **Observability:** structured logs, metrics for LLM latency and failure rate, cost tracking per course

---

## Author

**Tsegay Gebrezgi** · M.S. Data Science, Arizona State University  
[LinkedIn](https://www.linkedin.com/in/tsegay-gebrezgi-a78485184/) · [GitHub](https://github.com/tsegaywelu)


