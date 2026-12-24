import os
import time
import requests # type: ignore

import cloudinary  # type: ignore
import cloudinary.uploader  # type: ignore
import cloudinary.utils  # type: ignore

from django.core.files.base import ContentFile # type: ignore
from cloudinary_storage.storage import RawMediaCloudinaryStorage  # type: ignore


class PrivateResumeCloudinaryStorage(RawMediaCloudinaryStorage):
    """
    Stores PDF and DOCX resumes as authenticated Cloudinary assets.
    Public URL access is disabled.
    """

    def _upload(self, name, content):
        options = {
            "use_filename": True,
            "unique_filename": True,
            "resource_type": "raw",
            "type": "authenticated",
            "tags": self.TAG,
        }

        folder = os.path.dirname(name)

        if folder:
            options["folder"] = folder

        return cloudinary.uploader.upload(content, **options)

    def url(self, name):
        raise ValueError(
            "Public URLs are disabled for private resume files."
        )

    def _open(self, name, mode="rb"):
        if mode != "rb":
            raise ValueError(
                "Private resume files support read-only binary access."
            )

        
        file_format = os.path.splitext(name)[1].lstrip(".")

        if not file_format:
            raise ValueError("Resume file extension is missing.")

       
        signed_url = cloudinary.utils.private_download_url(
            name,
            file_format,
            resource_type="raw",
            type="authenticated",
            expires_at=int(time.time()) + 300,
        )

        response = requests.get(
            signed_url,
            timeout=30,
        )

        response.raise_for_status()

        return ContentFile(
            response.content,
            name=os.path.basename(name),
        )

    def delete(self, name):
        response = cloudinary.uploader.destroy(
            name,
            invalidate=True,
            resource_type="raw",
            type="authenticated",
        )

        return response.get("result") == "ok"
