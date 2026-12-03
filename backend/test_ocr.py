
from pathlib import Path

from backend.services.ocr_service import extract_medication_information


# Locate the test image
IMAGE_PATH = Path(__file__).parent / "test_images" / "amoxicillin.jpg"

# Open and process the image
with open(IMAGE_PATH, "rb") as image:
    result = extract_medication_information(image)

# Display extracted information
print("\n===== UBATCARE OCR RESULT =====")

for field, value in result.items():
    print(f"{field}: {value}")
