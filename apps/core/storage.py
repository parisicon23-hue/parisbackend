import logging
from pathlib import PurePosixPath
from urllib.error import HTTPError
from urllib.request import urlopen
from uuid import uuid4

import cloudinary.api
import cloudinary.uploader
from cloudinary.exceptions import AuthorizationRequired, Error, NotAllowed, NotFound
from cloudinary.utils import cloudinary_url
from django.core.exceptions import SuspiciousFileOperation
from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.core.files.utils import validate_file_name

from apps.core.exceptions import CloudinaryUploadError

logger = logging.getLogger(__name__)


class CloudinaryStorage(Storage):
    @staticmethod
    def _resource_type(name):
        return "video" if PurePosixPath(name).suffix.lower() in {".mp4", ".webm"} else "image"

    @staticmethod
    def _public_id(name):
        return PurePosixPath(name).with_suffix("").as_posix()

    def _asset(self, name):
        try:
            return cloudinary.api.resource(self._public_id(name), resource_type=self._resource_type(name))
        except NotFound as error:
            raise FileNotFoundError(name) from error

    def _open(self, name, mode="rb"):
        if mode != "rb":
            raise ValueError("Cloudinary files can only be opened for binary reading.")
        try:
            with urlopen(self.url(name), timeout=30) as response:
                return ContentFile(response.read(), name=name)
        except HTTPError as error:
            if error.code == 404:
                raise FileNotFoundError(name) from error
            raise

    def get_available_name(self, name, max_length=None):
        path = PurePosixPath(str(name).replace("\\", "/"))
        validate_file_name(path.as_posix(), allow_relative_path=True)
        # A unique public ID avoids an Admin API request before each upload.
        variant = "-thumb" if path.stem.endswith("-thumb") else ""
        available_name = path.with_name(f"{uuid4().hex}{variant}{path.suffix}").as_posix()
        if max_length is not None and len(available_name) > max_length:
            raise SuspiciousFileOperation("The Cloudinary storage path exceeds the file field's maximum length.")
        return available_name

    def _save(self, name, content):
        public_id = self._public_id(name)
        resource_type = self._resource_type(name)
        config = cloudinary.config()
        if not (config.cloud_name and config.api_key and config.api_secret):
            logger.error("Cloudinary upload configuration is incomplete.")
            raise CloudinaryUploadError("Cloudinary upload configuration is incomplete. Check CLOUDINARY_URL on Render.")
        content.seek(0)
        try:
            asset = cloudinary.uploader.upload(content, public_id=public_id, resource_type=resource_type, overwrite=False)
        except (AuthorizationRequired, NotAllowed) as error:
            logger.error("Cloudinary rejected the upload: %s.", type(error).__name__)
            raise CloudinaryUploadError("Cloudinary rejected the upload credentials or permissions.") from error
        except Error as error:
            logger.error("Cloudinary upload failed: %s.", type(error).__name__)
            raise CloudinaryUploadError() from error
        if asset.get("existing"):
            raise FileExistsError(name)
        return f"{asset['public_id']}.{asset['format']}"

    def delete(self, name):
        cloudinary.uploader.destroy(self._public_id(name), resource_type=self._resource_type(name), invalidate=True)

    def exists(self, name):
        try:
            self._asset(name)
        except FileNotFoundError:
            return False
        return True

    def size(self, name):
        return self._asset(name)["bytes"]

    def url(self, name):
        url, _ = cloudinary_url(name, resource_type=self._resource_type(name), secure=True)
        return url
