"""Image compression functionality."""

from dataclasses import dataclass
import os
from pathlib import Path
from typing import Dict, Optional, Tuple
import uuid

import cv2
import numpy as np
from PIL import Image, ImageOps

from ..utils.config import JPEG_INPUT_FORMATS, OUTPUT_FORMATS, TIFF_INPUT_FORMATS


@dataclass(frozen=True)
class CompressionOptions:
    """Effective options for a single compression operation."""

    output_format: str = 'JPEG'
    quality: int = 88
    denoise_mode: str = '自动'
    denoise_strength: int = 100
    jpeg_subsampling: int = 0
    min_jpeg_quality: int = 76
    preserve_metadata: bool = True
    allow_overwrite: bool = True


class ImageCompressor:
    """Handles image compression operations."""

    @staticmethod
    def should_denoise(input_path: str, mode: str) -> bool:
        """Resolve the denoise mode for the input file type."""
        if mode == '开启':
            return True
        if mode == '关闭':
            return False
        return Path(input_path).suffix.lower() in TIFF_INPUT_FORMATS

    @staticmethod
    def compress_image(
        input_path: str,
        output_path: str,
        output_format: str = 'JPEG',
        quality: int = 88,
        denoise: int = 0,
        options: Optional[CompressionOptions] = None,
    ) -> Tuple[int, int]:
        """
        Compress an image to the specified format.

        Returns:
            (original_size, compressed_size) in bytes.
        """
        if options is None:
            denoise_mode = '开启' if denoise > 0 else '关闭'
            options = CompressionOptions(
                output_format=output_format,
                quality=quality,
                denoise_mode=denoise_mode,
                denoise_strength=denoise,
            )

        input_abs = os.path.abspath(input_path)
        output_abs = os.path.abspath(output_path)
        if input_abs == output_abs and not options.allow_overwrite:
            raise ValueError('输出路径与原文件相同，且未允许覆盖原文件。')

        original_size = Path(input_path).stat().st_size
        output_format = options.output_format
        temp_path = f'{output_path}.{uuid.uuid4().hex}.tmp'

        try:
            with Image.open(input_path) as opened:
                img = ImageOps.exif_transpose(opened)
                metadata = ImageCompressor._collect_metadata(opened, options)

                if ImageCompressor.should_denoise(input_path, options.denoise_mode):
                    img = ImageCompressor._denoise_upper_region(img, options.denoise_strength)

                img = ImageCompressor._prepare_for_format(img, output_format)
                save_kwargs = ImageCompressor._build_save_kwargs(output_format, options, metadata)
                img.save(temp_path, format=output_format, **save_kwargs)
                ImageCompressor._retry_jpeg_if_larger(
                    img,
                    temp_path,
                    output_format,
                    options,
                    save_kwargs,
                    original_size,
                )

            if os.path.exists(output_path):
                os.remove(output_path)
            os.replace(temp_path, output_path)
        except Exception:
            if os.path.exists(temp_path):
                try:
                    os.remove(temp_path)
                except OSError:
                    pass
            raise

        compressed_size = Path(output_path).stat().st_size
        return original_size, compressed_size

    @staticmethod
    def _collect_metadata(img: Image.Image, options: CompressionOptions) -> Dict[str, object]:
        """Collect metadata Pillow can safely write back for compressed outputs."""
        if not options.preserve_metadata:
            return {}

        metadata: Dict[str, object] = {}
        if img.info.get('icc_profile'):
            metadata['icc_profile'] = img.info['icc_profile']
        if img.info.get('exif'):
            metadata['exif'] = img.info['exif']
        if img.info.get('dpi'):
            metadata['dpi'] = img.info['dpi']
        return metadata

    @staticmethod
    def _denoise_upper_region(img: Image.Image, denoise_strength: int) -> Image.Image:
        """Apply non-local means denoising to the upper region of the image."""
        img_array = np.array(img)
        if img_array.size == 0:
            return img

        upper_height = min(2048, img_array.shape[0])
        upper_part = img_array[:upper_height, :]
        lower_part = img_array[upper_height:, :]

        h = max(1, int(denoise_strength / 10))
        if len(upper_part.shape) == 3:
            if upper_part.shape[2] == 4:
                rgb = upper_part[:, :, :3]
                alpha = upper_part[:, :, 3:]
                denoised_rgb = cv2.fastNlMeansDenoisingColored(rgb, None, h, h, 7, 21)
                upper_denoised = np.concatenate([denoised_rgb, alpha], axis=2)
            else:
                upper_denoised = cv2.fastNlMeansDenoisingColored(upper_part, None, h, h, 7, 21)
        else:
            upper_denoised = cv2.fastNlMeansDenoising(upper_part, None, h, 7, 21)

        img_array = np.vstack([upper_denoised, lower_part]) if lower_part.size else upper_denoised
        return Image.fromarray(img_array)

    @staticmethod
    def _prepare_for_format(img: Image.Image, output_format: str) -> Image.Image:
        """Convert image mode when the selected output format requires it."""
        if output_format == 'JPEG' and img.mode not in ('RGB', 'L'):
            if img.mode in ('RGBA', 'LA', 'P'):
                rgba = img.convert('RGBA')
                background = Image.new('RGBA', rgba.size, (255, 255, 255, 255))
                background.alpha_composite(rgba)
                return background.convert('RGB')
            return img.convert('RGB')

        if output_format == 'WebP' and img.mode == 'P':
            return img.convert('RGBA')

        return img

    @staticmethod
    def _build_save_kwargs(
        output_format: str,
        options: CompressionOptions,
        metadata: Dict[str, object],
    ) -> Dict[str, object]:
        """Build Pillow save options for the selected output format."""
        save_kwargs: Dict[str, object] = {'optimize': True}

        if output_format == 'JPEG':
            save_kwargs.update(
                quality=options.quality,
                subsampling=options.jpeg_subsampling,
                progressive=True,
            )
            save_kwargs.update(metadata)
        elif output_format == 'WebP':
            save_kwargs.update(quality=options.quality, method=6)
            if metadata.get('icc_profile'):
                save_kwargs['icc_profile'] = metadata['icc_profile']
            if metadata.get('exif'):
                save_kwargs['exif'] = metadata['exif']
        elif output_format == 'PNG':
            save_kwargs['compress_level'] = options.quality
            if metadata.get('icc_profile'):
                save_kwargs['icc_profile'] = metadata['icc_profile']
            if metadata.get('dpi'):
                save_kwargs['dpi'] = metadata['dpi']

        return save_kwargs

    @staticmethod
    def _retry_jpeg_if_larger(
        img: Image.Image,
        temp_path: str,
        output_format: str,
        options: CompressionOptions,
        save_kwargs: Dict[str, object],
        original_size: int,
    ) -> None:
        """Keep JPEG text-safe, but avoid growing already-compressed inputs."""
        if output_format != 'JPEG' or options.quality <= options.min_jpeg_quality:
            return

        if Path(temp_path).stat().st_size < original_size:
            return

        retry_qualities = [
            quality
            for quality in (84, 80, options.min_jpeg_quality)
            if options.min_jpeg_quality <= quality < options.quality
        ]

        for quality in retry_qualities:
            retry_kwargs = dict(save_kwargs)
            retry_kwargs['quality'] = quality
            if os.path.exists(temp_path):
                os.remove(temp_path)
            img.save(temp_path, format=output_format, **retry_kwargs)
            if Path(temp_path).stat().st_size < original_size:
                break

    @staticmethod
    def get_output_path(input_path: str, output_format: str, output_dir: str = None) -> str:
        """Generate an output file path."""
        input_file = Path(input_path)
        ext = OUTPUT_FORMATS[output_format]['ext']

        if output_dir:
            output_path = Path(output_dir) / f'{input_file.stem}{ext}'
        else:
            output_path = input_file.parent / f'{input_file.stem}{ext}'

        return str(output_path)

    @staticmethod
    def get_compressed_copy_path(input_path: str, output_format: str, output_dir: str = None) -> str:
        """Generate a non-overwriting compressed-copy path."""
        base_output = Path(ImageCompressor.get_output_path(input_path, output_format, output_dir))
        candidate = base_output.with_name(f'{base_output.stem}_compressed{base_output.suffix}')
        index = 1

        while candidate.exists():
            candidate = base_output.with_name(
                f'{base_output.stem}_compressed_{index}{base_output.suffix}'
            )
            index += 1

        return str(candidate)

    @staticmethod
    def is_same_format_jpeg_output(input_path: str, output_format: str) -> bool:
        """Check whether a JPEG input would be written back as JPEG."""
        return Path(input_path).suffix.lower() in JPEG_INPUT_FORMATS and output_format == 'JPEG'
