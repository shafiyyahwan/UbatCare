"""
UbatCare - OCR Service

Handles medication label image processing and
information extraction using the Gemini API.

The values returned here are shaped to match the frontend
medicine form: times as HH:MM, frequency as a whole number,
units and meal instructions from fixed lists, expiry as YYYY-MM-DD.
Anything that cannot be matched safely is returned as null
instead of being guessed.
"""

import calendar
import json
import re
from datetime import date

from backend.services.gemini_service import generate_image_content


# ---------------------------------------------------------------------
# Allowed values (must match the frontend form lists)
# ---------------------------------------------------------------------

ALLOWED_UNITS = [
    "Tablet(s)",
    "Capsule(s)",
    "mL",
    "mg",
    "Drop(s)",
    "Puff(s)",
    "Sachet(s)",
    "Other",
]

UNIT_ALIASES = {
    "tablet": "Tablet(s)",
    "tablets": "Tablet(s)",
    "tab": "Tablet(s)",
    "tabs": "Tablet(s)",
    "capsule": "Capsule(s)",
    "capsules": "Capsule(s)",
    "cap": "Capsule(s)",
    "caps": "Capsule(s)",
    "ml": "mL",
    "drop": "Drop(s)",
    "drops": "Drop(s)",
    "puff": "Puff(s)",
    "puffs": "Puff(s)",
    "sachet": "Sachet(s)",
    "sachets": "Sachet(s)",
}

ALLOWED_MEALS = [
    "Before food",
    "After food",
    "With food",
    "With or without food",
]

EMPTY_TEXT_VALUES = {"null", "none", "n/a", "na", "-", ""}

FRACTIONS = {"½": 0.5, "¼": 0.25, "¾": 0.75}


# ---------------------------------------------------------------------
# Value cleaning helpers
# ---------------------------------------------------------------------

def clean_text(value):
    """Return a trimmed string, or None when empty or not text."""

    if isinstance(value, bool) or value is None:
        return None

    if isinstance(value, (int, float)):
        value = str(value)

    if not isinstance(value, str):
        return None

    value = value.strip()

    if value.lower() in EMPTY_TEXT_VALUES:
        return None

    return value


def normalise_amount(value):
    """Return the amount per dose as a positive number string, or None."""

    if isinstance(value, bool) or value is None:
        return None

    if isinstance(value, (int, float)):
        number = float(value)

    elif isinstance(value, str):
        text = value.strip()

        if text in FRACTIONS:
            number = FRACTIONS[text]
        else:
            fraction = re.fullmatch(r"(\d+)\s*/\s*(\d+)", text)

            if fraction:
                denominator = int(fraction.group(2))

                if denominator == 0:
                    return None

                number = int(fraction.group(1)) / denominator
            else:
                try:
                    number = float(text)
                except ValueError:
                    return None
    else:
        return None

    if number <= 0 or number > 1000:
        return None

    if number == int(number):
        return str(int(number))

    return str(round(number, 3))


def normalise_unit(value):
    """Return a unit from the allowed list, or None."""

    text = clean_text(value)

    if not text:
        return None

    lowered = text.lower()

    for unit in ALLOWED_UNITS:
        if unit.lower() == lowered:
            return unit

    return UNIT_ALIASES.get(lowered)


def normalise_meal(value):
    """Return a meal instruction from the allowed list, or None."""

    text = clean_text(value)

    if not text:
        return None

    lowered = text.lower()

    for meal in ALLOWED_MEALS:
        if meal.lower() == lowered:
            return meal

    return None


def normalise_frequency(value):
    """Return doses per day as a whole number from 1 to 24, or None."""

    if isinstance(value, bool) or value is None:
        return None

    if isinstance(value, str):
        try:
            value = float(value.strip())
        except ValueError:
            return None

    if isinstance(value, (int, float)) and float(value).is_integer():
        number = int(value)

        if 1 <= number <= 24:
            return number

    return None


