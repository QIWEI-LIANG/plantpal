from django.conf import settings
from django.core.exceptions import RequestDataTooBig, TooManyFieldsSent, TooManyFilesSent
from django.core.files.uploadedfile import InMemoryUploadedFile
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from config.errors import BusinessError

from .engine import VOCABULARY_SIZE, get_engine
from .errors import RecognitionError
from .images import MAX_FILE_BYTES
from .middleware import as_api_error, image_required
from .species import assign_species_ids

SCOPE_WARNING = {
    "zh": "仅提供 10 个支持品种的建议。未知植物或非植物也可能获得高分。模型分数不是识别正确的概率，请自行确认。",
    "en": (
        "Suggestions cover ten supported species. Unsupported plants and nonplants can score highly. "
        "Model scores are uncalibrated. Confirm a suggestion yourself."
    ),
}


class RecognitionView(APIView):
    permission_classes = [AllowAny]
    parser_classes = [MultiPartParser]

    def get(self, request):
        return Response({"enabled": settings.PLANTPAL_RECOGNITION_ENABLED})

    def post(self, request):
        if set(request.data) != {"image"} or len(request.data.getlist("image")) != 1:
            raise image_required()
        image = request.FILES.get("image")
        if not isinstance(image, InMemoryUploadedFile):
            raise image_required()
        engine = get_engine(settings.PLANTPAL_RECOGNITION_DEVICE)
        predictions = engine.recognize(image.read(MAX_FILE_BYTES + 1))
        return Response({
            "request_id": request.recognition_request_id,
            "model": engine.identity,
            "device": engine.device,
            "vocabulary_size": VOCABULARY_SIZE,
            "predictions": assign_species_ids(predictions),
            "score_kind": "uncalibrated_softmax",
            "recognition_status": "suggestions_only",
            "user_confirmation_required": True,
            "confirmed_species": None,
            "scope_warning": SCOPE_WARNING,
        })

    def handle_exception(self, exc):
        if isinstance(exc, RecognitionError):
            exc = as_api_error(exc)
        elif isinstance(exc, RequestDataTooBig):
            exc = BusinessError("上传请求过大。", "The multipart request is too large.", "request_too_large", 413)
        elif isinstance(exc, (TooManyFilesSent, TooManyFieldsSent)):
            exc = as_api_error(image_required())
        return super().handle_exception(exc)
