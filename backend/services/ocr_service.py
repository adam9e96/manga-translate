"""
OCR 서비스 (OpenCV + manga-ocr).

OpenCV 기반 텍스트 영역 감지 + manga-ocr 인식.
기존 PIL 단순 밝기 기반 감지를 대체하여 오탐(텍스트 없는 영역 감지)을 크게 줄인다.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from models.domain import OcrRegion

# ----------------------------------------------------------------------------
# OCR 설정 (환경 변수로 튜닝 가능)
# ----------------------------------------------------------------------------
# manga-ocr 모델 이름 (Hugging Face 모델 경로)
_OCR_MANGA_MODEL = os.getenv("OCR_MANGA_OCR_MODEL", "kha-white/manga-ocr-base")
_OCR_FORCE_CPU = os.getenv("OCR_MANGA_OCR_FORCE_CPU", "false").lower() in (
    "1",
    "true",
    "yes",
)

# 말풍선 / 텍스트 추출 임계값 (환경 변수로 조정 가능)
_OCR_BUBBLE_THRESH = int(os.getenv("OCR_BUBBLE_THRESH", "200"))
_OCR_TEXT_THRESH = int(os.getenv("OCR_TEXT_THRESH", "100"))
_OCR_MIN_AREA = int(os.getenv("OCR_MIN_AREA", "400"))
_OCR_MAX_AREA_RATIO = float(os.getenv("OCR_MAX_AREA_RATIO", "0.10"))

# manga-ocr 결과 중 실제 대사가 아닌 노이즈를 걸러내는 패턴
_NOISE_RE = re.compile(r"^[\s\W]+$")

# CJK 유니코드 범위
_CJK_RANGES = [
    ("\u3040", "\u309f"),  # Hiragana
    ("\u30a0", "\u30ff"),  # Katakana
    ("\u4e00", "\u9faf"),  # CJK Unified Ideographs
    ("\uf900", "\ufaff"),  # CJK Compatibility Ideographs
    ("\uac00", "\ud7a3"),  # Korean Hangul
]


def _is_cjk(ch: str) -> bool:
    """문자가 CJK 범위에 속하는지 확인한다."""
    return any(start <= ch <= end for start, end in _CJK_RANGES)


class _MangaOcrWrapper:
    """manga-ocr 모델을 래핑하여 후처리를 조정할 수 있도록 함."""

    def __init__(
        self,
        pretrained_model_name_or_path: str = _OCR_MANGA_MODEL,
        force_cpu: bool = _OCR_FORCE_CPU,
    ):
        # 내부적으로 transformers 기반 모델을 로드한다.
        from manga_ocr.ocr import MangaOcrModel
        from transformers import AutoTokenizer, ViTImageProcessor
        import torch

        self.processor = ViTImageProcessor.from_pretrained(pretrained_model_name_or_path)
        self.tokenizer = AutoTokenizer.from_pretrained(pretrained_model_name_or_path)
        self.model = MangaOcrModel.from_pretrained(pretrained_model_name_or_path)

        if not force_cpu and torch.cuda.is_available():
            self.model.cuda()
        elif not force_cpu and torch.backends.mps.is_available():
            self.model.to("mps")

        # 워밍업: 모델 로딩 후 예제 이미지를 한 번 통과시켜 지연 로딩 시간을 줄임
        example_path = Path(__file__).parent / "assets" / "example.jpg"
        if example_path.is_file():
            self(example_path)

    def __call__(self, img_or_path):
        if isinstance(img_or_path, (str, Path)):
            img = Image.open(img_or_path)
        elif isinstance(img_or_path, Image.Image):
            img = img_or_path
        else:
            raise ValueError(
                f"img_or_path must be a path or PIL.Image, got: {type(img_or_path)}"
            )

        img = img.convert("L").convert("RGB")
        x = self._preprocess(img)
        x = self.model.generate(x[None].to(self.model.device), max_length=300)[0].cpu()
        x = self.tokenizer.decode(x, skip_special_tokens=True)
        return self._post_process(x)

    def _preprocess(self, img: Image.Image):
        pixel_values = self.processor(img, return_tensors="pt").pixel_values
        return pixel_values.squeeze()

    def _post_process(self, text: str) -> str:
        # 영어를 포함하는 텍스트의 경우 공백을 유지하여 번역 품질을 높인다
        text = re.sub(r"\s+", " ", text).strip()
        text = text.replace("…", "...")
        text = re.sub(r"[・.]{2,}", lambda m: "." * (m.end() - m.start()), text)

        try:
            import jaconv

            text = jaconv.h2z(text, ascii=True, digit=True)
        except ImportError:
            pass

        return text


class OCRService:
    """OpenCV + manga-ocr 기반 텍스트 영역 추출 서비스."""

    def __init__(self) -> None:
        self._recognizer = None

    def extract_regions(self, image_path: Path) -> list[OcrRegion]:
        """이미지에서 텍스트 영역을 감지하고 manga-ocr 로 인식한다."""
        recognizer = self._get_recognizer()

        img_bgr = cv2.imread(str(image_path))
        if img_bgr is None:
            return []

        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
        img_h, img_w = gray.shape[:2]

        boxes = self._detect_text_regions(gray, img_w, img_h)

        pil_img = Image.open(image_path).convert("RGB")
        regions: list[OcrRegion] = []
        for x, y, w, h in boxes:
            crop = pil_img.crop((x, y, x + w, y + h))
            text = recognizer(crop).strip()

            if not self._is_valid_text(text):
                continue

            regions.append(
                OcrRegion(
                    text=text,
                    confidence=1.0,
                    x=float(x),
                    y=float(y),
                    width=float(w),
                    height=float(h),
                )
            )

        return regions

    # ------------------------------------------------------------------
    # 텍스트 영역 감지 (OpenCV 기반)
    # ------------------------------------------------------------------

    def _detect_text_regions(
        self, gray: np.ndarray, img_w: int, img_h: int
    ) -> list[tuple[int, int, int, int]]:
        """말풍선 내 텍스트를 OpenCV 형태학 연산으로 감지한다."""
        total_area = img_w * img_h
        min_area = _OCR_MIN_AREA
        max_area = int(total_area * _OCR_MAX_AREA_RATIO)

        # 1) 말풍선 마스크: 밝은 영역 검출 후 morphology close 로 구멍 메우기
        _, bubble_mask = cv2.threshold(
            gray, _OCR_BUBBLE_THRESH, 255, cv2.THRESH_BINARY
        )
        kernel_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        bubble_mask = cv2.morphologyEx(
            bubble_mask, cv2.MORPH_CLOSE, kernel_close, iterations=3
        )

        # 2) 말풍선 내 어두운 텍스트 픽셀 추출
        text_mask = np.zeros_like(gray, dtype=np.uint8)
        text_mask[(gray < _OCR_TEXT_THRESH) & (bubble_mask > 0)] = 255

        # 3) 작은 노이즈 제거 (opening)
        kernel_open = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
        text_mask = cv2.morphologyEx(text_mask, cv2.MORPH_OPEN, kernel_open)

        # 4) 인접 문자 연결: 가로/세로 커널로 각각 팽창 후 합치기
        #    만화는 세로쓰기가 많으므로 세로 커널을 넉넉히 잡는다.
        kernel_h = cv2.getStructuringElement(cv2.MORPH_RECT, (7, 3))
        kernel_v = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 7))
        connected_h = cv2.dilate(text_mask, kernel_h, iterations=2)
        connected_v = cv2.dilate(text_mask, kernel_v, iterations=2)
        connected = cv2.bitwise_or(connected_h, connected_v)

        # 5) 연결 영역 윤곽선 추출
        contours, _ = cv2.findContours(
            connected, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        boxes: list[tuple[int, int, int, int]] = []
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            area = w * h

            # 크기 필터
            if area < min_area or area > max_area:
                continue
            if w < 20 and h < 20:
                continue

            # 텍스트 밀도 검증: 바운딩 박스 내 실제 텍스트 픽셀 비율
            roi = text_mask[y : y + h, x : x + w]
            density = np.count_nonzero(roi) / max(area, 1)
            if density < 0.03 or density > 0.70:
                continue

            # 극단적 종횡비 제외 (경계선, 프레임 등)
            aspect = max(w, h) / max(min(w, h), 1)
            if aspect > 12:
                continue

            # 패딩 추가
            pad = max(int(min(w, h) * 0.15), 3)
            x = max(x - pad, 0)
            y = max(y - pad, 0)
            w = min(w + 2 * pad, img_w - x)
            h = min(h + 2 * pad, img_h - y)
            boxes.append((x, y, w, h))

        # 겹치는 박스 병합
        boxes = self._merge_overlapping_boxes(boxes)

        boxes.sort(key=lambda b: (b[1], b[0]))
        return boxes

    # ------------------------------------------------------------------
    # 박스 병합
    # ------------------------------------------------------------------

    @staticmethod
    def _merge_overlapping_boxes(
        boxes: list[tuple[int, int, int, int]],
    ) -> list[tuple[int, int, int, int]]:
        """IoU 기준으로 겹치는 박스를 병합한다."""
        if not boxes:
            return []

        merged = True
        result = list(boxes)
        while merged:
            merged = False
            new_result: list[tuple[int, int, int, int]] = []
            used = [False] * len(result)

            for i in range(len(result)):
                if used[i]:
                    continue
                x1, y1, w1, h1 = result[i]
                for j in range(i + 1, len(result)):
                    if used[j]:
                        continue
                    x2, y2, w2, h2 = result[j]

                    # 겹침 계산
                    ix = max(x1, x2)
                    iy = max(y1, y2)
                    ix2 = min(x1 + w1, x2 + w2)
                    iy2 = min(y1 + h1, y2 + h2)
                    iw = max(0, ix2 - ix)
                    ih = max(0, iy2 - iy)
                    inter = iw * ih
                    smaller_area = min(w1 * h1, w2 * h2)

                    if smaller_area > 0 and inter / smaller_area > 0.3:
                        # 병합
                        nx = min(x1, x2)
                        ny = min(y1, y2)
                        nw = max(x1 + w1, x2 + w2) - nx
                        nh = max(y1 + h1, y2 + h2) - ny
                        x1, y1, w1, h1 = nx, ny, nw, nh
                        used[j] = True
                        merged = True

                new_result.append((x1, y1, w1, h1))
                used[i] = True

            result = new_result

        return result

    # ------------------------------------------------------------------
    # OCR 결과 검증
    # ------------------------------------------------------------------

    @staticmethod
    def _is_valid_text(text: str) -> bool:
        """OCR 결과가 유효한 텍스트인지 검증한다."""
        if not text or len(text) <= 1:
            return False

        # 구두점/기호만으로 구성
        if _NOISE_RE.match(text):
            return False

        # CJK 문자 포함 여부
        cjk_count = sum(1 for ch in text if _is_cjk(ch))
        if cjk_count > 0:
            # CJK 문자가 있으면 유효
            # 단, 반복 패턴 체크
            stripped = text.replace(" ", "").replace("\u3000", "")
            if len(stripped) >= 3 and len(set(stripped)) <= 1:
                return False
            return True

        # CJK 문자가 없는 경우: 알파벳이 2개 이상이어야 유효
        alpha_count = sum(1 for ch in text if ch.isalpha())
        if alpha_count < 2:
            return False

        return True

    # ------------------------------------------------------------------
    # manga-ocr 엔진
    # ------------------------------------------------------------------

    def _get_recognizer(self):
        """manga-ocr 모델을 지연 로딩한다."""
        if self._recognizer is None:
            self._recognizer = _MangaOcrWrapper(
                pretrained_model_name_or_path=_OCR_MANGA_MODEL,
                force_cpu=_OCR_FORCE_CPU,
            )
        return self._recognizer
