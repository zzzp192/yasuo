# macOS Apple Silicon 安装说明

这个版本适用于采用 M 系列芯片的 Mac。应用未使用 Apple Developer 证书签名或公证，因此 macOS 首次启动时会显示安全提醒。

## 下载与校验

1. 打开仓库的 [Build Apple Silicon](https://github.com/zzzp192/yasuo/actions/workflows/build-macos-arm64.yml) 页面。
2. 进入最新一个成功的构建，在 **Artifacts** 区域下载 `育材堂电镜助手-apple-silicon-…`。
3. 解压 artifact，得到 DMG、ZIP 和相应的 `.sha256` 文件。
4. 在“终端”中进入解压目录并校验文件：

```bash
shasum -a 256 -c "育材堂电镜助手-apple-silicon.dmg.sha256"
shasum -a 256 -c "育材堂电镜助手-apple-silicon.zip.sha256"
```

终端显示 `OK` 后再继续安装。

## 使用 DMG 安装

1. 双击 `育材堂电镜助手-apple-silicon.dmg`。
2. 把“育材堂电镜助手”拖入 **Applications** 文件夹。
3. 打开 Finder 的“应用程序”，找到“育材堂电镜助手”。
4. 按住 Control 键点按应用图标，或使用鼠标右键，选择“打开”。
5. 在安全提示中再次选择“打开”。以后可正常双击启动。

如果直接双击时看到“无法验证开发者”，这是未签名版本的预期行为，并不表示应用不是 Apple Silicon 版本。

## Gatekeeper 仍然阻止启动时

先确认应用来自本仓库且 SHA-256 校验通过，然后在终端执行：

```bash
xattr -dr com.apple.quarantine "/Applications/育材堂电镜助手.app"
```

再次从“应用程序”启动。不要对来源不明的应用执行这条命令。

## 卸载

退出应用，然后把 `/Applications/育材堂电镜助手.app` 移到废纸篓即可。
