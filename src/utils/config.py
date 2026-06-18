"""Configuration settings for the application."""

# Supported input formats
TIFF_INPUT_FORMATS = ('.tif', '.tiff')
JPEG_INPUT_FORMATS = ('.jpg', '.jpeg')
SUPPORTED_INPUT_FORMATS = TIFF_INPUT_FORMATS + JPEG_INPUT_FORMATS

# Compression levels. JPEG defaults to a text-safe, clarity-first profile.
COMPRESSION_LEVELS = {
    'JPEG': {
        'ext': '.jpg',
        'levels': {
            '清晰': 88,
            '均衡': 82,
            '高压缩': 74,
        },
        'default': '清晰',
        'description': '兼容性最好，适合存档和分享',
    },
    'WebP': {
        'ext': '.webp',
        'levels': {
            '清晰': 88,
            '均衡': 80,
            '高压缩': 72,
        },
        'default': '均衡',
        'description': '体积更小，适合网页和长期存储',
    },
    'PNG': {
        'ext': '.png',
        'levels': {
            '清晰': 6,
            '均衡': 7,
            '高压缩': 9,
        },
        'default': '均衡',
        'description': '无损保存，文件通常更大',
    },
}

OUTPUT_FORMATS = COMPRESSION_LEVELS

# Default settings
DEFAULT_OUTPUT_FORMAT = 'JPEG'
DEFAULT_KEEP_ORIGINAL = True
DEFAULT_DENOISE_MODE = '自动'
DEFAULT_DENOISE_STRENGTH = 100
DEFAULT_COMPRESSION_LEVEL = OUTPUT_FORMATS[DEFAULT_OUTPUT_FORMAT]['default']
QUALITY_LEVELS = ('清晰', '均衡', '高压缩')
DENOISE_MODES = ('自动', '开启', '关闭')

# GUI settings
WINDOW_TITLE = '育材堂电镜助手 v2.0.0'
WINDOW_SIZE = '1080x720'
DRAG_DROP_TEXT = '拖放 TIFF/JPG 文件或文件夹到这里'

# File size limits (in MB)
MAX_FILE_SIZE_WARNING = 100
