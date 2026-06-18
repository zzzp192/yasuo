# 育材堂电镜助手 / TIFF Compressor

[![Build Apple Silicon](https://github.com/zzzp192/yasuo/actions/workflows/build-macos-arm64.yml/badge.svg)](https://github.com/zzzp192/yasuo/actions/workflows/build-macos-arm64.yml)

用于批量压缩电镜 TIFF/JPG 图像的桌面工具，支持拖放、JPEG/WebP/PNG 输出、压缩质量设置、降噪和批量处理。

## Apple Silicon 版本

项目通过 GitHub Actions 在原生 Apple Silicon runner 上构建，支持 M1、M2、M3、M4 及后续 M 系列芯片，不依赖 Rosetta。

构建产物包括：

- `育材堂电镜助手-apple-silicon.dmg`
- `育材堂电镜助手-apple-silicon.zip`
- 对应的 SHA-256 校验文件

当前版本未使用 Apple Developer 证书签名或公证。请参阅 [macOS 安装说明](docs/macos安装说明.md)完成首次启动。

### 下载构建产物

1. 打开 [Build Apple Silicon](https://github.com/zzzp192/yasuo/actions/workflows/build-macos-arm64.yml) 页面。
2. 进入最新一个绿色成功的构建。
3. 在页面底部的 **Artifacts** 区域下载 `育材堂电镜助手-apple-silicon-…`。
4. 解压下载的 artifact，再使用 DMG 或 ZIP 中的应用。

## 从源码运行

需要 Python 3.8 或更高版本：

```bash
python -m pip install -r requirements.txt
python main.py
```

## Apple Silicon 云端打包

工作流位于 `.github/workflows/build-macos-arm64.yml`，推送到 `main`、推送 `v*` 标签或手动运行工作流时会构建。完整过程包含测试、Python 编译检查、arm64 架构检查、DMG 挂载验证和 SHA-256 校验值生成。

## Project Structure

```text
main.py                         Application entry point
src/gui/main_window.py          PySide6 desktop interface
src/core/compressor.py          Image compression logic
src/core/file_handler.py        File discovery and path handling
packaging/macos/                Apple Silicon packaging files
tests/                          Automated smoke and contract tests
```
