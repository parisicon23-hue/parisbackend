from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import exception_handler

from apps.core.db import is_mongo_write_conflict


class CloudinaryUploadError(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_code = "cloudinary_upload_failed"
    default_detail = "Cloudinary could not store the upload. Check the Cloudinary account and try again."


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None and is_mongo_write_conflict(exc):
        message = "This record changed while you were editing it. Refresh and try again."
        return Response({"error": message}, status=status.HTTP_409_CONFLICT)
    if response is not None:
        detail = response.data
        if isinstance(detail, dict) and "detail" in detail:
            response.data = {"error": str(detail["detail"]), "details": detail}
        else:
            response.data = {"error": "Validation failed", "details": detail}
    return response
