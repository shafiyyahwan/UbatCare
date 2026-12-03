
"""
UbatCare - OCR Service

Handles medication label image processing and
information extraction using the Gemini API.
"""

import json
import re

from backend.services.gemini_service import generate_image_content


def extract_medication_information(image):
    """
    Extract medication information from an uploaded image.

    Args:
        image: Uploaded medication label image from Flask
               or a normal Python file object.

    Returns:
        dict: Extracted medication information.
    """

    prompt = """
    You are an OCR assistant for UbatCare, a medication
    management platform.

    Extract the following information from the medication
    label image:

    1. medication_name
    2. strength
    3. quantity
    4. manufacturer
    5. expiry_date
    6. dosage_instruction
    7. additional_instructions

    Important instructions:
    - Extract only information clearly visible in the image.
    - Preserve the complete printed medication name,
      including words such as Tablets, IP, BP or USP.
    - Extract the strength exactly as printed.
    - Extract quantity only if explicitly stated.
    - Extract the company explicitly identified by "Manufactured by"
      as the manufacturer.
    - If both "Manufactured for" and "Manufactured by" appear,
      prioritise "Manufactured by".
    - Do not confuse distributors, marketing companies, or
      companies listed under "Manufactured for" with the manufacturer.
    - If the manufacturer cannot be identified clearly, return null.

    - Extract the medicine's expiry date only when clearly
      identified as its expiry or use-by date.
    - Do not use filled dates or prescription refill deadlines
      as the medicine's expiry date.
    - If the medicine's expiry date is unclear or not visible,
      return null.

    - Preserve the prescribed dosage instructions exactly as printed.
    - Dosage instructions include the amount, frequency, route
      and prescribed timing of taking the medicine.
    - Extract separate directions and warnings, such as
      "Take with food", "Take before eating" or
      "May cause drowsiness", under additional_instructions.
    - Do not combine additional directions or warnings with
      the main dosage instruction unless they are printed
      together as one instruction.
    - If no additional directions or warnings are visible,
      return null.

    - Do not guess, assume, or invent missing information.
    - If information is missing or unclear, return null.
    - Do not create or recommend dosage instructions.
    - Do not provide medical advice.
    - Do not interpret or modify the printed instructions.
    - Return a valid JSON object only.
    - Do not include Markdown code fences or explanations.

    Use this exact JSON structure:

    {
        "medication_name": null,
        "strength": null,
        "quantity": null,
        "manufacturer": null,
        "expiry_date": null,
        "dosage_instruction": null,
        "additional_instructions": null
    }
    """

    # Read the image
    image_bytes = image.read()

    if not image_bytes:
        raise ValueError("The uploaded image is empty.")

    # Get the image MIME type
    mime_type = getattr(image, "mimetype", "image/jpeg")

    # Send image to Gemini
    response = generate_image_content(
        image_bytes=image_bytes,
        mime_type=mime_type,
        prompt=prompt
    )

    # Check Gemini response
    if not response:
        raise ValueError("Gemini returned an empty response.")

    # Remove Markdown code fences if present
    cleaned_response = response.strip()

    cleaned_response = re.sub(
        r"^```(?:json)?\s*",
        "",
        cleaned_response,
        flags=re.IGNORECASE
    )

    cleaned_response = re.sub(
        r"\s*```$",
        "",
        cleaned_response
    )

    # Convert Gemini response into a Python dictionary
    try:
        extracted_information = json.loads(cleaned_response)

        if not isinstance(extracted_information, dict):
            raise ValueError("Gemini response is not a JSON object.")

        # Check that all required fields are present
        required_fields = [
            "medication_name",
            "strength",
            "quantity",
            "manufacturer",
            "expiry_date",
            "dosage_instruction",
            "additional_instructions"
        ]

        for field in required_fields:
            if field not in extracted_information:
                extracted_information[field] = None

        return extracted_information

    except json.JSONDecodeError:
        raise ValueError(
            "Unable to extract valid medication information."
        )
