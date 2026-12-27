import logging
import os
import uuid

import imagekitio
from django.conf import settings
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible
from imagekitio import ImageKit
from rest_framework.exceptions import APIException

logger = logging.getLogger(__name__)

# The image type Django found by reading the file, mapped to a safe extension.
EXTENSIONS_BY_TYPE = {
    'image/jpeg': '.jpg',
    'image/png': '.png',
    'image/webp': '.webp',
}
ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}


class ImageUploadError(APIException):
    """Sent back as a clean 502 response when ImageKit cannot take the file."""

    status_code = 502
    default_detail = 'Could not upload the image. Please try again.'
    default_code = 'image_upload_failed'


@deconstructible
class ImageKitStorage(Storage):
    """Saves uploaded files in ImageKit.

    The database keeps only the file path (for example posts/abc_x1.png).
    The full address is built from IMAGEKIT_URL_ENDPOINT whenever it is needed.
    Deleting files is not supported: Django never deletes files by itself.
    """

    def __init__(self):
        self._client = None

    @property
    def client(self):
        # Created on first use, so nothing needs the keys until a file is uploaded.
        if self._client is None:
            self._client = ImageKit(
                private_key=settings.IMAGEKIT_PRIVATE_KEY,
                timeout=20.0,
            )
        return self._client

    def _save(self, name, content):
        folder, original_name = os.path.split(name.replace('\\', '/'))

        extension = EXTENSIONS_BY_TYPE.get(getattr(content, 'content_type', None))
        if extension is None:
            extension = os.path.splitext(original_name)[1].lower()
        if extension not in ALLOWED_EXTENSIONS:
            raise ValueError('Only JPEG, PNG and WebP images can be stored.')

        folder = folder.strip('/')
        options = {'folder': f'/{folder}'} if folder else {}

        content.seek(0)
        try:
            response = self.client.files.upload(
                file=content.read(),
                file_name=f'{uuid.uuid4().hex}{extension}',
                **options,
            )
        except imagekitio.APIError:
            logger.exception('ImageKit upload failed')
            raise ImageUploadError()

        # file_path starts with "/", but Django wants a relative name.
        return response.file_path.lstrip('/')

    def exists(self, name):
        # Every stored name is random, so a name can never be "taken".
        return False

    def url(self, name):
        endpoint = settings.IMAGEKIT_URL_ENDPOINT.rstrip('/')
        return f'{endpoint}/{name.lstrip("/")}'

    def _open(self, name, mode='rb'):
        raise NotImplementedError(
            'ImageKit files are read through their URL, not opened here.'
        )