def normalise_times(values):
    """Return a sorted list of unique HH:MM (24-hour) times."""

    if not isinstance(values, list):
        return []

    pattern = re.compile(
        r"^\s*(\d{1,2})(?:[:.](\d{2}))?\s*(?:([ap])\.?m\.?)?\s*$",
        re.IGNORECASE,
    )

    result = set()

    for item in values:
        if not isinstance(item, str):
            continue

        match = pattern.match(item)

        if not match:
            continue

        hour = int(match.group(1))
        minute_text = match.group(2)
        meridian = match.group(3)

        # A bare number such as "8" is not a clear clock time.
        if minute_text is None and meridian is None:
            continue

        minute = int(minute_text) if minute_text else 0

        if minute > 59:
            continue

        if meridian:
            if hour < 1 or hour > 12:
                continue

            hour = hour % 12

            if meridian.lower() == "p":
                hour += 12

        elif hour > 23:
            continue

        result.add(f"{hour:02d}:{minute:02d}")

    return sorted(result)


def build_date(year, month, day):
    """Return an ISO date string for a real calendar date, or None."""

    try:
        if not 2000 <= year <= 2100:
            return None

        return date(year, month, day).isoformat()
    except ValueError:
        return None


def validate_expiry_date(expiry_date):
    """
    Convert an extracted expiry date to YYYY-MM-DD.

    Returns None when the date is missing, invalid or ambiguous
    (for example 03/04/2027, which could be 3 April or 4 March).
    A month and year only (such as "05/2027" or "MAY 2027") is
    returned as the last day of that month.
    """

    text = clean_text(expiry_date)

    if not text:
        return None

    # YYYY-MM-DD, YYYY/MM/DD
    match = re.fullmatch(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", text)

    if match:
        return build_date(
            int(match.group(1)), int(match.group(2)), int(match.group(3))
        )

    # DD/MM/YYYY or MM/DD/YYYY
    match = re.fullmatch(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})", text)

    if match:
        first = int(match.group(1))
        second = int(match.group(2))
        year = int(match.group(3))

        if first > 12 and second <= 12:
            day, month = first, second
        elif second > 12 and first <= 12:
            month, day = first, second
        elif first == second:
            day = month = first
        else:
            return None  # ambiguous

        return build_date(year, month, day)

    # MM/YYYY
    match = re.fullmatch(r"(\d{1,2})[-/.](\d{4})", text)

    if match:
        month = int(match.group(1))
        year = int(match.group(2))

        if 1 <= month <= 12:
            return build_date(year, month, calendar.monthrange(year, month)[1])

        return None

    # YYYY-MM
    match = re.fullmatch(r"(\d{4})[-/.](\d{1,2})", text)

    if match:
        year = int(match.group(1))
        month = int(match.group(2))

        if 1 <= month <= 12:
            return build_date(year, month, calendar.monthrange(year, month)[1])

        return None

    # Month name and year, e.g. "MAY 2027" or "May-2027"
    match = re.fullmatch(r"([A-Za-z]{3,9})[\s\-/.,]+(\d{4})", text)

    if match:
        month_names = {
            name.lower(): number
            for number, name in enumerate(calendar.month_name)
            if name
        }
        month_abbr = {
            name.lower(): number
            for number, name in enumerate(calendar.month_abbr)
            if name
        }

        key = match.group(1).lower()
        month = month_names.get(key) or month_abbr.get(key)
        year = int(match.group(2))

        if month:
            return build_date(year, month, calendar.monthrange(year, month)[1])

    return None


def parse_json_object(response_text):
    """Turn Gemini's text response into a Python dictionary."""

    cleaned = response_text.strip()

    cleaned = re.sub(
        r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE
    )
    cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        # Fall back to the first {...} block in the response.
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)

        if not match:
            raise ValueError("Unable to extract valid medication information.")

        try:
            data = json.loads(match.group(0))
        except json.JSONDecodeError:
            raise ValueError("Unable to extract valid medication information.")

    if not isinstance(data, dict):
        raise ValueError("Gemini response is not a JSON object.")

    return data


