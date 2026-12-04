class RecognitionError(Exception):
    def __init__(self, zh, en, code, status=400):
        super().__init__(en)
        self.zh = zh
        self.code = code
        self.status = status


def busy():
    return RecognitionError("识别正在进行，请稍后重试。", "Recognition is busy. Retry shortly.", "service_busy", 429)


def unavailable():
    return RecognitionError(
        "本地识别暂时不可用。", "Local recognition is temporarily unavailable.",
        "recognition_unavailable", 503,
    )


def invalid_image():
    return RecognitionError("请选择有效的植物图片。", "Choose a valid plant image.", "invalid_image")


def file_too_large():
    return RecognitionError("图片不能超过 5 MiB。", "The image must be at most 5 MiB.", "file_too_large", 413)
