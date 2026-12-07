import secrets
from datetime import datetime, timedelta, timezone
from google.cloud import firestore

from backend.firebase_config import db


def generate_pairing_code(elderly_id):
    user = db.collection("users").document(elderly_id).get()

    if not user.exists or user.to_dict().get("role") != "elderly":
        raise ValueError("Invalid elderly account.")

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=10)

    for _ in range(20):
        code = f"{secrets.randbelow(1000000):06d}"

        code_ref = db.collection("pairing_codes").document(code)

        @firestore.transactional
        def reserve_code(transaction):
            snapshot = code_ref.get(transaction=transaction)

            if snapshot.exists:
                return False

            transaction.set(code_ref, {
                "elderlyId": elderly_id,
                "code": code,
                "createdAt": now,
                "expiresAt": expires_at,
                "used": False
            })

            return True

        if reserve_code(db.transaction()):
            return {
                "code": code,
                "expiresAt": expires_at.isoformat()
            }

    raise ValueError("Unable to generate pairing code.")


def request_pairing(caregiver_id, code):
    if len(code) != 6 or not code.isascii() or not code.isdigit():
        raise ValueError("Invalid pairing code.")

    caregiver_ref = db.collection("users").document(caregiver_id)
    code_ref = db.collection("pairing_codes").document(code)
    request_ref = db.collection("pairing_requests").document()

    @firestore.transactional
    def create_request(transaction):
        caregiver = caregiver_ref.get(transaction=transaction)
        pairing = code_ref.get(transaction=transaction)

        if not caregiver.exists or caregiver.to_dict().get("role") != "caregiver":
            raise ValueError("Invalid caregiver account.")

        if not pairing.exists:
            raise ValueError("Invalid pairing code.")

        data = pairing.to_dict()
        now = datetime.now(timezone.utc)

        if data.get("used"):
            raise ValueError("Pairing code has already been used.")

        if data["expiresAt"] <= now:
            raise ValueError("Pairing code has expired.")

        elderly_id = data["elderlyId"]

        transaction.set(request_ref, {
            "caregiverId": caregiver_id,
            "caregiverName": caregiver.to_dict().get("name", "Caregiver"),
            "elderlyId": elderly_id,
            "status": "pending",
            "createdAt": now
        })

        transaction.update(code_ref, {
            "used": True
        })

        return {
            "requestId": request_ref.id,
            "status": "pending"
        }

    return create_request(db.transaction())


def get_pending_requests(elderly_id):
    user = db.collection("users").document(elderly_id).get()

    if not user.exists or user.to_dict().get("role") != "elderly":
        raise ValueError("Invalid elderly account.")

    requests = (
        db.collection("pairing_requests")
        .where(filter=firestore.FieldFilter("elderlyId", "==", elderly_id))
        .where(filter=firestore.FieldFilter("status", "==", "pending"))
        .stream()
    )

    pending_requests = []

    for request_doc in requests:
        data = request_doc.to_dict()

        caregiver = db.collection("users").document(
            data["caregiverId"]
        ).get()

        caregiver_data = caregiver.to_dict() or {}

        avatar = caregiver_data.get("avatar", 0)

        if type(avatar) is not int or avatar not in range(4):
            avatar = 0

        pending_requests.append({
            "id": request_doc.id,
            "caregiverId": data["caregiverId"],
            "caregiverName": caregiver_data.get(
                "name", data.get("caregiverName", "Caregiver")
            ),
            "avatar": avatar,
            "status": data["status"]
        })

    return pending_requests


def respond_to_request(elderly_id, request_id, action):
    if action not in ["approve", "reject"]:
        raise ValueError("Invalid action.")

    request_ref = db.collection("pairing_requests").document(request_id)
    elderly_ref = db.collection("users").document(elderly_id)

    @firestore.transactional
    def process_request(transaction):
        snapshot = request_ref.get(transaction=transaction)
        elderly = elderly_ref.get(transaction=transaction)

        if not elderly.exists or elderly.to_dict().get("role") != "elderly":
            raise ValueError("Invalid elderly account.")

        if not snapshot.exists:
            raise ValueError("Request not found.")

        data = snapshot.to_dict()

        if data["elderlyId"] != elderly_id:
            raise ValueError("Unauthorized request.")

        if data["status"] != "pending":
            raise ValueError("Request has already been processed.")

        caregiver_id = data["caregiverId"]

        if action == "approve":
            caregiver_ref = db.collection("users").document(caregiver_id)
            caregiver = caregiver_ref.get(transaction=transaction)

            if not caregiver.exists or caregiver.to_dict().get("role") != "caregiver":
                raise ValueError("Invalid caregiver account.")

            transaction.update(elderly_ref, {
                "linkedPatients": firestore.ArrayUnion([caregiver_id])
            })

            transaction.update(caregiver_ref, {
                "linkedPatients": firestore.ArrayUnion([elderly_id])
            })

        status = "approved" if action == "approve" else "rejected"

        transaction.update(request_ref, {
            "status": status,
            "respondedAt": datetime.now(timezone.utc)
        })

        return {
            "requestId": request_id,
            "status": status
        }

    return process_request(db.transaction())


