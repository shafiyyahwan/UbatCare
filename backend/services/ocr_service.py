
"""
UbatCare - OCR Service

Handles medication label image processing and
information extraction using the Gemini API.
"""

import json
import re
from datetime import datetime

from backend.services.gemini_service import generate_image_content

def validate_expiry_date(expiry_date):
    """
    Validate the extracted medicine expiry date.

    Returns the original date if valid, otherwise None.
    """

    if not expiry_date or not isinstance(expiry_date, str):
        return None

    expiry_date = expiry_date.strip()

    date_formats = [
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%Y-%m-%d",
        "%d-%m-%Y",
        "%m-%d-%Y",
        "%b %Y",
        "%B %Y"
    ]

    for date_format in date_formats:
        try:
            datetime.strptime(expiry_date, date_format)
            return expiry_date
        except ValueError:
            continue

    return None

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

    Extract the following information from the medication label:
    medication_name, strength, quantity, manufacturer,
    expiry_date, dosage_instruction and additional_instructions.

    MEDICATION INFORMATION
    Identify the complete medication product name as printed
    on the packaging or dispensing label. Preserve visible
    generic or brand names, strength when part of the product
    name, formulation (such as Tablets, Capsules or Cap), and
    identifiers such as IP, BP, USP or (ACC). For example, 
    "VERAPAMIL ER 240 MG TABLET". Do not omit the strength if 
    it appears within the printed medication name.

    Extract the strength and quantity exactly as printed.
    Quantity should only be extracted when explicitly stated.
    Do not shorten, paraphrase or replace the medication name
    with generic descriptions such as "Medicine", "Medication"
    or "Drug". If the printed name is a placeholder such as
    "XX MG TABLETS", preserve it exactly. If the name cannot
    be identified, return null rather than guessing.

    MANUFACTURER
    Extract the company explicitly identified by "Manufactured
    by". If both "Manufactured for" and "Manufactured by"
    appear, prioritise "Manufactured by". Do not confuse
    distributors, marketing companies or companies listed
    under "Manufactured for" with the manufacturer. If unclear,
    return null.

    EXPIRY DATE
    Extract the medicine's expiry date only when clearly
    identified by labels such as "EXP", "Expiry Date" or
    "Use By". Do not confuse it with filled dates or
    prescription refill deadlines. If the expiry date is
    missing, unclear or invalid, return null.

    DOSAGE AND ADDITIONAL INSTRUCTIONS
    Preserve the prescribed dosage instructions exactly as
    printed, including the amount, frequency, route and timing.

    Extract other printed directions and warnings, such as
    "Take with food", "Take before eating" or
    "May cause drowsiness", under additional_instructions.
    Keep these separate from the main dosage instruction.
    Do not include general descriptions about the medication,
    such as the condition it is prescribed for.
    If no additional directions or warnings are visible,
    return null.

    GENERAL RULES
    Extract only information clearly visible in the image.
    Do not guess, assume, invent, interpret or modify any
    missing information or printed instructions.
    Do not create or recommend dosage instructions.
    Do not provide medical advice.
    Return a valid JSON object only, without Markdown
    code fences or additional explanations.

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

        # Validate the extracted expiry date
        extracted_information["expiry_date"] = validate_expiry_date(
            extracted_information.get("expiry_date")
        )

        return extracted_information

    except json.JSONDecodeError:
        raise ValueError(
            "Unable to extract valid medication information."
        )
