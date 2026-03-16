"""
식자(타이프세팅) 서비스.

인페인팅으로 비워진 말풍선에 번역된 텍스트를 렌더링한다.
Pillow ImageDraw 를 활용하며, 한국어/일본어/영어 폰트를 자동 탐색한다.
"""

from __future__ import annotations

import platform
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from models.domain import OcrRegion, TranslationResult

# 시스템별 CJK 폰트 후보 경로
_FONT_CANDIDATES: list[str] = []

if platform.system() == "Windows":
    _FONT_CANDIDATES = [
        "C:/Windows/Fonts/malgun.ttf",      # Malgun Gothic (한국어)
        "C:/Windows/Fonts/meiryo.ttc",       # Meiryo (일본어)
        "C:/Windows/Fonts/msyh.ttc",         # Microsoft YaHei (중국어)
        "C:/Windows/Fonts/arial.ttf",        # Arial (영어 폴백)
    ]
elif platform.system() == "Darwin":
    _FONT_CANDIDATES = [
        "/System/Library/Fonts/AppleSDGothicNeo.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
    ]
else:
    _FONT_CANDIDATES = [
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]


def _find_font() -> str | None:
    """시스템에서 사용 가능한 CJK 폰트를 찾는다."""
    for path in _FONT_CANDIDATES:
        if Path(path).is_file():
            return path
    return None


_CACHED_FONT_PATH: str | None = None
_FONT_SEARCHED = False


def _get_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """지정 크기의 폰트를 반환한다."""
    global _CACHED_FONT_PATH, _FONT_SEARCHED

    if not _FONT_SEARCHED:
        _CACHED_FONT_PATH = _find_font()
        _FONT_SEARCHED = True

    if _CACHED_FONT_PATH:
        return ImageFont.truetype(_CACHED_FONT_PATH, size)
    return ImageFont.load_default()


class TypesettingService:
    """번역 텍스트를 이미지에 렌더링하는 식자 서비스."""

    def typeset(
        self,
        image: Image.Image,
        regions: list[OcrRegion],
        translations: list[TranslationResult],
    ) -> Image.Image:
        """인페인팅된 이미지 위에 번역 텍스트를 렌더링한다."""
        result = image.copy()
        draw = ImageDraw.Draw(result)

        for region, translation in zip(regions, translations):
            text = translation.translated_text
            if not text.strip():
                continue

            x = int(region.x)
            y = int(region.y)
            w = int(region.width)
            h = int(region.height)

            # 여백
            margin = 4
            inner_w = max(w - margin * 2, 10)
            inner_h = max(h - margin * 2, 10)

            # 최적 폰트 크기 계산
            font_size = self._fit_font_size(draw, text, inner_w, inner_h)
            font = _get_font(font_size)

            # 텍스트 줄바꿈
            wrapped = self._wrap_text(draw, text, font, inner_w)

            # 텍스트를 영역 중앙에 배치
            bbox = draw.multiline_textbbox((0, 0), wrapped, font=font)
            text_w = bbox[2] - bbox[0]
            text_h = bbox[3] - bbox[1]

            tx = x + margin + max(0, (inner_w - text_w) // 2)
            ty = y + margin + max(0, (inner_h - text_h) // 2)

            # 텍스트 렌더링 (검정색)
            draw.multiline_text(
                (tx, ty), wrapped, fill=(0, 0, 0), font=font, align="center"
            )

        return result

    # ------------------------------------------------------------------
    # 폰트 크기 자동 조정
    # ------------------------------------------------------------------

    @staticmethod
    def _fit_font_size(
        draw: ImageDraw.ImageDraw,
        text: str,
        max_w: int,
        max_h: int,
        min_size: int = 8,
        max_size: int = 48,
    ) -> int:
        """영역에 맞는 최대 폰트 크기를 이진 탐색으로 구한다."""
        best = min_size

        lo, hi = min_size, max_size
        while lo <= hi:
            mid = (lo + hi) // 2
            font = _get_font(mid)

            # 줄바꿈 적용 후 크기 측정
            wrapped = TypesettingService._wrap_text(draw, text, font, max_w)
            bbox = draw.multiline_textbbox((0, 0), wrapped, font=font)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]

            if tw <= max_w and th <= max_h:
                best = mid
                lo = mid + 1
            else:
                hi = mid - 1

        return best

    # ------------------------------------------------------------------
    # 텍스트 줄바꿈
    # ------------------------------------------------------------------

    @staticmethod
    def _wrap_text(
        draw: ImageDraw.ImageDraw,
        text: str,
        font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
        max_width: int,
    ) -> str:
        """폰트 기준으로 max_width 에 맞게 텍스트를 줄바꿈한다."""
        # 대략적인 글자당 너비로 한 줄 길이 추정
        if len(text) == 0:
            return text

        avg_char_w = max(
            draw.textlength("가나다라", font=font) / 4,
            draw.textlength("ABCD", font=font) / 4,
            1,
        )
        chars_per_line = max(int(max_width / avg_char_w), 1)

        lines = textwrap.wrap(text, width=chars_per_line)
        if not lines:
            return text

        return "\n".join(lines)
