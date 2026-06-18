"""File handling operations."""

import os
from pathlib import Path
from typing import Iterable, List

from ..utils.config import JPEG_INPUT_FORMATS, SUPPORTED_INPUT_FORMATS, TIFF_INPUT_FORMATS


class FileHandler:
    """Handles image file and directory operations."""

    @staticmethod
    def is_supported_image(file_path: str) -> bool:
        """Check whether the file extension is supported by the compressor."""
        return Path(file_path).suffix.lower() in SUPPORTED_INPUT_FORMATS

    @staticmethod
    def is_tiff_image(file_path: str) -> bool:
        """Check whether the file is a TIFF image."""
        return Path(file_path).suffix.lower() in TIFF_INPUT_FORMATS

    @staticmethod
    def is_jpeg_image(file_path: str) -> bool:
        """Check whether the file is a JPEG image."""
        return Path(file_path).suffix.lower() in JPEG_INPUT_FORMATS

    @staticmethod
    def get_supported_images(path: str) -> List[str]:
        """Get all supported images from a file or directory path."""
        path_obj = Path(path)

        if path_obj.is_file():
            return [str(path_obj)] if FileHandler.is_supported_image(str(path_obj)) else []

        if path_obj.is_dir():
            return [
                str(file_path)
                for file_path in path_obj.rglob('*')
                if file_path.is_file() and FileHandler.is_supported_image(str(file_path))
            ]

        return []

    @staticmethod
    def get_supported_images_from_paths(paths: Iterable[str]) -> List[str]:
        """Collect supported images from multiple files or directories."""
        images: List[str] = []
        seen = set()
        for path in paths:
            for image_path in FileHandler.get_supported_images(path):
                normalized = os.path.abspath(image_path)
                if normalized not in seen:
                    seen.add(normalized)
                    images.append(image_path)
        return images

    @staticmethod
    def get_file_size(file_path: str) -> int:
        """Get file size in bytes."""
        return os.path.getsize(file_path)

    @staticmethod
    def format_size(size_bytes: int) -> str:
        """Format bytes to a human-readable size."""
        value = float(size_bytes)
        for unit in ['B', 'KB', 'MB', 'GB']:
            if value < 1024.0:
                return f'{value:.2f} {unit}'
            value /= 1024.0
        return f'{value:.2f} TB'

    @staticmethod
    def is_tiff_file(file_path: str) -> bool:
        """Backward-compatible wrapper for older callers."""
        return FileHandler.is_supported_image(file_path)

    @staticmethod
    def get_tiff_files(path: str) -> List[str]:
        """Backward-compatible wrapper for older callers."""
        return FileHandler.get_supported_images(path)
