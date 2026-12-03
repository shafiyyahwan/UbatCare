
"""
UbatCare - Gemini Service

Handles communication with the Google Gemini API.
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types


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

# Gemini model used by UbatCare
MODEL_NAME = "gemini-3.5-flash-lite"


def test_gemini_connection():
    """
    Test the Gemini API connection.

    Returns:
        str: Gemini's text response.
    """

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents="Reply with exactly: Gemini connection successful."
    )

    return response.text


def generate_image_content(image_bytes, mime_type, prompt):
    """
    Send an image and prompt to Gemini for analysis.

    Args:
        image_bytes: Image data in bytes.
        mime_type: Image format, such as image/jpeg or image/png.
        prompt: Instructions for analysing the image.

    Returns:
        str: Gemini's text response.
    """

    image_part = types.Part.from_bytes(
        data=image_bytes,
        mime_type=mime_type
    )

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=[
            prompt,
            image_part
        ]
    )

    return response.text


if __name__ == "__main__":
    print(test_gemini_connection())
