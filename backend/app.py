
from flask import Flask, request, jsonify
from flask_cors import CORS
from firebase_admin import auth
from backend.services.pairing_service import (
    generate_pairing_code,
    request_pairing,
    get_pending_requests,
    respond_to_request,
    get_connected_users,
    get_outgoing_requests,
    disconnect_pairing
)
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

@app.route("/api/pairing/generate", methods=["POST"])
def generate_code():
    authorization = request.headers.get("Authorization", "")

    if not authorization.startswith("Bearer "):
        return jsonify({
            "success": False,
            "message": "Authentication required."
        }), 401

    token = authorization.split(" ", 1)[1]

    try:
        decoded_token = auth.verify_id_token(token)
        elderly_id = decoded_token["uid"]
    except Exception:
        return jsonify({
            "success": False,
            "message": "Invalid authentication token."
        }), 401

    try:
        result = generate_pairing_code(elderly_id)

        return jsonify({
            "success": True,
            "data": result
        }), 200

    except ValueError as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except Exception:
        app.logger.exception("Pairing code generation failed.")

        return jsonify({
            "success": False,
            "message": "Unable to generate pairing code."
        }), 500
@app.route("/api/pairing/request", methods=["POST"])
def submit_pairing_request():
    authorization = request.headers.get("Authorization", "")

    if not authorization.startswith("Bearer "):
        return jsonify({
            "success": False,
            "message": "Authentication required."
        }), 401

    token = authorization.split(" ", 1)[1]

    try:
        decoded_token = auth.verify_id_token(token)
        caregiver_id = decoded_token["uid"]

    except Exception:
        return jsonify({
            "success": False,
            "message": "Invalid authentication token."
        }), 401

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "message": "Invalid request data."
        }), 400

    code = data.get("code", "")

    if not isinstance(code, str):
        return jsonify({
            "success": False,
            "message": "Invalid pairing code."
        }), 400

    try:
        result = request_pairing(caregiver_id, code.strip())

        return jsonify({
            "success": True,
            "message": "Pairing request sent successfully.",
            "data": result
        }), 201

    except ValueError as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except Exception:
        app.logger.exception("Pairing request failed.")

        return jsonify({
            "success": False,
            "message": "Unable to send pairing request."
        }), 500
    
@app.route("/api/pairing/pending", methods=["GET"])
def pending_pairing_requests():
    authorization = request.headers.get("Authorization", "")

    if not authorization.startswith("Bearer "):
        return jsonify({
            "success": False,
            "message": "Authentication required."
        }), 401

    token = authorization.split(" ", 1)[1]

    try:
        decoded_token = auth.verify_id_token(token)
        elderly_id = decoded_token["uid"]

    except Exception:
        return jsonify({
            "success": False,
            "message": "Invalid authentication token."
        }), 401

    try:
        result = get_pending_requests(elderly_id)

        return jsonify({
            "success": True,
            "data": result
        }), 200

    except ValueError as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except Exception:
        app.logger.exception("Failed to retrieve pairing requests.")

        return jsonify({
            "success": False,
            "message": "Unable to retrieve pairing requests."
        }), 500
@app.route("/api/pairing/respond", methods=["POST"])
def respond_pairing_request():
    authorization = request.headers.get("Authorization", "")

    if not authorization.startswith("Bearer "):
        return jsonify({
            "success": False,
            "message": "Authentication required."
        }), 401

    try:
        token = authorization.split(" ", 1)[1]
        decoded_token = auth.verify_id_token(token)
        elderly_id = decoded_token["uid"]

    except Exception:
        return jsonify({
            "success": False,
            "message": "Invalid authentication token."
        }), 401

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "message": "Invalid request data."
        }), 400

    request_id = data.get("requestId")
    action = data.get("action")

    if (
        not isinstance(request_id, str)
        or not request_id
        or "/" in request_id
        or action not in ["approve", "reject"]
    ):
        return jsonify({
            "success": False,
            "message": "Invalid request or action."
        }), 400

    try:
        result = respond_to_request(
            elderly_id,
            request_id,
            action
        )

        return jsonify({
            "success": True,
            "data": result
        }), 200

    except ValueError as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except Exception:
        app.logger.exception("Pairing response failed.")

        return jsonify({
            "success": False,
            "message": "Unable to process request."
        }), 500
        
@app.route("/api/pairing/connected", methods=["GET"])
def connected_users():
    auth_header = request.headers.get("Authorization", "")

    if not auth_header.startswith("Bearer "):
        return jsonify({
            "success": False,
            "message": "Unauthorized."
        }), 401

    try:
        token = auth_header.split(" ", 1)[1]
        decoded_token = auth.verify_id_token(token)
        user_id = decoded_token["uid"]

    except Exception:
        return jsonify({
            "success": False,
            "message": "Invalid authentication token."
        }), 401

    try:
        users = get_connected_users(user_id)

        return jsonify({
            "success": True,
            "data": users
        }), 200

    except ValueError as e:
        return jsonify({
            "success": False,
            "message": str(e)
        }), 400

    except Exception:
        app.logger.exception("Failed to retrieve connected users.")

        return jsonify({
            "success": False,
            "message": "Failed to retrieve connected users."
        }), 500

@app.route("/api/pairing/outgoing", methods=["GET"])
def outgoing_pairing_requests():
    auth_header = request.headers.get("Authorization", "")

    if not auth_header.startswith("Bearer "):
        return jsonify({
            "success": False,
            "message": "Missing authorization token."
        }), 401

    try:
        token = auth_header.split(" ", 1)[1]
        decoded_token = auth.verify_id_token(token)
        caregiver_id = decoded_token["uid"]

    except Exception:
        return jsonify({
            "success": False,
            "message": "Invalid authorization token."
        }), 401

    try:
        data = get_outgoing_requests(caregiver_id)

        return jsonify({
            "success": True,
            "data": data
        }), 200

    except ValueError as e:
        return jsonify({
            "success": False,
            "message": str(e)
        }), 400

    except Exception:
        app.logger.exception("Failed to fetch outgoing requests")

        return jsonify({
            "success": False,
            "message": "Failed to fetch outgoing requests."
        }), 500
        
@app.errorhandler(413)
def file_too_large(error):
    return jsonify({
        "success": False,
        "message": "Image is too large. Maximum upload size is 10 MB."
    }), 413

@app.route("/api/pairing/disconnect", methods=["POST"])
def disconnect_pairing_route():
    authorization = request.headers.get("Authorization", "")

    if not authorization.startswith("Bearer "):
        return jsonify({
            "success": False,
            "message": "Unauthorized."
        }), 401

    try:
        token = authorization.split(" ", 1)[1]
        decoded = auth.verify_id_token(token)
        user_id = decoded["uid"]

    except Exception:
        return jsonify({
            "success": False,
            "message": "Invalid authentication token."
        }), 401

    try:
        data = request.get_json(silent=True) or {}

        result = disconnect_pairing(
            user_id,
            data.get("linkedUserId")
        )

        return jsonify({
            "success": True,
            "data": result
        }), 200

    except ValueError as error:
        return jsonify({
            "success": False,
            "message": str(error)
        }), 400

    except Exception:
        app.logger.exception("Pairing disconnect failed")

        return jsonify({
            "success": False,
            "message": "Unable to disconnect."
        }), 500
        
if __name__ == "__main__":
    app.run(debug=True)

