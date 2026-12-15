# HireSense AI — Full-Stack AI Interview Preparation Platform

HireSense AI is a runnable, production-structured AI interview preparation platform featuring 7 NLP/ML algorithms, explainable scoring metrics, an Elo adaptive difficulty engine, and SM-2 spaced repetition schedules.

---

## 🏗️ System Architecture & Data Flow

```
+-----------------------------------------------------------------------------------+
|                               Next.js Frontend                                    |
|   (Auth Pages, Resume Dropzone, Interview Simulator, Analytics & SM-2 Queue)     |
+-----------------------------------------------------------------------------------+
                                         |
                                         v REST APIs (JWT Authentication)
+-----------------------------------------------------------------------------------+
|                                FastAPI Backend                                    |
|  +------------------+  +-------------------+  +--------------------------------+  |
|  | Auth Router      |  | Resume Router     |  | Interview & Answer Router      |  |
|  +------------------+  +-------------------+  +--------------------------------+  |
|  +-----------------------------------------------------------------------------+  |
|  |                Pure Business Logic & Algorithm Modules Engine               |  |
|  +-----------------------------------------------------------------------------+  |
+-----------------------------------------------------------------------------------+
                                         |
             +---------------------------+---------------------------+
             |                           |                           |
             v                           v                           v
+------------------------+  +-------------------------+  +------------------------+
|  SQLite / PostgreSQL   |  |     ChromaDB Vector     |  | Pluggable LLM Interface|
|  (SQLAlchemy Data Engine)|  |   (Question RAG Store)  |  | (Mock/Groq/OpenAI APIs)|
+------------------------+  +-------------------------+  +------------------------+
```

---

## 🧮 Algorithm-to-File Mapping Table

| Algorithm # | Algorithm Name | File Path | Key Logic & Fallback Strategy |
| :--- | :--- | :--- | :--- |
| **Algorithm 1** | Hybrid Resume Parser | [`app/core/resume_parser.py`](file:///d:/ccp%20sem%207/hiresense-ai/backend/app/core/resume_parser.py) | PyMuPDF raw text extraction $\rightarrow$ regex section headers $\rightarrow$ spaCy NER (`en_core_web_sm`) $\rightarrow$ rapidfuzz taxonomy matching $\rightarrow$ LLM fallback pass on unstructured text. |
| **Algorithm 2** | Resume-to-Role Match Score & Gap Analysis | [`app/core/skill_matcher.py`](file:///d:/ccp%20sem%207/hiresense-ai/backend/app/core/skill_matcher.py) | Embed skills & JD using `sentence-transformers` (`all-MiniLM-L6-v2`) with `TF-IDF` cosine fallback. Computes match score (0-100), matched, partial, and missing skills. |
| **Algorithm 3** | Adaptive Difficulty Engine (Elo/IRT) | [`app/core/difficulty_engine.py`](file:///d:/ccp%20sem%207/hiresense-ai/backend/app/core/difficulty_engine.py) | Elo updates: $E = \frac{1}{1 + 10^{(D-S)/400}}$, $S_{new} = S + 32(A - E)$. Selects next question by minimizing $\|S_{topic} - D_q\|$ for weakest candidate topics. |
| **Algorithm 4** | Hybrid Answer Evaluation | [`app/core/answer_evaluator.py`](file:///d:/ccp%20sem%207/hiresense-ai/backend/app/core/answer_evaluator.py) | Explainable score: $\text{final} = 0.4 \cdot \text{semantic} + 0.3 \cdot \text{keyword} + 0.3 \cdot (\text{rubric}/10)$. KeyBERT concept coverage + LLM/Rule structured rubric. |
| **Algorithm 5** | Spaced Repetition for Weak Topics (SM-2) | [`app/core/spaced_repetition.py`](file:///d:/ccp%20sem%207/hiresense-ai/backend/app/core/spaced_repetition.py) | Standard Anki SM-2 algorithm. Quality $Q = \text{round}(\text{score} \times 5)$. Calculates expansion intervals ($1 \rightarrow 6 \rightarrow I \times EF$) and next review dates per topic. |
| **Algorithm 6** | RAG Question Generation | [`app/core/question_generator.py`](file:///d:/ccp%20sem%207/hiresense-ai/backend/app/core/question_generator.py) | ChromaDB vector store indexing seed questions $\rightarrow$ top-k context retrieval $\rightarrow$ LLM generation with $> 0.92$ cosine similarity deduplication threshold. |
| **Algorithm 7** | Speech Communication Metrics | [`app/core/speech_analyzer.py`](file:///d:/ccp%20sem%207/hiresense-ai/backend/app/core/speech_analyzer.py) | `faster-whisper` STT $\rightarrow$ filler word rate per 100 words $\rightarrow$ WPM pace calculation $\rightarrow$ silence pause detection ($> 1.5$s). Fallback mock audio analyzer. |

---

## 🛡️ Non-Negotiable Engineering Principles

1. **Zero API Key Local Dev Mode**: Default `MockLLMProvider` requires zero API keys. Optionally swap to Groq (`LLM_PROVIDER=groq`) or OpenAI (`LLM_PROVIDER=openai`).
2. **Graceful ML Fallbacks**: Dual execution paths logged at runtime:
   - spaCy NER $\rightarrow$ Regex entity extractor
   - sentence-transformers $\rightarrow$ scikit-learn TF-IDF vectorizer
   - KeyBERT $\rightarrow$ TF-IDF keyphrase extractor
   - ChromaDB $\rightarrow$ In-memory question store
   - faster-whisper $\rightarrow$ Mock audio metrics analyzer
3. **Explainable AI**: Scores include sub-scores (Semantic, Keyword, Rubric), rubric breakdown (Clarity, Correctness, Completeness), identified/missing concept chips, and natural language feedback.
4. **Pure Business Logic**: All algorithm functions are pure and isolated from FastAPI route handlers for 100% testability.

---

## 🚀 Quickstart Guide

### 1. Backend Setup (FastAPI)

```bash
cd backend

# Create virtual environment (optional)
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run pytest unit test suite across all 7 algorithms
pytest

# Start FastAPI Dev Server
uvicorn app.main:app --reload --port 8000
```
- API Documentation available at: `http://127.0.0.1:8000/docs`

### 2. Frontend Setup (Next.js)

```bash
cd frontend

# Install dependencies
npm install

# Start Next.js App
npm run dev
```
- Open `http://localhost:3000` in your web browser.

---

## 📡 API Endpoints Overview

- `POST /auth/register` — Create user account & return JWT token.
- `POST /auth/login` — Authenticate user & return JWT token.
- `POST /resume/upload` — Upload PDF resume & run Algorithm 1.
- `POST /resume/{id}/match` — Match job description & run Algorithm 2 gap analysis.
- `POST /interview/session/start` — Start adaptive interview session.
- `GET /interview/session/{id}/next-question` — Select next question via Algorithm 3 & 6.
- `POST /interview/answer` — Submit answer for Algorithm 4 (+7) evaluation, updating Algorithm 3 Elo and Algorithm 5 SM-2 schedule.
- `GET /analytics/dashboard/{user_id}` — Get session history and topic Elo ratings.
- `GET /analytics/review-queue/{user_id}` — Get SM-2 spaced repetition review queue.
