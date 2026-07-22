🤖 AI Inventory Copilot
A production-ready backend API that allows users to manage a database using natural language. Instead of writing SQL or using a dashboard, users can simply type "Add 15 laptops" or "How many keyboards do we have?" and the AI will execute the database operations automatically.

Live Demo: (https://ai-inventory-copilot-9q27.onrender.com/docs) (Go to your Render dashboard, copy the URL for this app, and paste it here)

🧠 How It Works
This project leverages LLM Function Calling (Tool Use). The FastAPI backend receives the user's text, passes it to the LLM, and provides the LLM with a schema of available Python functions (add_item, get_inventory). The LLM decides which function to use, generates the correct arguments in JSON, and the backend executes the Python function against a live SQLite database.

🛠 Tech Stack
- Backend: Python, FastAPI, Uvicorn
- Database: SQLite3
- AI/LLM: Groq (Llama-3.1-8b-instant) via the OpenAI Python SDK
- Architecture: Asynchronous API, LLM Tool Use, Error Handling (Try/Except)

💻 Engineering Highlights
- LLM Function Calling (Tool Use): Configured the LLM to return structured JSON objects that map directly to Python functions, allowing the AI to autonomously execute add_item and get_inventory operations against the database.
- Bulletproof Error Handling: Implemented try/except blocks to catch API rate limits and JSON parsing failures, ensuring the FastAPI server never crashes during LLM inference.
- Security First Approach: Utilized python-dotenv for environment variable management, ensuring API keys are never hardcoded and are safely ignored by Git.

🚀 Getting Started
1. Clone the repository
git clone https://github.com/SomeoneGitMe/ai-inventory-copilot.gitcd ai-inventory-copilot

2. Install dependencies
bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

3. Set up environment variables
Create a .env file in the root directory and add your Groq API key:

GROQ_API_KEY=gsk_your_groq_api_key_here

4. Run the server

uvicorn main:app --reload

5. Test the API
Navigate to http://127.0.0.1:8000/docs to access the interactive FastAPI Swagger UI.
Try sending a POST request to /chat with this body:

{
  "message": "How many laptops do we currently have?"
}
