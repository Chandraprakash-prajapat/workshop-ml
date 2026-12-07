# ml-workshop: Sanjeevani Clinic and practice projects

This repository contains my ML / GenAI workshop work. Its featured application is **Sanjeevani Clinic**, a FastAPI web app with a screening-model demo, an AI front-desk assistant, a RAG knowledge base and an MCP server with role-based access. Other folders contain separate practice projects built during the course.

> **Featured project:** [Sanjeevani Clinic — focused project guide](projects/sanjeevani-clinic/README.md)  
> This guide covers the clinic architecture, ML screening demo, Groq assistant, MySQL booking workflow, RAG, MCP roles, setup and limitations.


| Folder | What it is | Status |
|---|---|---|
| `main.py`, `src/`, `chatbot/`, `templates/`, `static/` | **Sanjeevani Clinic** web app | Main project |
| `mcp_clinic/` | MCP server for the clinic (JWT + role based tools) | Part of Sanjeevani |
| `rag/` | RAG over the clinic knowledge base (TF-IDF + FAISS + Groq) | Part of Sanjeevani |
| `nlp_pretrained/` | POS, NER, GloVe similar words, VADER sentiment | Part of Sanjeevani (`/pretrained-nlp`) |
| `voicebot/` | Voice assistant that books cafe tables (Sarvam speech + Groq) | Separate practice project |
| `mcp_server_ecom/` | Small MCP server for order status and refund check | Separate practice project |

## Sanjeevani Clinic

Patients can run a COVID screening, or chat with an AI assistant that finds doctors with free slots, reads a photo of an injury, books an appointment and remembers the patient next time.

### Features
| Feature | Where it lives |
|---|---|
| COVID screening form (trained scikit-learn model) | `/predict`, `src/` |
| AI assistant (Groq, tool calling) | `/chatbot`, `chatbot/` |
| Sign up / log in (bcrypt, signed session cookie) | `chatbot/routes.py`, `chatbot/security.py` |
| Doctor availability and atomic booking (MySQL) | `chatbot/database/crud.py` |
| Returning patient follow-up (short summary saved per user) | `summaries` table, `chatbot/agent.py` |
| Photo of an injury or rash (vision model) | `chatbot/vision.py` |
| Patient profile: appointments (cancel, reschedule), prescriptions, bills, medical records, my doctor, screening history | `/profile`, `chatbot/routes.py` |
| Staff page to add prescriptions, bills and records (patient picker) | `/admin`, `chatbot/admin.py` |
| Staff experience: staff header and badge, staff assistant with work prompts (patients, appointments, pending bills) | `static/app.js`, `static/chat.js`, `static/dock.js` |
| Clinic knowledge-base Q&A (RAG) | `/ask`, `rag/` |
| MCP tools with role-based access (user, super_admin) | `mcp_clinic/`, `chatbot/mcp_agent.py` |
| Usage dashboard for super admin (hits, tokens, response codes) | `/chatbot/dashboard` |
| English / Hindi switch for the UI and the assistant | `static/i18n.js` |
| Pretrained NLP demo (POS, NER, GloVe, VADER) | `/pretrained-nlp`, `nlp_pretrained/` |

### Safety rules built into the assistant
- It never diagnoses and never suggests medicines or creams.
- It never calls a doctor "best". Doctors are shown in random order.
- It runs the COVID screening only after the patient has really typed age, gender, fever, cough and city. The server checks that these values appear in the patient's own messages, so the model cannot invent them.
- Severe symptoms (chest pain, trouble breathing, heavy bleeding, fainting) get a "go to the emergency room" reply.
- Screening results are always called a rough estimate.
- Photos are limited to JPG, PNG or WebP up to 3 MB, and each user is limited to 10 chat messages per minute.

### Architecture
```mermaid
flowchart LR
    B[Browser] -->|/chatbot/message| R[routes.py]
    R -->|photo| V[vision.py]
    R -->|clinic data question| M[mcp_agent.py]
    M -->|JWT, 60 s| S[MCP server :8003]
    S --> DB[(MySQL)]
    R -->|everything else| A[agent.py]
    A -->|tool call| T[tools.py]
    T -->|find doctors| DB
    T -->|covid_screening| P[ML model]
    A --> G[Groq LLM]
    B -->|/ask| RAG[rag/ TF-IDF + FAISS]
    RAG --> G
```

