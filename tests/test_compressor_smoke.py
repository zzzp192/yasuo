from pathlib import Path

from PIL import Image

from src.core.compressor import CompressionOptions, ImageCompressor


def test_tiff_can_be_compressed_to_jpeg(tmp_path: Path) -> None:
    source = tmp_path / "source.tiff"
    target = tmp_path / "target.jpg"
    Image.new("L", (64, 64), color=128).save(source, format="TIFF")

    original, compressed = ImageCompressor.compress_image(
        str(source),
        str(target),
        options=CompressionOptions(
            output_format="JPEG",
            quality=82,
            denoise_mode="关闭",
            preserve_metadata=False,
        ),
    )

    assert original > 0
    assert compressed > 0
    assert target.read_bytes().startswith(b"\xff\xd8")
