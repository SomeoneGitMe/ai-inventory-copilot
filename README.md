🤖 AI Inventory Copilot
A production-ready backend API that allows users to manage a database using natural language. Instead of writing SQL or using a dashboard, users can simply type "Add 15 laptops" or "How many keyboards do we have?" and the AI will execute the database operations automatically.

🧠 How It Works
This project leverages LLM Function Calling (Tool Use). The FastAPI backend receives the user's text, passes it to the LLM, and provides the LLM with a schema of available Python functions (add_item, get_inventory). The LLM decides which function to use, generates the correct arguments in JSON, and the backend executes the Python function against a live SQLite database.

🛠 Tech Stack
Backend: Python, FastAPI, Uvicorn
Database: SQLite3
AI/LLM: Groq (Llama-3.1-8b-instant) via the OpenAI Python SDK
Architecture: Asynchronous API, LLM Tool Use, Error Handling (Try/Except)