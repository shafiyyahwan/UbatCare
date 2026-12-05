
from flask import Flask, request, jsonify
from flask_cors import CORS

from backend.services.ocr_service import extract_medication_information

app = Flask(__name__)
CORS(app)

# Maximum image upload size: 10 MB
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024


@app.route("/")
def home():
    return "UbatCare Backend is running!"


@app.route("/api/ocr", methods=["POST"])
def process_ocr():
    # Check whether an image was uploaded
    if "image" not in request.files:
        return jsonify({
            "success": False,
            "message": "No image was uploaded."
        }), 400

    image = request.files["image"]

    # Check whether the uploaded file has a name
    if image.filename == "":
        return jsonify({
            "success": False,
            "message": "No file was selected."
        }), 400

    # Check supported image formats
    allowed_types = ["image/jpeg", "image/png", "image/webp"]

    if image.mimetype not in allowed_types:
        return jsonify({
            "success": False,
            "message": "Unsupported image format. Please upload JPG, PNG or WEBP."
        }), 400

    try:
        # Extract medication information using the OCR service
        extracted_information = extract_medication_information(image)

        return jsonify({
            "success": True,
            "message": "Medication information extracted successfully.",
            "data": extracted_information
        }), 200

    except ValueError as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except Exception:
        app.logger.exception("OCR processing failed.")

        return jsonify({
            "success": False,
            "message": "Unable to process the image. Please try again."
        }), 500


@app.errorhandler(413)
def file_too_large(error):
    return jsonify({
        "success": False,
        "message": "Image is too large. Maximum upload size is 10 MB."
    }), 413


if __name__ == "__main__":
    app.run(debug=True)
