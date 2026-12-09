from threading import BoundedSemaphore
from uuid import uuid4

from django.conf import settings
from django.core.files.uploadhandler import MemoryFileUploadHandler
from django.http import JsonResponse

from config.errors import BusinessError, api_exception_handler

from .errors import RecognitionError, busy, file_too_large
from .images import MAX_FILE_BYTES

RECOGNITION_PATH = "/api/recognition/"
MAX_REQUEST_BYTES = MAX_FILE_BYTES + 64 * 1024
_requests = BoundedSemaphore(1)


class RecognitionUploadHandler(MemoryFileUploadHandler):
    """Accept one bounded in-memory file independently of the cover upload settings."""

    seen_file = False

    def handle_raw_input(self, input_data, META, content_length, boundary, encoding=None):
        self.activated = True

    def new_file(self, field_name, *args, **kwargs):
        if self.seen_file or field_name != "image":
            raise image_required()
        self.seen_file = True
        super().new_file(field_name, *args, **kwargs)

    def receive_data_chunk(self, raw_data, start):
        if start + len(raw_data) > MAX_FILE_BYTES:
            raise file_too_large()
        return super().receive_data_chunk(raw_data, start)


def image_required():
    return RecognitionError("请上传一张图片。", "Submit exactly one file in the image field.", "image_required")


def as_api_error(error):
    return BusinessError(error.zh, str(error), error.code, error.status)


def check_upload_request(request):
    if not settings.PLANTPAL_RECOGNITION_ENABLED:
        raise RecognitionError("本地识别未启用。", "Local recognition is disabled.", "recognition_disabled", 404)
    if request.META.get("HTTP_TRANSFER_ENCODING"):
        raise RecognitionError("不支持此上传传输格式。", "Transfer-Encoding is unsupported.", "invalid_request")
    length = request.META.get("CONTENT_LENGTH", "")
    if not length:
        raise RecognitionError("上传须提供长度。", "Content-Length is required.", "length_required", 411)
    if not (length.isascii() and length.isdecimal()):
        raise RecognitionError("上传长度无效。", "Invalid Content-Length.", "invalid_request")
    length = length.lstrip("0") or "0"
    if len(length) > len(str(MAX_REQUEST_BYTES)) or int(length) > MAX_REQUEST_BYTES:
        raise RecognitionError("上传请求过大。", "The multipart request is too large.", "request_too_large", 413)
    if request.content_type != "multipart/form-data":
        raise RecognitionError(
            "请使用多部分表单上传一张图片。", "Use multipart/form-data to upload one image.",
            "multipart_required", 415,
        )


class RecognitionUploadMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path_info != RECOGNITION_PATH:
            return self.get_response(request)

        request.recognition_request_id = str(uuid4())
        acquired = False
        upload_handler = None
        try:
            if request.method == "POST":
                check_upload_request(request)
                acquired = _requests.acquire(blocking=False)
                if not acquired:
                    raise busy()
                upload_handler = RecognitionUploadHandler(request)
                request.upload_handlers = [upload_handler]
            response = self.get_response(request)
        except RecognitionError as error:
            api_response = api_exception_handler(as_api_error(error), {})
            response = JsonResponse(api_response.data, status=api_response.status_code)
        finally:
            if upload_handler is not None and hasattr(upload_handler, "file"):
                upload_handler.file.close()
            if acquired:
                _requests.release()

        response["Cache-Control"] = "no-store"
        response["X-Request-ID"] = request.recognition_request_id
        if response.status_code == 429:
            response["Retry-After"] = "1"
        return response