# ---------------------------------------------------------------------
# Main OCR function
# ---------------------------------------------------------------------

PROMPT = """
You are an OCR assistant for UbatCare, a medication
management platform.

Extract medication information from the provided
medication packaging or dispensing label.

The label may be in English, Malay or a mixture of both.

MEDICATION NAME
Extract only the medication brand or generic name.

Exclude strength, dosage quantity, dosage form,
and packaging quantity.

Preserve clinically relevant formulation identifiers
such as ER, XR, SR and CR.

Examples:
"AMOXICILLIN 250 MG CAPSULES" -> "Amoxicillin"
"VERAPAMIL ER 240 MG TABLET" -> "Verapamil ER"

Extract strength separately in the strength field.

If the medication name cannot be identified,
return null.

For example:
"VERAPAMIL ER 240 MG TABLET"

Do not shorten or replace the name with generic descriptions.
If the name cannot be identified, return null.

PURPOSE
Extract the medication purpose only if it is explicitly
printed on the label.
Do not determine the purpose based on your medical knowledge.
Otherwise, return null.

STRENGTH
Extract the medicine strength exactly as printed.
For example: "500 mg".
Otherwise, return null.

AMOUNT AND UNIT
Extract the quantity per dose from the printed dosage
instructions, including instructions written in uppercase.

Examples:
"TAKE 1 CAPSULE BY MOUTH" -> amount: "1", unit: "Capsule(s)"
"Take 2 tablets" -> amount: "2", unit: "Tablet(s)"
"Take 5 mL" -> amount: "5", unit: "mL"
"1 kapsul" -> amount: "1", unit: "Capsule(s)"
"2 titik" -> amount: "2", unit: "Drop(s)"

Supported units:
Tablet(s), Capsule(s), mL, mg, Drop(s), Puff(s),
Sachet(s), Other.

Distinguish between:
- Strength: e.g. 250 mg.
- Amount per dose: e.g. 1 capsule.
- Total quantity supplied: e.g. QTY: 28.

Return amount as a numeric string.
Return null only for fields that cannot be identified
from the printed instructions.

Do not guess or calculate missing dosage information.

FREQUENCY
Extract the number of doses per day only when explicitly
stated in the dosage instructions.

Examples:
"Once daily", "sekali sehari", "1 kali sehari", "OD" -> 1
"Twice daily", "dua kali sehari", "2 kali sehari", "BD" -> 2
"Three times daily", "tiga kali sehari", "3 kali sehari", "TDS" -> 3
"Four times daily", "empat kali sehari", "4 kali sehari", "QID" -> 4

Return a number, not a sentence.
Do not infer frequency from other information.
If unclear or not stated, return null.

TIMES
Extract exact clock times only when they are explicitly
printed on the label.

Examples:
"8:00 AM" or "20:00".

Do not invent times based on the frequency.
If no exact times are printed, return an empty array.

MEAL INSTRUCTION
Extract meal instructions only when explicitly printed.

Use one of these values where applicable:
"Before food"
"After food"
"With food"
"With or without food"

Examples:
"selepas makan", "lepas makan" -> "After food"
"sebelum makan" -> "Before food"
"bersama makanan", "semasa makan" -> "With food"

Do not infer meal instructions.
If no meal instruction is visible, return null.

QUANTITY SUPPLIED
Extract the total quantity supplied only when explicitly
stated on the packaging or dispensing label.

Do not confuse this with the amount taken per dose.
Otherwise, return null.

MANUFACTURER
Extract the company explicitly identified by "Manufactured
by".

If both "Manufactured for" and "Manufactured by" appear,
prioritise "Manufactured by".

Do not confuse distributors, marketing companies or
companies listed under "Manufactured for" with the
manufacturer.

If unclear, return null.

MEDICINE SOURCE
Extract the medicine source only if explicitly printed,
such as a pharmacy or clinic name.

Do not guess the source.
Otherwise, return null.

EXPIRY DATE
Extract the expiry date explicitly identified by labels
such as "EXP", "Expiry Date", "Expiration Date",
"Use By" or "Tarikh Luput".

Recognise different date formats, including but not limited to:
- DD/MM/YYYY
- MM/DD/YYYY
- DD/MM/YY
- MM/DD/YY
- YYYY-MM-DD
- DD-MM-YYYY
- DD MMM YYYY
- MMM DD, YYYY
- MM/YYYY
- MM/YY
- MMM YYYY
- YYYY/MM

Normalise unambiguous complete dates to YYYY-MM-DD.

For month-and-year-only dates, preserve the available
information without inventing a specific day.

If the date format is ambiguous, require manual verification.

Do not confuse expiry dates with manufacturing,
dispensing or prescription dates.

Return null if missing or unreadable.

DOSAGE INSTRUCTION
Preserve the complete prescribed dosage instruction
exactly as printed.

Do not paraphrase, correct, translate or create instructions.

ADDITIONAL INSTRUCTIONS
Extract other printed directions and warnings, such as
"Take with food", "Take before eating" or
"May cause drowsiness".

Keep these separate from the main dosage instruction.
If none are visible, return null.

GENERAL RULES
- Extract only information clearly visible in the image.
- Do not guess, assume, invent or interpret missing details.
- Do not create medication schedules or dosage instructions.
- Do not provide medical advice.
- Return null for missing text fields.
- Return an empty array for missing times.
- Return frequency as a number or null.
- Return amount as a string or null.
- Return a valid JSON object only.
- Do not include Markdown code fences or explanations.

Use this exact JSON structure:

{
    "medication_name": null,
    "purpose": null,
    "strength": null,
    "amount": null,
    "unit": null,
    "frequency": null,
    "times": [],
    "meal_instruction": null,
    "quantity_supplied": null,
    "manufacturer": null,
    "medicine_source": null,
    "expiry_date": null,
    "dosage_instruction": null,
    "additional_instructions": null
}
"""


