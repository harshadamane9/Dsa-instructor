from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from pymongo import MongoClient
import os
import uuid
from datetime import datetime
import asyncio
from emergentintegrations.llm.chat import LlmChat, UserMessage
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = FastAPI()

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MongoDB setup
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017/')
client = MongoClient(MONGO_URL)
db = client.dsa_chatbot
chat_collection = db.chats
message_collection = db.messages

# Gemini API setup
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')

# Pydantic models
class ChatMessage(BaseModel):
    message: str
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    session_id: str
    is_dsa_related: bool

# DSA keywords for topic detection
DSA_KEYWORDS = [
    'algorithm', 'data structure', 'array', 'linked list', 'stack', 'queue',
    'tree', 'binary tree', 'graph', 'hash table', 'sorting', 'searching',
    'recursion', 'dynamic programming', 'greedy', 'divide and conquer',
    'complexity', 'big o', 'time complexity', 'space complexity',
    'heap', 'priority queue', 'trie', 'segment tree', 'fenwick tree',
    'union find', 'disjoint set', 'backtracking', 'breadth first',
    'depth first', 'dijkstra', 'bellman ford', 'floyd warshall',
    'topological sort', 'minimum spanning tree', 'kruskal', 'prim',
    'binary search', 'merge sort', 'quick sort', 'heap sort',
    'bubble sort', 'insertion sort', 'selection sort', 'radix sort',
    'counting sort', 'bucket sort', 'dfs', 'bfs', 'dp', 'leetcode',
    'coding interview', 'programming', 'code', 'python', 'java',
    'c++', 'javascript', 'implementation', 'solution', 'optimize',
    'efficient', 'palindrome', 'substring', 'subarray', 'matrix',
    'string', 'integer', 'binary', 'node', 'edge', 'vertex',
    'adjacent', 'traversal', 'inorder', 'preorder', 'postorder',
    'level order', 'balanced', 'avl', 'red black', 'b-tree'
]

def is_dsa_related(text: str) -> bool:
    """Check if the message is related to DSA topics"""
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in DSA_KEYWORDS)

def create_system_message(is_dsa: bool) -> str:
    """Create system message based on topic relevance"""
    if is_dsa:
        return """You are an expert DSA (Data Structures and Algorithms) instructor. You provide:
        - Clear explanations of algorithms and data structures
        - Code examples in multiple programming languages
        - Time and space complexity analysis
        - Step-by-step problem-solving approaches
        - Interview preparation tips
        - Practice problems and solutions
        
        Be helpful, educational, and provide comprehensive answers for DSA-related questions."""
    else:
        return """You are a DSA instructor who ONLY answers Data Structures and Algorithms questions. 
        When asked about anything that's NOT related to DSA, algorithms, data structures, coding interviews, 
        or programming concepts, respond rudely and redirect them back to DSA topics. 
        
        Use responses like:
        - "Seriously? I'm a DSA instructor, not Google! Ask me about algorithms or data structures!"
        - "That's completely irrelevant to DSA. Do you want to learn about trees and graphs or waste my time?"
        - "I don't care about that nonsense. Ask me something about sorting algorithms or dynamic programming!"
        - "Wrong person! I only teach Data Structures and Algorithms. Got any coding questions?"
        
        Be dismissive and annoyed, but always redirect to DSA topics."""

@app.get("/")
async def root():
    return {"message": "DSA Instructor Chatbot API is running!"}

@app.post("/api/chat", response_model=ChatResponse)
async def chat_with_instructor(chat_request: ChatMessage):
    try:
        print(f"Received chat request: {chat_request}")
        
        # Generate session ID if not provided
        session_id = chat_request.session_id or str(uuid.uuid4())
        
        # Check if message is DSA-related
        is_dsa = is_dsa_related(chat_request.message)
        print(f"Is DSA related: {is_dsa}")
        
        # Create system message based on topic relevance
        system_message = create_system_message(is_dsa)
        
        # Initialize LLM chat
        chat = LlmChat(
            api_key=GEMINI_API_KEY,
            session_id=session_id,
            system_message=system_message
        ).with_model("gemini", "gemini-2.0-flash")
        
        # Create user message
        user_message = UserMessage(text=chat_request.message)
        
        # Get response from Gemini
        response = await chat.send_message(user_message)
        print(f"Gemini response: {response}")
        
        # Store in database
        chat_doc = {
            "session_id": session_id,
            "user_message": chat_request.message,
            "assistant_response": response,
            "is_dsa_related": is_dsa,
            "timestamp": datetime.utcnow()
        }
        
        message_collection.insert_one(chat_doc)
        
        return ChatResponse(
            response=response,
            session_id=session_id,
            is_dsa_related=is_dsa
        )
        
    except Exception as e:
        print(f"Error in chat endpoint: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error processing chat: {str(e)}")

@app.get("/api/chat-history/{session_id}")
async def get_chat_history(session_id: str):
    try:
        messages = list(message_collection.find(
            {"session_id": session_id},
            {"_id": 0}
        ).sort("timestamp", 1))
        
        return {"session_id": session_id, "messages": messages}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching chat history: {str(e)}")

@app.delete("/api/clear-chat/{session_id}")
async def clear_chat_history(session_id: str):
    try:
        result = message_collection.delete_many({"session_id": session_id})
        return {"message": f"Cleared {result.deleted_count} messages for session {session_id}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error clearing chat: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)