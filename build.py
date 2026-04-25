#!/usr/bin/env python3
"""Build script for packaging md2pdf into a standalone executable."""

from __future__ import annotations

import os
import subprocess
import sys
import urllib.request
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
ASSETS_DIR = PROJECT_DIR / "assets"
BROWSERS_DIR = PROJECT_DIR / ".playwright-browsers"
MERMAID_URL = "https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"


def log(message: str) -> None:
    print(f"[build] {message}")


def download_mermaid() -> None:
    ASSETS_DIR.mkdir(exist_ok=True)
    mermaid_file = ASSETS_DIR / "mermaid.min.js"
    if mermaid_file.exists():
        log(f"mermaid.min.js 已存在: {mermaid_file}")
        return

    log(f"下载 mermaid.min.js 从 {MERMAID_URL}")
    try:
        with urllib.request.urlopen(MERMAID_URL, timeout=30) as response:
            content = response.read()
        mermaid_file.write_bytes(content)
        log(f"mermaid.min.js 下载完成: {mermaid_file}")
    except Exception as exc:
        log(f"下载失败: {exc}")
        log("将在运行时使用 CDN 回退")


def install_playwright_browser() -> None:
    BROWSERS_DIR.mkdir(exist_ok=True)
    log(f"安装 Playwright Chromium 到 {BROWSERS_DIR}")
    env = {**dict(os.environ), "PLAYWRIGHT_BROWSERS_PATH": str(BROWSERS_DIR)}
    subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], env=env, check=True)
    log("Chromium 安装完成")


def run_pyinstaller() -> None:
    log("运行 PyInstaller 打包")
    subprocess.run([sys.executable, "-m", "PyInstaller", "build.spec", "--clean"], check=True)
    log("打包完成，可执行文件位于 dist/md2pdf")


def main() -> int:
    log("开始构建 md2pdf 单体可执行文件")
    try:
        download_mermaid()
        install_playwright_browser()
        run_pyinstaller()
    except subprocess.CalledProcessError as exc:
        log(f"构建失败: {exc}")
        return 1
    except Exception as exc:
        log(f"构建失败: {exc}")
        return 1

    log("构建成功！")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
