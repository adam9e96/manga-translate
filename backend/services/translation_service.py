"""
번역 서비스.

deep-translator (Google Translate) 를 사용하여 번역을 수행한다.
API 기반이므로 모델 로딩이 없고, 번역 품질이 높다.
"""

from __future__ import annotations

from models.domain import TranslationResult

# ---------------------------------------------------------------------------
# 유니코드 범위 상수 (언어 감지용)
# ---------------------------------------------------------------------------
_HIRAGANA_START = "\u3040"
_KATAKANA_END = "\u30ff"
_CJK_START = "\u4e00"
_CJK_END = "\u9faf"


class TranslationService:
    """Google Translate 기반 번역 서비스."""

    def __init__(self) -> None:
        self._translator_cache: dict[tuple[str, str], object] = {}

    # ------------------------------------------------------------------
    # 공개 API
    # ------------------------------------------------------------------

    def translate(
        self,
        text: str,
        target_language: str,
        source_language: str | None = None,
    ) -> TranslationResult:
        """텍스트를 target_language 로 번역한다.

        source_language 가 지정되면 언어 감지를 건너뛰고 해당 언어를 사용한다.
        """
        if not text.strip():
            return TranslationResult(translated_text="", detected_language="unknown")

        if source_language:
            source = source_language
        else:
            detected = self._detect_language(text)
            source = self._resolve_source(detected)

        if source == target_language:
            return TranslationResult(translated_text=text, detected_language=source)

        translator = self._get_translator(source, target_language)
        translated = translator.translate(text)

        return TranslationResult(
            translated_text=translated or text,
            detected_language=source,
        )

    def translate_batch(
        self,
        texts: list[str],
        target_language: str,
        source_language: str | None = None,
    ) -> list[TranslationResult]:
        """여러 텍스트를 한 번에 번역한다.

        source_language 가 지정되면 언어 감지를 건너뛰고 해당 언어를 사용한다.
        구분자(\\n\\n)로 이어 붙여 단일 API 호출로 처리하고,
        분할 실패 시 개별 번역으로 폴백한다.
        """
        if not texts:
            return []

        non_empty: list[tuple[int, str]] = [
            (i, t) for i, t in enumerate(texts) if t.strip()
        ]

        if not non_empty:
            return [
                TranslationResult(translated_text="", detected_language="unknown")
                for _ in texts
            ]

        combined = " ".join(t for _, t in non_empty)

        if source_language:
            source = source_language
        else:
            detected = self._detect_language(combined)
            source = self._resolve_source(detected)

        if source == target_language:
            return [
                TranslationResult(translated_text=t, detected_language=source)
                for t in texts
            ]

        translator = self._get_translator(source, target_language)

        # 구분자로 묶어 한 번에 번역
        _SEP = "\n\n"
        joined = _SEP.join(t for _, t in non_empty)
        translated = translator.translate(joined)

        parts = translated.split(_SEP) if translated else []

        # 결과 매핑
        results: list[TranslationResult] = [
            TranslationResult(translated_text="", detected_language="unknown")
            for _ in texts
        ]

        if len(parts) == len(non_empty):
            for (orig_idx, _), part in zip(non_empty, parts):
                results[orig_idx] = TranslationResult(
                    translated_text=part.strip(),
                    detected_language=source,
                )
        else:
            # 분할 실패 — 개별 번역 폴백
            for orig_idx, t in non_empty:
                tr = translator.translate(t)
                results[orig_idx] = TranslationResult(
                    translated_text=tr or t,
                    detected_language=source,
                )

        return results

    # ------------------------------------------------------------------
    # 언어 감지
    # ------------------------------------------------------------------

    def _detect_language(self, text: str) -> str:
        """문자 범위 기반 간이 언어 감지."""
        has_japanese = any(
            (_HIRAGANA_START <= ch <= _KATAKANA_END)
            or (_CJK_START <= ch <= _CJK_END)
            for ch in text
        )
        if has_japanese:
            return "ja"

        has_latin = any("A" <= ch <= "z" for ch in text)
        if has_latin:
            return "en"

        return "unknown"

    # ------------------------------------------------------------------
    # Google Translate 연동
    # ------------------------------------------------------------------

    def _resolve_source(self, detected: str) -> str:
        """감지 실패 시 일본어를 기본값으로 사용한다."""
        if detected == "unknown":
            return "ja"
        return detected

    def _get_translator(self, source: str, target: str):
        """GoogleTranslator 인스턴스를 캐시하여 반환한다."""
        key = (source, target)
        if key not in self._translator_cache:
            from deep_translator import GoogleTranslator

            self._translator_cache[key] = GoogleTranslator(
                source=source, target=target
            )
        return self._translator_cache[key]
