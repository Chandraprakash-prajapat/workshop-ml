"""Sanjeevani Clinic: FastAPI app.

Pages:  /  /predict  /pretrained-nlp  /ask  /chatbot  /profile  /admin
API:    /chatbot/...  (login, chat, booking, profile)   /health
"""
import os
import sys
from contextlib import asynccontextmanager

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

load_dotenv()   # read .env before anything below needs it

from src.exception import CustomException
from src.logger import get_logger
logger = get_logger(__name__)

from src.pipeline.predict_pipeline import CustomData, PredictPipeline
from nlp_pretrained.ner_tagger import get_pos_tags, extract_entities
from nlp_pretrained.embedding import most_similar_words
from nlp_pretrained.sentiment_analyzer import analyze_sentiment
from rag.rag_pipeline import RAGPipeline

# chatbot, login, booking, profile and staff pages
from chatbot.routes import router as chatbot_router
from chatbot.admin import router as admin_router
from chatbot.database.connection import init_db


SECRET_KEY = os.getenv("SECRET_KEY", "")
if len(SECRET_KEY) < 32:
    raise RuntimeError(
        "SECRET_KEY is missing or too short in .env (use at least 32 characters). "
        'Create one with: python -c "import secrets; print(secrets.token_hex(32))"'
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """On start: create the MySQL tables and doctor slots.
    If MySQL is not running, the screening, NLP and RAG pages still work;
    only the chatbot, profile and admin pages need the database."""
    try:
        init_db()
    except Exception as e:
        logger.warning(f"MySQL is not ready, so login, chatbot and profile will not work yet: {e}")
    yield


app = FastAPI(title="Sanjeevani Clinic", lifespan=lifespan)

# Login session stored in a signed cookie. Needed by chatbot/routes.py and chatbot/admin.py.
app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
    same_site="lax",
    https_only=os.getenv("COOKIE_SECURE", "0") == "1",   # set COOKIE_SECURE=1 when served over https
    max_age=7 * 24 * 3600,
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

app.include_router(chatbot_router)   # /chatbot/...
app.include_router(admin_router)     # /admin


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    logger.info("Home page accessed...")
    return templates.TemplateResponse(request, "index.html")


# ---------------- COVID screening ----------------
@app.get("/predict", response_class=HTMLResponse)
async def predict_form(request: Request):
    logger.info("Predict form page accessed.....")
    return templates.TemplateResponse(request, "predict.html", {"result": None})


@app.post("/predict", response_class=HTMLResponse)
async def predict_result(
    request: Request,
    age: int = Form(...),
    gender: str = Form(...),
    fever: float = Form(...),
    cough: str = Form(...),
    city: str = Form(...),
):
    try:
        logger.info(f"Prediction request received :: age {age}, gender {gender}, fever {fever}, cough {cough}, city {city}")
        data_df = CustomData(age=age, gender=gender, fever=fever, cough=cough, city=city).get_data_as_dataframe()
        result, probability = PredictPipeline().predict(data_df)
        return templates.TemplateResponse(
            request,
            "predict.html",
            {
                "result": result,
                "probability": probability,
                "form_data": {"age": age, "gender": gender, "fever": fever, "cough": cough, "city": city},
            },
        )
    except Exception as e:
        raise CustomException(e, sys)


# ---------------- Patient pages ----------------
@app.get("/profile", response_class=HTMLResponse)
async def profile_page(request: Request):
    """The page itself is static; it loads the patient's data from /chatbot/profile after login."""
    return templates.TemplateResponse(request, "profile.html")


@app.get("/health")
async def health_check():
    return {"status": "ok"}


# ---------------- Pretrained NLP demo ----------------
@app.get("/pretrained-nlp", response_class=HTMLResponse)
async def pretrained_nlp_form(request: Request):
    return templates.TemplateResponse(
        request, "pretrained_nlp.html",
        {"result": None, "form_data": {"query": ""}, "error": None},
    )


@app.post("/pretrained-nlp", response_class=HTMLResponse)
async def pretrained_nlp_analysis(request: Request, query: str = Form(...)):
    query = query.strip()
    if not query:
        return templates.TemplateResponse(
            request, "pretrained_nlp.html",
            {"result": None, "form_data": {"query": ""}, "error": "Please enter some text..."},
        )
    try:
        pos_tags = get_pos_tags(query)
        entities = extract_entities(query)
        sentiment = analyze_sentiment(query)

        similar_words = []
        first_word = query.split()[0].lower()
        try:
            similar_words = most_similar_words(first_word, topn=5)
        except Exception as e:
            logger.warning(f"GloVe similarity failed for '{first_word}': {e}")

        result = {
            "query": query,
            "pos_tags": pos_tags,
            "entities": entities,
            "similar_words": similar_words,
            "sentiment": sentiment,
        }
        return templates.TemplateResponse(
            request, "pretrained_nlp.html",
            {"result": result, "form_data": {"query": query}, "error": None},
        )
    except Exception as e:
        logger.error(f"Error in pretrained NLP analysis: {e}")
        return templates.TemplateResponse(
            request, "pretrained_nlp.html",
            {"result": None, "form_data": {"query": query}, "error": str(e)},
        )


# ---------------- RAG: clinic knowledge base ----------------
_rag = None


def get_rag():
    """Load the RAG index on first use, so the app still starts if the index is not built yet."""
    global _rag
    if _rag is None:
        _rag = RAGPipeline()
    return _rag


@app.get("/ask", response_class=HTMLResponse)
async def clinic_assistant_form(request: Request):
    logger.info("Clinic assistant (RAG) form page accessed...")
    return templates.TemplateResponse(request, "clinic_assistant.html", {"result": None})


@app.post("/ask", response_class=HTMLResponse)
async def clinic_assistant_answer(request: Request, question: str = Form(...)):
    logger.info(f"Clinic assistant question received: '{question}'")
    try:
        result = get_rag().answer(question)
        return templates.TemplateResponse(
            request, "clinic_assistant.html",
            {"result": result, "form_data": {"question": question}, "error": None},
        )
    except Exception as e:
        logger.error(f"RAG failed: {e}")
        return templates.TemplateResponse(
            request, "clinic_assistant.html",
            {"result": None, "form_data": {"question": question},
             "error": "The knowledge base is not ready. Build the index once with: python -m rag.build_index"},
        )


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
