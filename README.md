# BrainBase AI - Intelligent Knowledge Management System

## 1. Product Overview
**BrainBase AI** is an intelligent personal knowledge management platform. It solves the "information overload" problem by allowing users to instantly capture links, notes, and documents. Instead of manual organization, BrainBase uses LLMs to automatically generate tags, summaries, and embeddings. Users can then semantically search their second brain or chat with an AI assistant that has comprehensive context over their entire knowledge base using Retrieval-Augmented Generation (RAG).

**Key Features:**
- **Smart Capture**: Ingest arbitrary text notes and URLs.
- **AI Auto-Processing**: Automatic summarization, keyword extraction, and embedding generation.
- **Semantic Search**: Find information based on meaning, not just exact keyword matches.
- **AI Chat Assistant**: Ask questions and get answers grounded entirely in your personal knowledge base.
- **Premium Dashboard**: Glassmorphism UI with smooth animations, dark mode, and an intuitive graph-like view of knowledge.

## 2. Architecture Diagram

```mermaid
graph TD
    Client[Next.js Client App] --> |REST API| API[FastAPI Gateway]
    
    subgraph Backend Services
        API --> Auth[Auth Middleware JWT]
        API --> CoreLogic[Core Knowledge Service]
        API --> ChatLogic[RAG Chat Service]
    end
    
    CoreLogic --> |SQLAlchemy| DB[(PostgreSQL)]
    ChatLogic --> |SQLAlchemy| DB
    
    CoreLogic --> |Celery/Async| Worker[AI Processing Worker]
    Worker --> |Embeddings/Completion| AI[OpenAI / LLM Provider]
    Worker --> |Vector Store| pgvector[(pgvector / Qdrant)]
    
    ChatLogic --> |Context Search| pgvector
    ChatLogic --> |Prompt formulation| AI
```

## 3. Folder Structure
```text
brainbase/
├── backend/
│   ├── main.py              # FastAPI entry point
│   ├── database.py          # SQLAlchemy engine and session
│   ├── models.py            # SQLAlchemy models
│   ├── schemas.py           # Pydantic models for validation
│   ├── auth.py              # JWT authentication logic
│   ├── core.py              # AI processing logic and OpenAI integration
│   ├── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/                 # Next.js App Router
│   │   ├── components/          # UI Components
│   │   ├── lib/                 # API clients
│   ├── package.json
│   ├── next.config.mjs
```

## 6. Database Schema
```sql
CREATE TABLE users (
    id UUID PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE notes (
    id UUID PRIMARY KEY,
    user_id UUID REFERENCES users(id),
    title VARCHAR(255),
    content TEXT,
    source_url VARCHAR(512),
    summary TEXT, -- AI generated
    tags TEXT[], -- AI generated
    embedding VECTOR(1536), -- For semantic search
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## 7. API Documentation

| Endpoint | Method | Description |
|---|---|---|
| `/api/auth/register` | `POST` | Create a new user account |
| `/api/auth/login` | `POST` | Authenticate and return JWT token |
| `/api/notes/` | `GET` | Retrieve list of notes with pagination |
| `/api/notes/` | `POST` | Create a new note and trigger async AI processing |
| `/api/notes/search` | `GET` | Semantic search against note embeddings |
| `/api/chat/` | `POST` | Chat with personal knowledge base (RAG) |

## 8. Deployment Guide
1. **Containerization**: Both the frontend and backend are Dockerized.
2. **PostgreSQL**: Set up a managed PostgreSQL instance with the `pgvector` extension enabled (e.g., Supabase or RDS).
3. **Environment Variables**:
   - `DATABASE_URL`
   - `SECRET_KEY`
   - `OPENAI_API_KEY`
4. **Platform**: 
   - Deploy backend using a PaaS like Railway or Render via Docker.
   - Deploy frontend on Vercel connecting to the production backend API URL.

## 9. Scaling Plan
- **Phase 1 (Current)**: Monolithic FastAPI backend, synchronous AI calls bounded by timeout, basic indexing.
- **Phase 2 (Growth)**: Offload all AI summarization and embedding generation to Celery workers backed by Redis. Move vector search to a dedicated vector database (like Pinecone or Qdrant) if `pgvector` becomes a bottleneck.
- **Phase 3 (Scale)**: Implement caching (Redis) for frequent queries, add specialized microservices for web scraping and content extraction. Introduce user-specific rate limiting via API Gateway.