How a chat message flows:
1. The browser posts to `/chatbot/message`.
2. If a photo is attached, `vision.py` describes it and suggests a specialty.
3. Questions about the patient's own data or about doctors go to the MCP agent. The AI only sees the tools its role is allowed to use, and the `user_id` always comes from the login session, never from the AI. If the MCP server is down, the normal agent answers instead.
4. Everything else goes to `agent.py`. Groq may call `find_available_doctors`, `covid_screening` or `get_my_appointments` in `tools.py`.
5. The reply and doctor cards go back to the browser. Booking is a separate call, `POST /chatbot/book`.

### MCP roles
| Tool | user | super_admin | system |
|---|---|---|---|
| `doctor_details`, `available_doctors`, `my_appointments` | yes | yes | no |
| `my_prescriptions`, `my_bills` | yes | no | no |
| `list_patients`, `all_appointments`, `pending_bills` | no | yes | no |
| `system_health`, `system_stats` | no | no | yes (app only, never shown to the AI) |

Common fixed questions (for example "my bills") are answered straight from the tool with no LLM call, which uses 0 tokens.

### RAG (clinic knowledge base)
Documents in `rag/knowledge_base/*.md` are split into chunks (400 characters, 80 overlap), turned into TF-IDF vectors (5000 features) and stored in a FAISS inner-product index with L2-normalised vectors, so the score is cosine similarity. For a question, the top 3 chunks above a similarity of 0.05 are sent to Groq, which answers only from them. If nothing relevant is found, it says so and points to the doctor or reception. This is keyword-style retrieval (TF-IDF), not neural embeddings.

### Database
`users`, `doctors`, `slots`, `appointments`, `patient_history`, `summaries`, `screenings`, `prescriptions`, `bills`, `medical_records`, `api_logs`.
`init_db()` runs on app start. It creates the database and tables if missing, loads 10 doctors across 6 specialties, and adds slots for today plus the next 3 days (5 per doctor per day).
Booking uses `UPDATE slots SET is_booked=1 WHERE id=? AND is_booked=0`, so two patients can never get the same slot.

### COVID screening model
`notebook/data/covid_toy.csv` has 100 rows (age, gender, fever, cough, city, has_covid). The pipeline in `src/` does: ingestion (stratified 80/20 split), transformation (mean imputation for age and fever, ordinal encoding for cough, one-hot for gender and city), and training of four models (logistic regression, decision tree, random forest, KNN). The model with the best test accuracy is saved to `artifacts/model.pkl`. This is a toy dataset with a 20-row test set, so the accuracy is not reliable and the result is a demo, not medical advice.

## Setup

Requires Python 3.12 or newer and MySQL.

1. Install: `uv sync` (or `pip install -r requirements.txt`).
2. Copy `.env.example` to `.env` and fill it in. Create `SECRET_KEY` and `JWT_SECRET` (two different values) with:
   `python -c "import secrets; print(secrets.token_hex(32))"`
3. Download the NLTK data once: `python -m nlp_pretrained.download_nltk_data`
   (GloVe vectors, about 66 MB, download on first use of the NLP page).
4. Train the screening model once: `python -m src.pipeline.train_pipeline`
5. Build the RAG index once: `python -m rag.build_index`
6. Start MySQL. The app creates the `clinic` database on start.
7. Start the MCP server in a second terminal: `python -m mcp_clinic.mcp_server` (port 8003).
8. Start the app: `python main.py`, then open http://127.0.0.1:8000

The app starts without MySQL or the MCP server. The screening, NLP and RAG pages still work, and the chatbot falls back to the normal agent if the MCP server is down.

Never commit `.env` and never put it in a zip you share.

### Staff access
Put your email in `ADMIN_EMAILS` in `.env`, restart, sign up with that email and log in. You are sent to `/admin`.

What staff see differently from patients:
- A staff header (Records desk, Usage dashboard, Staff assistant), a "Staff" badge, and no patient pages such as screening or profile.
- A staff assistant (popup and `/chatbot`) with prompts like "Show all patients", "Show all appointments", "Show pending bills". Staff get a staff greeting, not a patient follow-up.
- On `/admin`, start typing a patient's name or email to pick the patient, then add a prescription, bill or record. The patient sees it on `/profile`.
- The same email gets the super_admin MCP tools and the `/chatbot/dashboard` page.

