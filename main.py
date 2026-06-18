"""Image Compressor - Main entry point"""

import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from src.gui.main_window import MainWindow


def main():
    """Main application entry point"""
    app = MainWindow()
    app.run()


if __name__ == '__main__':
    main()
