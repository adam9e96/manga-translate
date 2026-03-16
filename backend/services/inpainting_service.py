"""
인페인팅 서비스.

OCR 로 감지된 텍스트 영역을 배경색으로 채워서 말풍선을 비우는 역할.
OpenCV inpaint 함수를 사용한다.
"""

from __future__ import annotations

import cv2
import numpy as np
from PIL import Image

from models.domain import OcrRegion


class InpaintingService:
    """OpenCV 기반 텍스트 제거(인페인팅) 서비스."""

    def inpaint(
        self,
        image: Image.Image,
        regions: list[OcrRegion],
        inpaint_radius: int = 5,
    ) -> Image.Image:
        """텍스트 영역을 인페인팅하여 배경으로 채운다."""
        if not regions:
            return image.copy()

        img_bgr = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape[:2]

        # 텍스트 마스크 생성: 각 영역 내 어두운 픽셀만 마스킹
        mask = np.zeros((h, w), dtype=np.uint8)
        for region in regions:
            x = int(region.x)
            y = int(region.y)
            rw = int(region.width)
            rh = int(region.height)

            # 영역 범위 클리핑
            x1 = max(x, 0)
            y1 = max(y, 0)
            x2 = min(x + rw, w)
            y2 = min(y + rh, h)

            # 영역 내 어두운 픽셀(실제 텍스트)만 마스킹
            roi_gray = gray[y1:y2, x1:x2]
            _, text_mask = cv2.threshold(roi_gray, 120, 255, cv2.THRESH_BINARY_INV)

            # 마스크를 약간 팽창시켜 테두리까지 커버
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
            text_mask = cv2.dilate(text_mask, kernel, iterations=2)

            mask[y1:y2, x1:x2] = cv2.bitwise_or(mask[y1:y2, x1:x2], text_mask)

        # OpenCV TELEA 알고리즘으로 인페인팅
        result_bgr = cv2.inpaint(img_bgr, mask, inpaint_radius, cv2.INPAINT_TELEA)

        # PIL Image 로 변환
        result_rgb = cv2.cvtColor(result_bgr, cv2.COLOR_BGR2RGB)
        return Image.fromarray(result_rgb)