def extract_medication_information(image):
    """
    Extract medication information from an uploaded image.

    Args:
        image: Uploaded medication label image from Flask
               or a normal Python file object.

    Returns:
        dict: Extracted medication information, cleaned so the
              frontend form can use every value directly.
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
        prompt=PROMPT,
    )

    # Check Gemini response
    if not response:
        raise ValueError("Gemini returned an empty response.")

    raw = parse_json_object(response)

    # Clean every field so only safe, usable values reach the frontend.
    amount = normalise_amount(raw.get("amount"))
    unit = normalise_unit(raw.get("unit")) if amount else None

    frequency = normalise_frequency(raw.get("frequency"))
    times = normalise_times(raw.get("times"))

    # Printed times that do not match the printed frequency are
    # unreliable, so the user will choose the times instead.
    if frequency and times and len(times) != frequency:
        times = []

    return {
        "medication_name": clean_text(raw.get("medication_name")),
        "purpose": clean_text(raw.get("purpose")),
        "strength": clean_text(raw.get("strength")),
        "amount": amount,
        "unit": unit,
        "frequency": frequency,
        "times": times,
        "meal_instruction": normalise_meal(raw.get("meal_instruction")),
        "quantity_supplied": clean_text(raw.get("quantity_supplied")),
        "manufacturer": clean_text(raw.get("manufacturer")),
        "medicine_source": clean_text(raw.get("medicine_source")),
        "expiry_date": validate_expiry_date(raw.get("expiry_date")),
        "dosage_instruction": clean_text(raw.get("dosage_instruction")),
        "additional_instructions": clean_text(
            raw.get("additional_instructions")
        ),
    }