def get_connected_users(user_id):
    user = db.collection("users").document(user_id).get()

    if not user.exists:
        raise ValueError("User not found.")

    user_data = user.to_dict()
    role = user_data.get("role")

    if role not in ["elderly", "caregiver"]:
        raise ValueError("Invalid account role.")

    expected_role = "caregiver" if role == "elderly" else "elderly"

    linked_ids = user_data.get("linkedPatients", [])
    connected_users = []

    for linked_id in linked_ids:
        linked_user = db.collection("users").document(linked_id).get()

        if not linked_user.exists:
            continue

        linked_data = linked_user.to_dict()

        if linked_data.get("role") != expected_role:
            continue

        if user_id not in linked_data.get("linkedPatients", []):
            continue

        elderly_id = user_id if role == "elderly" else linked_id
        caregiver_id = linked_id if role == "elderly" else user_id

        approved_requests = (
            db.collection("pairing_requests")
            .where(filter=firestore.FieldFilter("elderlyId", "==", elderly_id))
            .where(filter=firestore.FieldFilter("caregiverId", "==", caregiver_id))
            .where(filter=firestore.FieldFilter("status", "==", "approved"))
            .limit(1)
            .get()
        )

        if not approved_requests:
            continue

        avatar = linked_data.get("avatar", 0)

        if type(avatar) is not int or avatar not in range(4):
            avatar = 0

        connected_users.append({
            "id": linked_id,
            "name": linked_data.get("name", expected_role.capitalize()),
            "avatar": avatar,
            "role": expected_role,
            "status": "connected"
        })

    return connected_users

def get_outgoing_requests(caregiver_id):
    user = db.collection("users").document(caregiver_id).get()

    if not user.exists or user.to_dict().get("role") != "caregiver":
        raise ValueError("Invalid caregiver account.")

    requests = (
        db.collection("pairing_requests")
        .where(filter=firestore.FieldFilter("caregiverId", "==", caregiver_id))
        .where(filter=firestore.FieldFilter("status", "==", "pending"))
        .stream()
    )

    outgoing_requests = []

    for request_doc in requests:
        data = request_doc.to_dict()

        elderly = db.collection("users").document(data["elderlyId"]).get()

        if not elderly.exists:
            continue

        elderly_data = elderly.to_dict()

        if elderly_data.get("role") != "elderly":
            continue

        outgoing_requests.append({
            "id": request_doc.id,
            "elderlyId": data["elderlyId"],
            "elderlyName": elderly_data.get("name", "Family Member"),
            "name": elderly_data.get("name", "Family Member"),
            "avatar": elderly_data.get("avatar", 0),
            "status": "pending"
        })
    return outgoing_requests

def disconnect_pairing(user_id, linked_user_id):
    if (
        not isinstance(linked_user_id, str)
        or not linked_user_id
        or "/" in linked_user_id
        or user_id == linked_user_id
    ):
        raise ValueError("Invalid linked user.")

    user_ref = db.collection("users").document(user_id)
    linked_ref = db.collection("users").document(linked_user_id)

    @firestore.transactional
    def disconnect(transaction):
        user = user_ref.get(transaction=transaction)
        linked = linked_ref.get(transaction=transaction)

        if not user.exists or not linked.exists:
            raise ValueError("User not found.")

        user_data = user.to_dict()
        linked_data = linked.to_dict()

        role = user_data.get("role")
        linked_role = linked_data.get("role")

        if {role, linked_role} != {"elderly", "caregiver"}:
            raise ValueError("Invalid account roles.")

        if (
            linked_user_id not in user_data.get("linkedPatients", [])
            or user_id not in linked_data.get("linkedPatients", [])
        ):
            raise ValueError("No active connection found.")

        elderly_id = user_id if role == "elderly" else linked_user_id
        caregiver_id = user_id if role == "caregiver" else linked_user_id

        requests = (
            db.collection("pairing_requests")
            .where(filter=firestore.FieldFilter(
                "elderlyId", "==", elderly_id
            ))
            .where(filter=firestore.FieldFilter(
                "caregiverId", "==", caregiver_id
            ))
            .get(transaction=transaction)
        )

        now = datetime.now(timezone.utc)

        transaction.update(user_ref, {
            "linkedPatients": firestore.ArrayRemove([linked_user_id])
        })

        transaction.update(linked_ref, {
            "linkedPatients": firestore.ArrayRemove([user_id])
        })

        for request_doc in requests:
            status = request_doc.to_dict().get("status")

            if status in ["approved", "pending"]:
                transaction.update(request_doc.reference, {
                    "status": "disconnected" if status == "approved" else "cancelled",
                    "disconnectedAt": now,
                    "disconnectedBy": user_id
                })

        return {
            "linkedUserId": linked_user_id,
            "status": "disconnected"
        }

    return disconnect(db.transaction())

   