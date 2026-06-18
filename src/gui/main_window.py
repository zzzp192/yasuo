"""PySide6 main window for the image compressor."""

from __future__ import annotations

import os
from pathlib import Path
import sys
import time
from typing import Dict, List, Optional

from PySide6.QtCore import QObject, QRunnable, Qt, QThreadPool, Signal
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QProgressBar,
    QRadioButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..core.compressor import CompressionOptions, ImageCompressor
from ..core.file_handler import FileHandler
from ..utils.config import (
    DEFAULT_COMPRESSION_LEVEL,
    DEFAULT_DENOISE_MODE,
    DEFAULT_DENOISE_STRENGTH,
    DEFAULT_KEEP_ORIGINAL,
    DEFAULT_OUTPUT_FORMAT,
    DENOISE_MODES,
    DRAG_DROP_TEXT,
    OUTPUT_FORMATS,
    QUALITY_LEVELS,
    WINDOW_SIZE,
    WINDOW_TITLE,
)
from ..utils.platform_ui import FONT_FAMILY, platform_subtitle


class WorkerSignals(QObject):
    """Signals emitted by a compression worker."""

    started = Signal(str)
    finished = Signal(str, int, int, float)
    failed = Signal(str, str)
    skipped = Signal(str)


class CompressionWorker(QRunnable):
    """Compress a single image on the global Qt thread pool."""

    def __init__(
        self,
        file_path: str,
        output_path: str,
        options: CompressionOptions,
        keep_original: bool,
        cancel_state: Dict[str, bool],
    ):
        super().__init__()
        self.file_path = file_path
        self.output_path = output_path
        self.options = options
        self.keep_original = keep_original
        self.cancel_state = cancel_state
        self.signals = WorkerSignals()

    def run(self) -> None:
        if self.cancel_state.get('cancelled'):
            self.signals.skipped.emit(self.file_path)
            return

        self.signals.started.emit(self.file_path)
        started_at = time.time()

        try:
            original_size, compressed_size = ImageCompressor.compress_image(
                self.file_path,
                self.output_path,
                options=self.options,
            )

            if (
                not self.keep_original
                and os.path.abspath(self.file_path) != os.path.abspath(self.output_path)
                and not self.cancel_state.get('cancelled')
            ):
                os.remove(self.file_path)

            self.signals.finished.emit(
                self.file_path,
                original_size,
                compressed_size,
                time.time() - started_at,
            )
        except Exception as exc:
            self.signals.failed.emit(self.file_path, str(exc))


class DropFrame(QFrame):
    """Drag-and-drop target for files and folders."""

    filesDropped = Signal(list)

    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)
        self.setObjectName('dropFrame')

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(6)

        title = QLabel(DRAG_DROP_TEXT)
        title.setObjectName('dropTitle')
        title.setAlignment(Qt.AlignCenter)

        subtitle = QLabel('支持 .tif / .tiff / .jpg / .jpeg，可拖放文件夹批量识别')
        subtitle.setObjectName('dropSubtitle')
        subtitle.setAlignment(Qt.AlignCenter)

        layout.addWidget(title)
        layout.addWidget(subtitle)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.setProperty('dragging', True)
            self.style().unpolish(self)
            self.style().polish(self)

    def dragLeaveEvent(self, event):
        self.setProperty('dragging', False)
        self.style().unpolish(self)
        self.style().polish(self)
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        self.setProperty('dragging', False)
        self.style().unpolish(self)
        self.style().polish(self)
        paths = [url.toLocalFile() for url in event.mimeData().urls() if url.toLocalFile()]
        if paths:
            self.filesDropped.emit(paths)
        event.acceptProposedAction()


