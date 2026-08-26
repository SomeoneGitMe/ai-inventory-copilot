import os
import sqlite3
import json
import time
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from openai import OpenAI

# Load environment variables
load_dotenv()

# Point the OpenAI library to Groq's ultra-fast API
client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)

app = FastAPI(title="AI Inventory Copilot")

# --- Dynamic Model Router (Python Version) ---
model_cache = {"models": [], "last_fetched": 0}
CACHE_TTL = 3600  # 1 hour in seconds

def get_dynamic_model():
    now = time.time()
    
    # Return cached model if still valid
    if now - model_cache["last_fetched"] < CACHE_TTL and model_cache["models"]:
        return select_best_model(model_cache["models"])

    try:
        # Fetch live models from Groq using the OpenAI SDK
        models_data = client.models.list()
        available_models = [m.id for m in models_data.data]
        
        model_cache["models"] = available_models
        model_cache["last_fetched"] = now
        
        return select_best_model(available_models)
    except Exception as e:
        print(f"Failed to fetch models dynamically: {e}")
        return "llama-3.1-8b-instant"  # Hard fallback

def select_best_model(models):
    # Priority 1: Llama 3.3 70b
    if any("llama-3.3-70b" in m for m in models): return "llama-3.3-70b-versatile"
    # Priority 2: OpenAI GPT OSS 120b
    if any("gpt-oss-120b" in m for m in models): return "openai/gpt-oss-120b"
    # Priority 3: OpenAI GPT OSS 20b
    if any("gpt-oss-20b" in m for m in models): return "openai/gpt-oss-20b"
    # Priority 4: Llama 3.1 8b Instant
    if any("llama-3.1-8b-instant" in m for m in models): return "llama-3.1-8b-instant"
    # Absolute default
    return "llama-3.1-8b-instant"

def call_groq(messages, tools=None, tool_choice=None):
    """Wrapper to handle dynamic model routing and rate-limit fallbacks."""
    model_id = get_dynamic_model()
    kwargs = {"model": model_id, "messages": messages}
    if tools: kwargs["tools"] = tools
    if tool_choice: kwargs["tool_choice"] = tool_choice
    
    try:
        return client.chat.completions.create(**kwargs)
    except Exception as primary_error:
        print(f"Primary model {model_id} failed: {primary_error}")
        print("Falling back to openai/gpt-oss-20b to bypass rate limits...")
        
        # Fallback to the 20b model which has different rate limits
        kwargs["model"] = "openai/gpt-oss-20b"
        return client.chat.completions.create(**kwargs)

# Redirect root URL to the interactive API docs
@app.get("/")
async def root():
    return RedirectResponse(url="/docs")

# --- Database Setup ---
def init_db():
    conn = sqlite3.connect('inventory.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS items
                 (name TEXT PRIMARY KEY, quantity INTEGER)''')
    c.execute("INSERT OR IGNORE INTO items (name, quantity) VALUES ('laptop', 20)")
    c.execute("INSERT OR IGNORE INTO items (name, quantity) VALUES ('keyboard', 50)")
    conn.commit()
    conn.close()

init_db()

# --- Database Functions ---
def add_item(name: str, quantity: int):
    conn = sqlite3.connect('inventory.db')
    c = conn.cursor()
    c.execute("INSERT INTO items (name, quantity) VALUES (?, ?) ON CONFLICT(name) DO UPDATE SET quantity = quantity + ?", (name, quantity, quantity))
    conn.commit()
    conn.close()
    return {"status": "success", "message": f"Added {quantity} {name}s."}

def get_inventory():
    conn = sqlite3.connect('inventory.db')
    c = conn.cursor()
    c.execute("SELECT name, quantity FROM items")
    rows = c.fetchall()
    conn.close()
    return {"inventory": rows}

# --- AI Tool Definitions ---
tools = [
    {
        "type": "function",
        "function": {
            "name": "add_item",
            "description": "Add a specific quantity of an item to the inventory database.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "The name of the item to add."},
                    "quantity": {"type": "integer", "description": "The number of items to add."}
                },
                "required": ["name", "quantity"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_inventory",
            "description": "Retrieve the current inventory list.",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    }
]

available_functions = {
    "add_item": add_item,
    "get_inventory": get_inventory
}

# --- FastAPI Endpoint ---
class UserRequest(BaseModel):
    message: str

@app.post("/chat")
async def chat_with_inventory(request: UserRequest):
    messages = [
        {"role": "system", "content": "You are an inventory management assistant. Use the provided functions to manage the database. Always confirm your actions to the user."},
        {"role": "user", "content": request.message}
    ]
    
    try:
        # Call Groq using our dynamic router wrapper
        response = call_groq(
            messages=messages,
            tools=tools,
            tool_choice="auto"
        )
        
        response_message = response.choices[0].message
        messages.append(response_message)
        
        if response_message.tool_calls:
            for tool_call in response_message.tool_calls:
                function_name = tool_call.function.name
                function_to_call = available_functions.get(function_name)
                function_args = json.loads(tool_call.function.arguments)
                
                # Execute our Python function
                function_response = function_to_call(**function_args)
                
                messages.append({
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": function_name,
                    "content": str(function_response)
                })
            
            # Second call to Groq to summarize the tool results
            second_response = call_groq(messages=messages)
            return {"reply": second_response.choices[0].message.content}
        
        return {"reply": response_message.content}

    except Exception as e:
        print(f"API Error: {e}")
        return {"reply": "The AI service is currently rate-limited or unavailable. Please try again in a few minutes."}