from pydantic import BaseModel, EmailStr
from typing import List, Optional
from datetime import datetime
from uuid import UUID

# User Schemas
class UserCreate(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: UUID
    email: EmailStr
    created_at: datetime
    
    class Config:
        from_attributes = True

# Token Schemas
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None

# Note Schemas
class NoteCreate(BaseModel):
    title: str
    content: str
    source_url: Optional[str] = None

class NoteResponse(BaseModel):
    id: UUID
    title: str
    content: str
    source_url: Optional[str] = None
    summary: Optional[str] = None
    tags: Optional[List[str]] = None
    created_at: datetime

    class Config:
        from_attributes = True

class SearchQuery(BaseModel):
    query: str
    limit: int = 5

class ChatQuery(BaseModel):
    message: str
    history: Optional[List[dict]] = []