class CompressorWindow(QMainWindow):
    """Main application window."""

    COLUMNS = ['文件名', '格式', '原始大小', '输出格式', '预计输出名', '状态', '压缩后', '节省空间']
    MESSAGE_BOX_STYLE = """
        QMessageBox {
            background-color: #FFFFFF;
        }
        QMessageBox QLabel {
            color: #0F172A;
            background: transparent;
        }
        QMessageBox QLabel#qt_msgbox_label {
            font-size: 14px;
            font-weight: 700;
            color: #0F172A;
        }
        QMessageBox QLabel#qt_msgbox_informativelabel {
            font-size: 13px;
            color: #334155;
        }
        QMessageBox QPushButton {
            min-width: 96px;
            min-height: 30px;
            border: 1px solid #CBD5E1;
            border-radius: 6px;
            background: #FFFFFF;
            color: #0F172A;
            padding: 6px 14px;
        }
        QMessageBox QPushButton:hover {
            border-color: #0369A1;
            background: #F0F9FF;
        }
        QMessageBox QPushButton:default {
            border-color: #0369A1;
            background: #0369A1;
            color: #FFFFFF;
            font-weight: 700;
        }
    """

    def __init__(self):
        super().__init__()
        self.setWindowTitle(WINDOW_TITLE)
        self.resize(*self._parse_window_size(WINDOW_SIZE))

        self.thread_pool = QThreadPool.globalInstance()
        self.files: List[Dict[str, object]] = []
        self.active_workers: List[CompressionWorker] = []
        self.path_to_row: Dict[str, int] = {}
        self.cancel_state = {'cancelled': False}
        self.processing = False
        self.completed_count = 0
        self.success_count = 0
        self.failed_count = 0
        self.total_saved = 0
        self.first_file_seconds: Optional[float] = None

        self._build_ui()
        self._apply_style()
        self._refresh_output_paths()

    def _build_ui(self) -> None:
        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(18, 18, 18, 14)
        root.setSpacing(14)
        self.setCentralWidget(central)

        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel('图像压缩工作台')
        title.setObjectName('appTitle')
        subtitle = QLabel(platform_subtitle())
        subtitle.setObjectName('appSubtitle')
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch(1)

        self.clear_button = QPushButton('清空列表')
        self.clear_button.clicked.connect(self._clear_files)
        header.addWidget(self.clear_button)
        root.addLayout(header)

        top = QGridLayout()
        top.setColumnStretch(0, 3)
        top.setColumnStretch(1, 2)
        top.setHorizontalSpacing(14)

        self.drop_frame = DropFrame()
        self.drop_frame.filesDropped.connect(self._add_paths)
        top.addWidget(self.drop_frame, 0, 0)

        settings = QFrame()
        settings.setObjectName('panel')
        settings_layout = QGridLayout(settings)
        settings_layout.setContentsMargins(18, 18, 18, 18)
        settings_layout.setHorizontalSpacing(12)
        settings_layout.setVerticalSpacing(12)

        settings_title = QLabel('压缩设置')
        settings_title.setObjectName('panelTitle')
        settings_layout.addWidget(settings_title, 0, 0, 1, 3)

        settings_layout.addWidget(QLabel('输出格式'), 1, 0)
        self.format_combo = QComboBox()
        self.format_combo.addItems(list(OUTPUT_FORMATS.keys()))
        self.format_combo.setCurrentText(DEFAULT_OUTPUT_FORMAT)
        self.format_combo.currentTextChanged.connect(self._on_format_changed)
        settings_layout.addWidget(self.format_combo, 1, 1, 1, 2)

        settings_layout.addWidget(QLabel('压缩档位'), 2, 0)
        self.quality_group = QButtonGroup(self)
        quality_layout = QHBoxLayout()
        for index, level in enumerate(QUALITY_LEVELS):
            button = QRadioButton(level)
            self.quality_group.addButton(button, index)
            quality_layout.addWidget(button)
            if level == DEFAULT_COMPRESSION_LEVEL:
                button.setChecked(True)
        quality_layout.addStretch(1)
        settings_layout.addLayout(quality_layout, 2, 1, 1, 2)

        settings_layout.addWidget(QLabel('降噪'), 3, 0)
        self.denoise_combo = QComboBox()
        self.denoise_combo.addItems(DENOISE_MODES)
        self.denoise_combo.setCurrentText(DEFAULT_DENOISE_MODE)
        settings_layout.addWidget(self.denoise_combo, 3, 1, 1, 2)

        settings_layout.addWidget(QLabel('线程数'), 4, 0)
        self.thread_spin = QSpinBox()
        self.thread_spin.setRange(1, max(1, os.cpu_count() or 8))
        self.thread_spin.setValue(max(1, (os.cpu_count() or 2) // 2))
        settings_layout.addWidget(self.thread_spin, 4, 1, 1, 2)

        self.keep_original_check = QCheckBox('保留原文件')
        self.keep_original_check.setChecked(DEFAULT_KEEP_ORIGINAL)
        settings_layout.addWidget(self.keep_original_check, 5, 0, 1, 3)

        self.format_hint = QLabel('')
        self.format_hint.setObjectName('hintText')
        self.format_hint.setWordWrap(True)
        settings_layout.addWidget(self.format_hint, 6, 0, 1, 3)

        browse_layout = QHBoxLayout()
        add_files = QPushButton('添加文件')
        add_files.clicked.connect(self._browse_files)
        add_folder = QPushButton('添加文件夹')
        add_folder.clicked.connect(self._browse_folder)
        browse_layout.addWidget(add_files)
        browse_layout.addWidget(add_folder)
        settings_layout.addLayout(browse_layout, 7, 0, 1, 3)

        top.addWidget(settings, 0, 1)
        root.addLayout(top)

        table_panel = QFrame()
        table_panel.setObjectName('panel')
        table_layout = QVBoxLayout(table_panel)
        table_layout.setContentsMargins(12, 12, 12, 12)
        table_layout.setSpacing(10)

        table_header = QHBoxLayout()
        table_title = QLabel('待处理文件')
        table_title.setObjectName('panelTitle')
        self.count_label = QLabel('0 个文件')
        self.count_label.setObjectName('hintText')
        table_header.addWidget(table_title)
        table_header.addWidget(self.count_label)
        table_header.addStretch(1)
        table_layout.addLayout(table_header)

        self.table = QTableWidget(0, len(self.COLUMNS))
        self.table.setHorizontalHeaderLabels(self.COLUMNS)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeToContents)
        table_layout.addWidget(self.table)
        root.addWidget(table_panel, 1)

        footer = QHBoxLayout()
        progress_box = QVBoxLayout()
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.status_label = QLabel('准备就绪')
        self.status_label.setObjectName('hintText')
        progress_box.addWidget(self.progress_bar)
        progress_box.addWidget(self.status_label)
        footer.addLayout(progress_box, 1)

        self.process_button = QPushButton('开始压缩')
        self.process_button.setObjectName('primaryButton')
        self.process_button.clicked.connect(self._toggle_processing)
        footer.addWidget(self.process_button)
        root.addLayout(footer)

        self._update_format_hint()

    def _apply_style(self) -> None:
        palette = self.palette()
        palette.setColor(QPalette.Window, QColor('#F8FAFC'))
        palette.setColor(QPalette.WindowText, QColor('#020617'))
        palette.setColor(QPalette.Base, QColor('#FFFFFF'))
        palette.setColor(QPalette.Text, QColor('#020617'))
        self.setPalette(palette)

        self.setStyleSheet(
            """
            QWidget {
                font-family: __FONT_FAMILY__;
                font-size: 13px;
                color: #020617;
            }
            #appTitle {
                font-size: 24px;
                font-weight: 700;
                color: #0F172A;
            }
            #appSubtitle, #hintText, #dropSubtitle {
                color: #475569;
            }
            #panel, #dropFrame {
                background: #FFFFFF;
                border: 1px solid #CBD5E1;
                border-radius: 8px;
            }
            #dropFrame[dragging="true"] {
                border: 2px solid #0369A1;
                background: #EFF6FF;
            }
            #dropTitle {
                font-size: 18px;
                font-weight: 700;
                color: #0F172A;
            }
            #panelTitle {
                font-size: 15px;
                font-weight: 700;
                color: #0F172A;
            }
            QPushButton {
                border: 1px solid #CBD5E1;
                border-radius: 6px;
                background: #FFFFFF;
                padding: 8px 14px;
            }
            QPushButton:hover {
                border-color: #0369A1;
                background: #F0F9FF;
            }
            QPushButton:disabled {
                color: #94A3B8;
                background: #F1F5F9;
            }
            #primaryButton {
                min-width: 132px;
                min-height: 38px;
                color: #FFFFFF;
                border: 1px solid #0369A1;
                background: #0369A1;
                font-weight: 700;
            }
            #primaryButton:hover {
                background: #075985;
            }
            QComboBox, QSpinBox {
                min-height: 30px;
                border: 1px solid #CBD5E1;
                border-radius: 6px;
                padding: 3px 8px;
                background: #FFFFFF;
            }
            QTableWidget {
                gridline-color: #E2E8F0;
                border: 1px solid #E2E8F0;
                border-radius: 6px;
                background: #FFFFFF;
                selection-background-color: #DBEAFE;
            }
            QHeaderView::section {
                background: #F1F5F9;
                color: #334155;
                border: none;
                border-right: 1px solid #E2E8F0;
                padding: 8px;
                font-weight: 700;
            }
            QProgressBar {
                height: 10px;
                border: 1px solid #CBD5E1;
                border-radius: 5px;
                background: #E2E8F0;
                text-align: center;
            }
            QProgressBar::chunk {
                border-radius: 5px;
                background: #0369A1;
            }
            """.replace('__FONT_FAMILY__', FONT_FAMILY)
        )

    def _create_message_box(
        self,
        icon: QMessageBox.Icon,
        title: str,
        text: str,
        informative_text: str = '',
    ) -> QMessageBox:
        """Create a high-contrast message box independent of system theme quirks."""
        message = QMessageBox(self)
        message.setIcon(icon)
        message.setWindowTitle(title)
        message.setText(text)
        if informative_text:
            message.setInformativeText(informative_text)
        message.setStyleSheet(self.MESSAGE_BOX_STYLE)
        message.setAutoFillBackground(True)
        palette = message.palette()
        palette.setColor(QPalette.Window, QColor('#FFFFFF'))
        palette.setColor(QPalette.WindowText, QColor('#0F172A'))
        palette.setColor(QPalette.Text, QColor('#0F172A'))
        palette.setColor(QPalette.ButtonText, QColor('#0F172A'))
        palette.setColor(QPalette.Base, QColor('#FFFFFF'))
        message.setPalette(palette)
        return message

    def _show_message(
        self,
        icon: QMessageBox.Icon,
        title: str,
        text: str,
        informative_text: str = '',
    ) -> None:
        message = self._create_message_box(icon, title, text, informative_text)
        message.setStandardButtons(QMessageBox.Ok)
        message.exec()

    def _browse_files(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            '选择图像文件',
            '',
            '支持的图像 (*.tif *.tiff *.jpg *.jpeg);;TIFF (*.tif *.tiff);;JPEG (*.jpg *.jpeg);;所有文件 (*.*)',
        )
        self._add_paths(paths)

    def _browse_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, '选择图像文件夹')
        if folder:
            self._add_paths([folder])

    def _add_paths(self, paths: List[str]) -> None:
        if self.processing:
            self._show_message(QMessageBox.Information, '正在处理', '压缩任务运行中，完成或取消后再添加文件。')
            return

        image_paths = FileHandler.get_supported_images_from_paths(paths)
        added = 0
        for image_path in image_paths:
            normalized = os.path.abspath(image_path)
            if normalized in self.path_to_row:
                continue

            row = self.table.rowCount()
            self.table.insertRow(row)
            self.path_to_row[normalized] = row
            self.files.append(
                {
                    'path': image_path,
                    'output_path': '',
                    'status': '等待',
                    'compressed_size': None,
                    'saved_size': None,
                }
            )
            self._populate_row(row)
            added += 1

        self._refresh_output_paths()
        self._update_counts()

        if paths and not image_paths:
            self._show_message(QMessageBox.Warning, '未找到文件', '没有找到支持的 TIFF/JPG 图像文件。')
        elif added:
            self.status_label.setText(f'已添加 {added} 个文件')

    def _populate_row(self, row: int) -> None:
        entry = self.files[row]
        file_path = str(entry['path'])
        path_obj = Path(file_path)
        size = FileHandler.get_file_size(file_path)
        values = [
            path_obj.name,
            path_obj.suffix.lower().lstrip('.').upper(),
            FileHandler.format_size(size),
            self.format_combo.currentText(),
            '',
            str(entry['status']),
            '-',
            '-',
        ]

        for col, value in enumerate(values):
            item = QTableWidgetItem(value)
            if col in (2, 6, 7):
                item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            else:
                item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.table.setItem(row, col, item)

    def _refresh_output_paths(self) -> None:
        output_format = self.format_combo.currentText()
        for row, entry in enumerate(self.files):
            output_path = ImageCompressor.get_output_path(str(entry['path']), output_format)
            entry['output_path'] = output_path
            self._set_table_text(row, 3, output_format)
            self._set_table_text(row, 4, Path(output_path).name)

    def _on_format_changed(self, output_format: str) -> None:
        default_level = OUTPUT_FORMATS[output_format]['default']
        for button in self.quality_group.buttons():
            button.setChecked(button.text() == default_level)
        self._refresh_output_paths()
        self._update_format_hint()

    def _update_format_hint(self) -> None:
        output_format = self.format_combo.currentText()
        info = OUTPUT_FORMATS[output_format]
        if output_format == 'JPEG':
            self.format_hint.setText('JPEG 清晰档从质量 88 开始，若原图已很小会自适应降到 76；JPG 输入自动关闭降噪。')
        else:
            self.format_hint.setText(str(info.get('description', '')))

    def _toggle_processing(self) -> None:
        if self.processing:
            self._cancel_processing()
            return
        self._start_processing()

    def _start_processing(self) -> None:
        if not self.files:
            self._show_message(QMessageBox.Warning, '没有文件', '请先添加要压缩的 TIFF/JPG 图像。')
            return

        same_format_action = self._resolve_same_format_jpeg_action()
        if same_format_action == 'cancel':
            return

        self._prepare_rows_for_processing(same_format_action)
        self.thread_pool.setMaxThreadCount(self.thread_spin.value())
        self.cancel_state = {'cancelled': False}
        self.processing = True
        self.completed_count = 0
        self.success_count = 0
        self.failed_count = 0
        self.total_saved = 0
        self.first_file_seconds = None
        self.active_workers = []
        self.progress_bar.setValue(0)
        self.process_button.setText('取消')
        self.clear_button.setEnabled(False)
        self.format_combo.setEnabled(False)
        self.thread_spin.setEnabled(False)
        self.keep_original_check.setEnabled(False)
        self.denoise_combo.setEnabled(False)
        for button in self.quality_group.buttons():
            button.setEnabled(False)

        for entry in self.files:
            worker = CompressionWorker(
                str(entry['path']),
                str(entry['output_path']),
                self._build_options(str(entry['path']), str(entry['output_path'])),
                self.keep_original_check.isChecked(),
                self.cancel_state,
            )
            worker.signals.started.connect(self._on_worker_started)
            worker.signals.finished.connect(self._on_worker_finished)
            worker.signals.failed.connect(self._on_worker_failed)
            worker.signals.skipped.connect(self._on_worker_skipped)
            self.active_workers.append(worker)
            self.thread_pool.start(worker)

    def _resolve_same_format_jpeg_action(self) -> str:
        output_format = self.format_combo.currentText()
        affected = [
            entry
            for entry in self.files
            if ImageCompressor.is_same_format_jpeg_output(str(entry['path']), output_format)
            and os.path.abspath(str(entry['path']))
            == os.path.abspath(ImageCompressor.get_output_path(str(entry['path']), output_format))
        ]
        if not affected:
            return 'overwrite'

        message = self._create_message_box(
            QMessageBox.Warning,
            '确认 JPG 同格式压缩',
            f'有 {len(affected)} 个 JPG 文件会输出到原路径。',
            '请选择本次批量任务如何处理这些文件。',
        )
        overwrite = message.addButton('覆盖原图', QMessageBox.DestructiveRole)
        copy = message.addButton('生成 _compressed 副本', QMessageBox.AcceptRole)
        cancel = message.addButton('取消', QMessageBox.RejectRole)
        message.setDefaultButton(copy)
        message.exec()

        clicked = message.clickedButton()
        if clicked == overwrite:
            return 'overwrite'
        if clicked == copy:
            return 'copy'
        if clicked == cancel:
            return 'cancel'
        return 'cancel'

    def _prepare_rows_for_processing(self, same_format_action: str) -> None:
        output_format = self.format_combo.currentText()
        for row, entry in enumerate(self.files):
            file_path = str(entry['path'])
            output_path = ImageCompressor.get_output_path(file_path, output_format)
            same_format_jpeg = ImageCompressor.is_same_format_jpeg_output(file_path, output_format)
            same_path = os.path.abspath(file_path) == os.path.abspath(output_path)

            if same_format_jpeg and same_path and same_format_action == 'copy':
                output_path = ImageCompressor.get_compressed_copy_path(file_path, output_format)

            entry['output_path'] = output_path
            entry['status'] = '排队'
            entry['compressed_size'] = None
            entry['saved_size'] = None
            self._set_table_text(row, 4, Path(output_path).name)
            self._set_table_text(row, 5, '排队')
            self._set_table_text(row, 6, '-')
            self._set_table_text(row, 7, '-')

    def _build_options(self, input_path: str, output_path: str) -> CompressionOptions:
        output_format = self.format_combo.currentText()
        level = self._selected_quality_level()
        return CompressionOptions(
            output_format=output_format,
            quality=OUTPUT_FORMATS[output_format]['levels'][level],
            denoise_mode=self.denoise_combo.currentText(),
            denoise_strength=DEFAULT_DENOISE_STRENGTH,
            jpeg_subsampling=0,
            preserve_metadata=True,
            allow_overwrite=os.path.abspath(input_path) == os.path.abspath(output_path),
        )

    def _selected_quality_level(self) -> str:
        button = self.quality_group.checkedButton()
        return button.text() if button else OUTPUT_FORMATS[self.format_combo.currentText()]['default']

    def _cancel_processing(self) -> None:
        self.cancel_state['cancelled'] = True
        self.process_button.setEnabled(False)
        self.process_button.setText('正在取消...')
        self.status_label.setText('正在取消未开始的任务，已开始的文件会处理完成。')

    def _on_worker_started(self, file_path: str) -> None:
        row = self._row_for_path(file_path)
        if row is not None:
            self._set_table_text(row, 5, '处理中')
        self.status_label.setText(f'正在处理：{Path(file_path).name}')

    def _on_worker_finished(
        self,
        file_path: str,
        original_size: int,
        compressed_size: int,
        elapsed: float,
    ) -> None:
        row = self._row_for_path(file_path)
        saved = original_size - compressed_size
        self.success_count += 1
        self.total_saved += saved
        if self.first_file_seconds is None:
            self.first_file_seconds = elapsed

        if row is not None:
            self._set_table_text(row, 5, '完成')
            self._set_table_text(row, 6, FileHandler.format_size(compressed_size))
            self._set_table_text(row, 7, FileHandler.format_size(saved))
        self._mark_completed(file_path)

    def _on_worker_failed(self, file_path: str, error: str) -> None:
        self.failed_count += 1
        row = self._row_for_path(file_path)
        if row is not None:
            self._set_table_text(row, 5, '失败')
        self._show_message(QMessageBox.Critical, '处理失败', Path(file_path).name, error)
        self._mark_completed(file_path)

    def _on_worker_skipped(self, file_path: str) -> None:
        row = self._row_for_path(file_path)
        if row is not None:
            self._set_table_text(row, 5, '已取消')
        self._mark_completed(file_path)

    def _mark_completed(self, file_path: str) -> None:
        self.completed_count += 1
        total = len(self.files)
        progress = int((self.completed_count / total) * 100) if total else 0
        self.progress_bar.setValue(progress)

        remaining_text = '计算中'
        if self.first_file_seconds is not None:
            remaining = max(0, total - self.completed_count) * self.first_file_seconds
            remaining_text = f'{int(remaining // 60)}分{int(remaining % 60)}秒'

        self.status_label.setText(
            f'进度 {self.completed_count}/{total}，预计剩余 {remaining_text}'
        )

        if self.completed_count >= total:
            self._finish_processing()

    def _finish_processing(self) -> None:
        cancelled = self.cancel_state.get('cancelled')
        self.processing = False
        self.process_button.setEnabled(True)
        self.process_button.setText('开始压缩')
        self.clear_button.setEnabled(True)
        self.format_combo.setEnabled(True)
        self.thread_spin.setEnabled(True)
        self.keep_original_check.setEnabled(True)
        self.denoise_combo.setEnabled(True)
        for button in self.quality_group.buttons():
            button.setEnabled(True)
        self.active_workers.clear()

        saved_text = FileHandler.format_size(self.total_saved)
        if cancelled:
            self.status_label.setText(
                f'已取消，完成 {self.success_count} 个，失败 {self.failed_count} 个，节省 {saved_text}'
            )
        else:
            self.status_label.setText(
                f'完成 {self.success_count} 个，失败 {self.failed_count} 个，节省 {saved_text}'
            )
            self._show_message(
                QMessageBox.Information,
                '压缩完成',
                f'成功处理 {self.success_count}/{len(self.files)} 个文件',
                f'节省空间：{saved_text}',
            )

    def _clear_files(self) -> None:
        if self.processing:
            return
        self.files.clear()
        self.path_to_row.clear()
        self.table.setRowCount(0)
        self.progress_bar.setValue(0)
        self.status_label.setText('准备就绪')
        self._update_counts()

    def _update_counts(self) -> None:
        self.count_label.setText(f'{len(self.files)} 个文件')

    def _set_table_text(self, row: int, col: int, value: str) -> None:
        item = self.table.item(row, col)
        if item is None:
            item = QTableWidgetItem()
            self.table.setItem(row, col, item)
        item.setText(value)

    def _row_for_path(self, file_path: str) -> Optional[int]:
        return self.path_to_row.get(os.path.abspath(file_path))

    @staticmethod
    def _parse_window_size(size: str) -> tuple[int, int]:
        width, height = size.lower().split('x', 1)
        return int(width), int(height)


class MainWindow:
    """Application wrapper kept compatible with the original entry point."""

    def __init__(self):
        self.app = QApplication.instance() or QApplication(sys.argv)
        self.window = CompressorWindow()

    def run(self) -> int:
        self.window.show()
        return self.app.exec()
