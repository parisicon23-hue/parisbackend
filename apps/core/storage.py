from pathlib import PurePosixPath
from urllib.error import HTTPError
from urllib.request import urlopen

import cloudinary.api
import cloudinary.uploader
from cloudinary.exceptions import NotFound
from cloudinary.utils import cloudinary_url
from django.core.files.base import ContentFile
from django.core.files.storage import Storage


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

    def _save(self, name, content):
        public_id = self._public_id(name)
        resource_type = self._resource_type(name)
        content.seek(0)
        asset = cloudinary.uploader.upload(content, public_id=public_id, resource_type=resource_type, overwrite=False)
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
