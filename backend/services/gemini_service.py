
"""
UbatCare - Gemini Service

Handles communication with the Google Gemini API.
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai


# Locate and load the backend .env file
BACKEND_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = BACKEND_DIR / ".env"

load_dotenv(ENV_FILE)

# Retrieve the API key
API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY is missing from the .env file.")

# Initialise Gemini client
client = genai.Client(api_key=API_KEY)


def test_gemini_connection():
    """
    Send a simple test request to Gemini.

    Returns:
        str: Gemini's text response.
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents="Reply with exactly: Gemini connection successful."
    )

    return response.text


if __name__ == "__main__":
    print(test_gemini_connection())
