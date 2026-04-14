from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from typing import List
from datetime import timedelta

from . import models, schemas, auth, core
from .database import engine, get_db

app = FastAPI(title="BrainBase AI API", version="1.0.0")

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # For production, change to frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        # Create tables. In production, use Alembic migrations instead!
        await conn.run_sync(models.Base.metadata.create_all)

# --- Auth Routes ---
@app.post("/api/auth/register", response_model=schemas.UserResponse)
async def register(user: schemas.UserCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.User).where(models.User.email == user.email))
    db_user = result.scalars().first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_password = auth.get_password_hash(user.password)
    new_user = models.User(email=user.email, hashed_password=hashed_password)
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return new_user

@app.post("/api/auth/login", response_model=schemas.Token)
async def login(user: schemas.UserCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(models.User).where(models.User.email == user.email))
    db_user = result.scalars().first()
    if not db_user or not auth.verify_password(user.password, db_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": db_user.email}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

# --- Notes Routes ---
@app.post("/api/notes/", response_model=schemas.NoteResponse)
async def create_note(
    note: schemas.NoteCreate, 
    current_user: models.User = Depends(auth.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # 1. Trigger AI Processing
    ai_data = await core.process_note_ai(note.content)
    
    # 2. Save Note
    db_note = models.Note(
        user_id=current_user.id,
        title=note.title,
        content=note.content,
        source_url=note.source_url,
        summary=ai_data["summary"],
        tags=ai_data["tags"],
        embedding=ai_data["embedding"]
    )
    db.add(db_note)
    await db.commit()
    await db.refresh(db_note)
    return db_note

@app.get("/api/notes/", response_model=List[schemas.NoteResponse])
async def read_notes(
    skip: int = 0, limit: int = 50,
    current_user: models.User = Depends(auth.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(models.Note)
        .where(models.Note.user_id == current_user.id)
        .order_by(models.Note.created_at.desc())
        .offset(skip).limit(limit)
    )
    return result.scalars().all()

@app.post("/api/notes/search", response_model=List[schemas.NoteResponse])
async def search_notes(
    query: schemas.SearchQuery,
    current_user: models.User = Depends(auth.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    query_embedding = await core.generate_query_embedding(query.query)
    
    # pgvector semantic search
    try:
        # PostgreSQL with pgvector semantic similarity (<=> is L2 distance, <=#> is inner product, <==> is cosine distance)
        result = await db.execute(
            select(models.Note)
            .where(models.Note.user_id == current_user.id)
            .order_by(models.Note.embedding.cosine_distance(query_embedding))
            .limit(query.limit)
        )
        return result.scalars().all()
    except Exception as e:
        # Fallback to simple text search if pgvector fails/is not installed (e.g. SQLite test setup)
        result = await db.execute(
            select(models.Note)
            .where(models.Note.user_id == current_user.id)
            .where(models.Note.content.ilike(f"%{query.query}%"))
            .limit(query.limit)
        )
        return result.scalars().all()

# --- Chat/RAG Routes ---
@app.post("/api/chat/")
async def chat_with_brain(
    query: schemas.ChatQuery,
    current_user: models.User = Depends(auth.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # 1. Find relevant notes to provide as context (RAG)
    query_embedding = await core.generate_query_embedding(query.message)
    try:
        result = await db.execute(
            select(models.Note)
            .where(models.Note.user_id == current_user.id)
            .order_by(models.Note.embedding.cosine_distance(query_embedding))
            .limit(5)
        )
        context_notes = result.scalars().all()
    except Exception:
        # Fallback keyword approach
        result = await db.execute(
            select(models.Note)
            .where(models.Note.user_id == current_user.id)
            .limit(5)
        )
        context_notes = result.scalars().all()
        
    # 2. Get AI Response
    ai_response = await core.generate_rag_response(query.message, context_notes)
    
    return {"reply": ai_response, "sources": [str(n.id) for n in context_notes]}

@app.get("/")
def root():
    return {"message": "BrainBase API is running"}
