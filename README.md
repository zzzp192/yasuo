# TIFF Compressor

A Python-based tool for compressing electron microscopy TIFF files with a user-friendly GUI.

## Features

- Drag & drop support for files and folders
- Multiple output formats (JPEG, WebP, PNG)
- Adjustable compression quality
- Batch processing
- Option to preserve original files
- Preview before/after file sizes

## Requirements

- Python 3.8+
- See requirements.txt for dependencies

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python main.py
```

## Project Structure

```
tiff-compressor/
├── main.py                 # Application entry point
├── requirements.txt        # Python dependencies
├── src/
│   ├── __init__.py
│   ├── gui/
│   │   ├── __init__.py
│   │   └── main_window.py  # Main GUI window
│   ├── core/
│   │   ├── __init__.py
│   │   ├── compressor.py   # Image compression logic
│   │   └── file_handler.py # File operations
│   └── utils/
│       ├── __init__.py
│       └── config.py       # Configuration settings
└── output/                 # Default output directory
```

## Future Enhancements

- Batch processing with progress tracking
- Image format conversion
- Metadata preservation options
- Custom compression profiles
- Command-line interface