## Endpoints
| Method | Path | Purpose |
|---|---|---|
| GET | `/`, `/predict`, `/pretrained-nlp`, `/ask`, `/chatbot`, `/profile`, `/admin` | pages |
| POST | `/predict`, `/pretrained-nlp`, `/ask` | form submit |
| GET | `/admin/patients` | patient list for the staff picker (staff only) |
| GET | `/chatbot/me`, `/chatbot/greet`, `/chatbot/profile`, `/chatbot/slots/{appointment_id}`, `/chatbot/dashboard` | session, greeting, profile data, reschedule slots, admin dashboard |
| POST | `/chatbot/signup`, `/chatbot/login`, `/chatbot/logout` | account |
| POST | `/chatbot/message`, `/chatbot/mcp-message` | chat (optional photo) |
| POST | `/chatbot/book`, `/chatbot/cancel`, `/chatbot/reschedule` | appointments |
| POST | `/admin/add/{prescription,bill,record}` | staff only |
| GET | `/health` | health check |

## Folder structure
```
main.py                    FastAPI app: pages, session, routers, startup
src/                       ML pipeline (ingestion, transformation, training, prediction)
chatbot/
  config.py                model names, specialties, Groq client
  agent.py                 the AI loop: prompt, tool calls, summary
  tools.py                 tools the AI may call (find doctors, screening, my appointments)
  mcp_agent.py             AI loop that talks to the MCP server (role based)
  vision.py                photo -> description + specialty
  security.py              password hashing
  routes.py                /chatbot/* endpoints
  admin.py                 /admin staff page
  database/                connection.py (MySQL, init_db), crud.py (all SQL), schema.sql
mcp_clinic/                mcp_server.py (tools), auth.py (JWT), roles.py (RBAC table)
rag/                       document_loader, vector_store, retriever, generator, rag_pipeline,
                           build_index.py, knowledge_base/*.md, config/*.yaml
nlp_pretrained/            NLTK / GloVe / VADER helpers
templates/ static/         pages, one stylesheet, JavaScript (chat, dock, i18n)
notebook/data/             covid_toy.csv
artifacts/                 model.pkl and preprocessor.pkl (created by training)
voicebot/                  cafe table-booking voice assistant (separate)
mcp_server_ecom/           order status MCP practice (separate)
```

## Other projects in this repo

**voicebot/** is a separate voice assistant for a cafe. Speech goes to text with Sarvam, Groq replies and extracts the booking (people, meal, date, name), and the answer is spoken back. A booking is saved to SQLite only after the user confirms. Run: `cd voicebot`, `pip install -r requirements.txt`, set `SARVAM_API_KEY` and `GROQ_API_KEY` in `.env`, then `uvicorn app:app --reload`.

**mcp_server_ecom/** shows a remote MCP server (`order_server.py`, port 8001) with order status and refund-eligibility tools, and a small FastAPI app (`main.py`) that calls it as an MCP client. Run `python mcp_server/order_server.py`, then, in `mcp_server_ecom/`, `uvicorn main:app --port 8000` (stop the clinic app first, or pick another port).

## Manual test checklist
1. Sign up, then say you have fever and cough. The assistant asks for age, gender, fever, cough and city.
2. Give all five in one message. You get an estimate with a "not a diagnosis" note and doctor cards.
3. Click a slot. A confirmation appears and the sidebar shows the visit.
4. Log out, log in, say `hi`. The assistant asks a follow-up about your earlier problem.
5. Upload a photo with a note. You get a specialist and cards.
6. Log in with a staff email: you land on `/admin` with a Staff badge, and the assistant offers patients, appointments and pending bills.
7. Log in as a normal user. Ask "my bills". You get your bills without any LLM call. A normal user asking "all patients" is refused.
8. Open `/ask` and ask "when should I see a doctor for fever?". The answer names its source file.

## Known limits
- The screening model is a small demo model on 100 rows. It is not medical advice.
- Photo reading needs a vision-capable model on your Groq account (`GROQ_VISION_MODEL`). Without one the assistant asks the patient to describe the problem in words.
- The chat rate limit lives in memory, so it resets when the server restarts and does not work across several server processes.
- No password reset or email verification yet.
- RAG uses TF-IDF, so it matches words, not meaning. A question using different words from the document may find nothing.
