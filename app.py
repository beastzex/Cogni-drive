import os
import google.generativeai as genai
from flask import Flask, render_template, jsonify, request, url_for
from dotenv import load_dotenv
import re
import json
from googleapiclient.discovery import build
import requests  
import base64    

# Load environment variables from .env file
load_dotenv()

# --- Initialize the Flask app ---
app = Flask(__name__)

# --- Configure Gemini AI ---
try:
    genai.configure(api_key=os.environ["GOOGLE_API_KEY"])
    generation_config = genai.GenerationConfig(
        response_mime_type="application/json",
    )
    model = genai.GenerativeModel(
        'gemini-2.5-flash',
        generation_config=generation_config
    )
    print("Gemini Pro model configured successfully!")
except Exception as e:
    print(f"An unexpected error occurred during Gemini configuration: {e}")
    model = None

# --- Configure Google Search API ---
try:
    SEARCH_API_KEY = os.environ["SEARCH_API_KEY"]
    SEARCH_ENGINE_ID = os.environ["SEARCH_ENGINE_ID"]
    search_service = build("customsearch", "v1", developerKey=SEARCH_API_KEY)
    print("Google Custom Search service configured successfully!")
except Exception as e:
    print(f"Error configuring Google Search: {e}.")
    search_service = None

# System prompt for Gemini
SYSTEM_PROMPT = """
You are Cogni-Drive, an AI voice assistant for a car. Your personality is helpful, concise, and friendly. Your response MUST be in a valid JSON format.
The JSON object must have two keys:
1. "response_text": Your conversational reply.
2. "image_query": A single, simple English keyword relevant to your response for an image search.
"""

# --- Car State Simulation ---
car_state = { "fuel_level_percent": 15, "location": "near India Gate, Delhi" }

# --- NEW: Image Search Function (with Base64 Proxy) ---
def get_image_url(query):
    """
    Searches for an image, downloads it, and returns a Base64 data URI.
    """
    # 1. Define the fallback image
    try:
        with open('static/ai.jpg', 'rb') as f:
            fallback_data = base64.b64encode(f.read()).decode('utf-8')
        fallback_image_uri = f"data:image/jpeg;base64,{fallback_data}"
    except Exception as e:
        print(f"Could not load local fallback image: {e}")
        fallback_image_uri = "" 

    if not search_service:
        print("Search service not available. Using fallback.")
        return fallback_image_uri

    try:
        # 2. Search for the image with Google
        result = search_service.cse().list(
            q=query,             
            cx=SEARCH_ENGINE_ID, 
            searchType='image',  
            num=1,               
            imgSize='LARGE',     # <-- THE FIX IS HERE
            safe='high'          
        ).execute()
        
        if 'items' not in result or len(result['items']) == 0:
            print(f"No image results for '{query}'. Using fallback.")
            return fallback_image_uri
            
        image_url = result['items'][0]['link']

        # 3. Download the image (the proxy part)
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
        response = requests.get(image_url, headers=headers, timeout=5)
        response.raise_for_status() 

        # 4. Encode the image to Base64
        mime_type = response.headers.get('Content-Type', 'image/jpeg')
        image_data = base64.b64encode(response.content).decode('utf-8')
        
        # 5. Return the Data URI
        data_uri = f"data:{mime_type};base64,{image_data}"
        return data_uri
    
    except Exception as e:
        print(f"Error during image proxy for '{query}': {e}")
        return fallback_image_uri

# --- App Routes ---

@app.route('/')
def index():
    """Renders the main HTML page."""
    return render_template('index.html', version="v5.1 (FIXED)")

@app.route('/api/ask', methods=['POST'])
def ask_api():
    """
    Handles the user's voice prompt.
    """
    if model is None:
        return jsonify({"status": "error", "message": "AI model is not configured."}), 500

    data = request.get_json()
    user_prompt = data.get('prompt', '').lower()

    # --- Proactive Trigger Check (Now uses smart proxy) ---
    if re.search(r'\bfuel\b', user_prompt) and car_state["fuel_level_percent"] < 20:
        response = {
            "status": "proactive_offer",
            "message": f"Your fuel is at {car_state['fuel_level_percent']}%. There is a Bharat Petroleum 2 km ahead. I can pre-pay. Should I proceed?",
            "action_type": "PREPAY_FUEL",
            "place_name": "Bharat Petroleum",
            "image_url": get_image_url("Bharat Petroleum gas station logo"),
            "crowd_level": "Low (2 min wait)",
            "map_query": "Bharat Petroleum near India Gate Delhi"
        }
        return jsonify(response)
    
    if re.search(r'\bhungry\b|\bcoffee\b', user_prompt):
        response = {
            "status": "proactive_offer",
            "message": "I see a Cafe Coffee Day nearby. I can place your usual order for pickup. Should I?",
            "action_type": "ORDER_COFFEE",
            "place_name": "Cafe Coffee Day",
            "image_url": get_image_url("Cafe Coffee Day shop"),
            "crowd_level": "Busy (10 min wait)",
            "map_query": "Cafe Coffee Day near India Gate Delhi"
        }
        return jsonify(response)

    # --- General AI (Now uses smart proxy) ---
    try:
        full_prompt = f"{SYSTEM_PROMPT}\n\nUser: {user_prompt}"
        ai_response = model.generate_content(full_prompt)
        
        cleaned_json_string = re.sub(r'```json\s*|\s*```', '', ai_response.text, flags=re.DOTALL)
        ai_json_response = json.loads(cleaned_json_string)
        
        response_text = ai_json_response.get("response_text", "Sorry, I had an error.")
        image_query = ai_json_response.get("image_query", "abstract tech")
        
        image_url = get_image_url(image_query) # Get the Base64 Data URI

        return jsonify({
            "status": "success",
            "response_text": response_text,
            "image_url": image_url 
        })
        
    except Exception as e:
        print(f"Gemini API or JSON parsing error: {e}")
        return jsonify({
            "status": "success",
            "response_text": "Sorry, I'm having a little trouble thinking right now.",
            "image_url": get_image_url("error cog") # Fallback
        }), 500

@app.route('/api/confirm_action', methods=['POST'])
def confirm_action():
    data = request.get_json()
    action_type = data.get('action_type')
    confirmation = data.get('confirmation')
    if confirmation == 'yes':
        if action_type == 'PREPAY_FUEL':
            car_state["fuel_level_percent"] = 100
            message = "Confirmed. Fuel has been pre-paid."
        elif action_type == 'ORDER_COFFEE':
            message = "Done. Your coffee is ordered."
        else:
            message = "Action confirmed."
    else: 
        message = "Okay, I've cancelled the request."
    
    return jsonify({
        "status": "success", 
        "response_text": message, 
        "image_url": get_image_url("confirmation checkmark") 
    })

# --- Main execution ---
if __name__ == '__main__':
    app.run(debug=True, port=5000)