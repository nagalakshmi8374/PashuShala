import os
import uuid
from PIL import Image
from flask import current_app
from werkzeug.utils import secure_filename
from app.utils.responses import APIError


def allowed_file(filename: str) -> bool:
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config.get("ALLOWED_IMAGE_EXTENSIONS", {"png", "jpg", "jpeg", "webp"})


def save_uploaded_image(file_storage, subfolder: str = "listings") -> dict:
    if not file_storage or not file_storage.filename:
        raise APIError("No image file provided.", 400, "INVALID_FILE")

    original_name = secure_filename(file_storage.filename)
    if not allowed_file(original_name):
        raise APIError("Unsupported image format. Allowed: PNG, JPG, JPEG, WEBP.", 400, "INVALID_FILE_TYPE")

    ext = original_name.rsplit(".", 1)[1].lower()
    try:
        img = Image.open(file_storage.stream)
        img.verify()
        file_storage.stream.seek(0)
    except Exception:
        raise APIError("Uploaded file is not a valid image.", 400, "CORRUPT_IMAGE")

    safe_name = f"{uuid.uuid4().hex}.{ext}"
    target_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], subfolder)
    os.makedirs(target_dir, exist_ok=True)
    target_path = os.path.join(target_dir, safe_name)
    file_storage.save(target_path)

    return {
        "filename": safe_name,
        "original_name": original_name,
        "url": f"/api/v1/uploads/{subfolder}/{safe_name}",
        "storage_key": f"{subfolder}/{safe_name}",
    }
