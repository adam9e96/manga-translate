"""
문서 저장소 서비스.

업로드된 파일(이미지·CBZ)을 디스크에 저장하고,
메타데이터 파일을 통해 문서를 다시 불러오는 역할을 담당한다.
"""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from PIL import Image

from config import SUPPORTED_IMAGE_EXTENSIONS
from models.domain import StoredDocument, StoredPage


class DocumentStore:
    """파일 기반 문서 저장소."""

    def __init__(self, root_dir: Path) -> None:
        self.root_dir = root_dir
        self.root_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # 공개 API
    # ------------------------------------------------------------------

    async def save_upload(self, upload: UploadFile) -> StoredDocument:
        """업로드 파일을 저장하고, 문서 메타데이터를 반환한다."""
        if not upload.filename:
            raise ValueError("File name is missing.")

        document_id = uuid4().hex
        document_dir = self.root_dir / document_id
        document_dir.mkdir(parents=True, exist_ok=True)
        input_path = document_dir / upload.filename

        # 업로드 파일을 디스크에 기록
        with input_path.open("wb") as buffer:
            shutil.copyfileobj(upload.file, buffer)

        suffix = input_path.suffix.lower()

        if suffix == ".cbz":
            return self._extract_cbz(document_id, upload.filename, document_dir, input_path)

        if suffix in SUPPORTED_IMAGE_EXTENSIONS:
            return self._store_single_image(document_id, upload.filename, document_dir, input_path)

        raise ValueError("Unsupported file type. Upload a CBZ or image file.")

    def get_document(self, document_id: str) -> StoredDocument:
        """document_id 로 기존 문서를 불러온다.

        메타 파일(meta.txt)을 파싱하여 StoredDocument 를 복원한다.
        """
        document_dir = self.root_dir / document_id
        meta_path = document_dir / "meta.txt"

        if not meta_path.exists():
            raise FileNotFoundError(document_id)

        lines = meta_path.read_text(encoding="utf-8").splitlines()
        file_name = lines[0]
        media_type = lines[1]

        pages: list[StoredPage] = []
        for line in lines[2:]:
            index_str, name, relative_path, width_str, height_str = line.split("|")
            pages.append(
                StoredPage(
                    index=int(index_str),
                    name=name,
                    path=document_dir / relative_path,
                    width=int(width_str),
                    height=int(height_str),
                )
            )

        return StoredDocument(
            document_id=document_id,
            file_name=file_name,
            media_type=media_type,
            directory=document_dir,
            pages=pages,
        )

    # ------------------------------------------------------------------
    # 내부 헬퍼
    # ------------------------------------------------------------------

    def _store_single_image(
        self,
        document_id: str,
        file_name: str,
        document_dir: Path,
        input_path: Path,
    ) -> StoredDocument:
        """단일 이미지 파일을 문서로 저장한다."""
        with Image.open(input_path) as image:
            width, height = image.size

        pages = [
            StoredPage(index=0, name=input_path.name, path=input_path, width=width, height=height)
        ]
        self._write_meta(document_dir, file_name, "image", pages)
        return StoredDocument(document_id, file_name, "image", document_dir, pages)

    def _extract_cbz(
        self,
        document_id: str,
        file_name: str,
        document_dir: Path,
        input_path: Path,
    ) -> StoredDocument:
        """CBZ(ZIP) 아카이브를 페이지별 이미지로 추출한다."""
        pages_dir = document_dir / "pages"
        pages_dir.mkdir(exist_ok=True)

        with zipfile.ZipFile(input_path) as archive:
            # 아카이브 내 지원 이미지만 필터링하여 정렬
            candidates = sorted(
                name
                for name in archive.namelist()
                if Path(name).suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS
            )
            if not candidates:
                raise ValueError("CBZ does not contain supported image files.")

            for name in candidates:
                target_path = pages_dir / Path(name).name
                with archive.open(name) as source, target_path.open("wb") as target:
                    shutil.copyfileobj(source, target)

        # 추출된 이미지들의 크기를 측정하여 페이지 목록 생성
        pages: list[StoredPage] = []
        for index, path in enumerate(sorted(pages_dir.iterdir())):
            with Image.open(path) as image:
                width, height = image.size
            pages.append(
                StoredPage(index=index, name=path.name, path=path, width=width, height=height)
            )

        self._write_meta(document_dir, file_name, "cbz", pages)
        return StoredDocument(document_id, file_name, "cbz", document_dir, pages)

    def _write_meta(
        self,
        document_dir: Path,
        file_name: str,
        media_type: str,
        pages: list[StoredPage],
    ) -> None:
        """문서 메타데이터를 meta.txt 파일로 기록한다.

        형식:
            줄 1: 파일명
            줄 2: 미디어 타입
            줄 3+: index|name|relative_path|width|height
        """
        lines = [file_name, media_type]
        for page in pages:
            relative = page.path.relative_to(document_dir)
            lines.append(f"{page.index}|{page.name}|{relative}|{page.width}|{page.height}")
        (document_dir / "meta.txt").write_text("\n".join(lines), encoding="utf-8")
