import os
import json
import openai
from dotenv import load_dotenv

load_dotenv()

openai_api_key = os.getenv("OPENAI_API_KEY", "mock-key")
client = openai.AsyncClient(api_key=openai_api_key)

async def process_note_ai(content: str):
    """
    Generate summary, tags, and embeddings for a given note's content.
    If no real API key is provided, returns mock data for demonstration.
    """
    if openai_api_key == "mock-key":
        return {
            "summary": "This is an auto-generated AI summary of the note, highlighting the key concepts and ideas captured.",
            "tags": ["knowledge", "ai", "productivity"],
            "embedding": [0.0] * 1536
        }
        
    try:
        # 1. Generate Completion (Summary & Tags)
        prompt = f"Analyze the following text. Provide a 2-sentence summary and up to 5 relevant tags. Format as JSON with keys 'summary' and 'tags'.\n\nText: {content}"
        
        response = await client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "system", "content": "You are a helpful knowledge management assistant."},
                      {"role": "user", "content": prompt}],
            response_format={ "type": "json_object" }
        )
        
        result = json.loads(response.choices[0].message.content)
        summary = result.get("summary", "")
        tags = result.get("tags", [])
        
        # 2. Generate Embedding
        embed_response = await client.embeddings.create(
            input=content,
            model="text-embedding-3-small"
        )
        embedding = embed_response.data[0].embedding
        
        return {
            "summary": summary,
            "tags": tags,
            "embedding": embedding
        }
    except Exception as e:
        print(f"AI Process Error: {e}")
        return {
            "summary": "Failed to generate summary.",
            "tags": [],
            "embedding": [0.0] * 1536
        }

async def generate_rag_response(query: str, context_notes: list):
    """
    Given a user query and a list of relevant note contents, generate an AI response.
    """
    if openai_api_key == "mock-key":
        return "Based on your notes, this is a simulated RAG response. Setup your OPENAI_API_KEY to see real insights!"
        
    try:
        context_text = "\\n\\n".join([f"Note: {n.title}\\n{n.content}" for n in context_notes])
        
        system_msg = "You are BrainBase, a personal AI second brain. Answer the user's question based ONLY on the provided context notes. If the answer is not in the notes, say so gently."
        user_msg = f"Context:\\n{context_text}\\n\\nQuestion: {query}"
        
        response = await client.chat.completions.create(
            model="gpt-4-turbo-preview",
            messages=[
                {"role": "system", "content": system_msg},
                {"role": "user", "content": user_msg}
            ]
        )
        return response.choices[0].message.content
        
    except Exception as e:
        print(f"RAG Error: {e}")
        return "Sorry, I encountered an error while searching your knowledge base."

async def generate_query_embedding(query: str):
    if openai_api_key == "mock-key":
        return [0.0] * 1536
    
    embed_response = await client.embeddings.create(
        input=query,
        model="text-embedding-3-small"
    )
    return embed_response.data[0].embedding
