# Cogni-Drive

Cogni-Drive is an AI-powered voice assistant for cars, providing helpful, concise, and friendly responses to users' prompts. It utilizes Google's Gemini AI to generate conversational replies and Google Custom Search to provide relevant images. The system is designed to proactively offer assistance based on contextual car states, such as fuel levels or user hunger.

## Features

- **Conversational AI**: Uses the Gemini 2.5 Flash model to provide intelligent, friendly responses.
- **Image Context**: Employs Google Custom Search to pull relevant images (or uses fallbacks) and converts them to base64 Data URIs, allowing dynamic UI without external image requests blocking or CORS issues.
- **Proactive Triggers**: Simulates car state monitoring (e.g., fuel level) and suggests actions like pre-paying for fuel or ordering coffee when conditions match user queries.
- **Web Interface**: Built on Flask, providing a clean API and rendering an HTML interface for the voice assistant.

## Setup Instructions

1. **Clone the repository:**
   ```bash
   git clone <repository_url>
   cd cogni-drive
   ```

2. **Create a Virtual Environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use `venv\Scripts\activate`
   ```

3. **Install Dependencies:**
   Ensure you have installed the required packages:
   ```bash
   pip install flask google-generativeai python-dotenv google-api-python-client requests
   ```

4. **Environment Variables:**
   Create a `.env` file in the root directory and add your API keys:
   ```env
   GOOGLE_API_KEY=your_gemini_api_key
   SEARCH_API_KEY=your_google_search_api_key
   SEARCH_ENGINE_ID=your_custom_search_engine_id
   ```

5. **Run the Application:**
   ```bash
   python app.py
   ```
   The application will run by default on `http://127.0.0.1:5000/`.

## API Endpoints

- `GET /`: Renders the main HTML interface.
- `POST /api/ask`: Accepts a JSON payload `{"prompt": "user voice input"}` and returns the AI's response along with a context-driven image.
- `POST /api/confirm_action`: Confirms proactive actions (e.g., `PREPAY_FUEL`, `ORDER_COFFEE`) via a JSON payload `{"action_type": "<action>", "confirmation": "yes|no"}`.
