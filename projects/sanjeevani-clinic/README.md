# Sanjeevani Clinic — AI Healthcare Assistant

Sanjeevani Clinic is the main application in this repository. It combines a FastAPI web application, a scikit-learn screening demo, a Groq-powered front-desk assistant, MySQL-backed patient workflows, retrieval-augmented question answering, and a role-protected Model Context Protocol (MCP) server.

> **Scope:** This project is a learning/demo application. The screening model is trained on a 100-row toy dataset and is not a medical diagnostic system. The assistant is designed not to diagnose or recommend medicines.

## At a glance

| Area | Implementation |
|---|---|
| Backend | FastAPI |
| ML screening demo | scikit-learn pipeline; logistic regression, decision tree, random forest and KNN training |
| LLM assistant | Groq API with tool calling |
| Patient data | MySQL |
| Authentication | Password hashing and signed session cookie |
| RAG | TF-IDF retrieval, FAISS similarity search, Groq answer generation |
| MCP | Clinic MCP server with JWT authentication and role-based tools |
| NLP utilities | POS tagging, named entity recognition, GloVe similarity and VADER sentiment |
| UI | Jinja templates, JavaScript and CSS |

## Main capabilities

- Patient registration and login.
- COVID screening demo through a scikit-learn prediction pipeline.
- Conversational assistant for doctor availability, appointment slots and patient workflows.
- MySQL-backed appointment booking, cancellation and rescheduling.
- Conditional slot updates to avoid assigning an already-booked slot to another patient.
- Optional injury-photo description through a vision-capable Groq model.
- Patient profile pages for appointments, prescriptions, bills and medical records.
- Staff records desk and staff-only assistant tools.
- Clinic knowledge-base Q&A using RAG.
- MCP tools with role-based access for patient and super-admin operations.
- English/Hindi UI and a pretrained NLP demonstration page.

## Architecture

```mermaid
flowchart TD
    U[Patient or staff browser] --> F[FastAPI application<br/>main.py]
    F --> P[Screening pipeline<br/>scikit-learn]
    F --> R[Chatbot routes]
    R --> A[Groq assistant<br/>tool-calling loop]
    A --> T[Application tools]
    T --> DB[(MySQL)]
    R --> V[Vision helper<br/>optional image input]
    R --> M[MCP agent]
    M --> S[Clinic MCP server<br/>JWT + role checks]
    S --> DB
    F --> Q[RAG endpoint]
    Q --> I[TF-IDF + FAISS retriever]
    I --> G[Groq answer generation]
    G --> F
    F --> U
```

### Important implementation paths

| Component | Source |
|---|---|
| FastAPI entry point and routes | [`main.py`](../../main.py) |
| Chatbot routes and booking API | [`chatbot/routes.py`](../../chatbot/routes.py) |
| Agent and tool-calling loop | [`chatbot/agent.py`](../../chatbot/agent.py) |
| Database CRUD operations | [`chatbot/database/crud.py`](../../chatbot/database/crud.py) |
| Password/session security helpers | [`chatbot/security.py`](../../chatbot/security.py) |
| Vision model integration | [`chatbot/vision.py`](../../chatbot/vision.py) |
| MCP client agent | [`chatbot/mcp_agent.py`](../../chatbot/mcp_agent.py) |
| MCP server and role enforcement | [`mcp_clinic/mcp_server.py`](../../mcp_clinic/mcp_server.py), [`mcp_clinic/roles.py`](../../mcp_clinic/roles.py) |
| RAG pipeline | [`rag/rag_pipeline.py`](../../rag/rag_pipeline.py) |
| RAG retrieval and vector store | [`rag/retriever.py`](../../rag/retriever.py), [`rag/vector_store.py`](../../rag/vector_store.py) |
| ML training pipeline | [`src/pipeline/train_pipeline.py`](../../src/pipeline/train_pipeline.py) |

## Request flow

1. The browser sends a form request or chat message to FastAPI.
2. Screening requests are converted into a dataframe and passed through the saved preprocessing/model pipeline.
3. Chat requests are routed to the assistant. Depending on the request, it can use application tools, the MCP agent, or the optional vision helper.
4. The application tools access data through the MySQL CRUD layer. The MCP server separately checks the caller's JWT and role before exposing protected operations.
5. Knowledge-base questions use the RAG pipeline: retrieve relevant text chunks, then pass the retrieved context to the LLM to compose the answer.
6. FastAPI returns the rendered page or structured chat response to the browser.

## Local setup

Run these commands from the **repository root** (the folder containing `main.py`).

### Requirements

- Python 3.12 or newer
- MySQL for login, chatbot, profile, appointment and staff workflows
- Groq API key for LLM-based chat and answer generation

### Install dependencies

Using `uv`:

```bash
uv sync
```

Or using pip:

```bash
pip install -r requirements.txt
```

### Configure environment

Copy `.env.example` to `.env` and populate the values required by the application. Generate separate strong secrets for `SECRET_KEY` and `JWT_SECRET`:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Never commit `.env` or publish API keys.

### Prepare NLP, model and RAG resources

```bash
python -m nlp_pretrained.download_nltk_data
python -m src.pipeline.train_pipeline
python -m rag.build_index
```

GloVe vectors are downloaded on first use of the NLP page.

### Start MySQL and the MCP service

Start MySQL, then run the clinic MCP server in a separate terminal:

```bash
python -m mcp_clinic.mcp_server
```

The MCP server uses port 8003 by default.

### Start the FastAPI app

In another terminal:

```bash
python main.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

The screening, NLP and RAG pages can start without MySQL; patient account, chatbot data and staff features require the database. If the MCP service is unavailable, the chatbot has a normal-agent fallback.

## Manual verification checklist

- Register a patient account and sign in.
- Submit the screening form with the required fields.
- Ask the assistant about available doctors and slots.
- Book an available appointment and confirm it appears in the patient profile.
- Test cancellation and rescheduling.
- Upload a supported image with a short description when a vision-capable model is configured.
- Ask a question on the clinic knowledge-base page and inspect the returned source.
- Test patient and staff roles separately; confirm that patient accounts cannot access staff-only tools.

## Known limitations

- The screening dataset contains only 100 rows. Its output is a toy demonstration, not clinical validation or medical advice.
- Image analysis requires a vision-capable model configured in the Groq account.
- RAG uses TF-IDF keyword-oriented retrieval; semantically similar wording may not retrieve the expected chunk.
- The in-memory chat rate limiter resets on restart and is not shared across multiple application processes.
- Password reset and email verification are not implemented.
- MySQL is required for patient account, appointment, profile and staff workflows.

## Repository layout

The implementation currently lives in the root of [`workshop-ml`](https://github.com/Chandraprakash-prajapat/workshop-ml). This focused guide documents Sanjeevani separately without moving files or changing imports.

---

**Author:** Chandraprakash Prajapat  
**Source repository:** https://github.com/Chandraprakash-prajapat/workshop-ml
