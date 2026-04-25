#!/usr/bin/env python3
"""Markdown to PDF Converter."""

from __future__ import annotations

import argparse
import html
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Callable

import markdown
from playwright.sync_api import sync_playwright
from pygments.formatters import HtmlFormatter

ProgressCallback = Callable[[int, str], None]

MERMAID_CDN_URL = "https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <base href="{base_href}">
    <style>
        :root {{
            color-scheme: light;
        }}
        * {{
            box-sizing: border-box;
        }}
        body {{
            margin: 0;
            background: #ffffff;
            color: #24292f;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif, "Apple Color Emoji", "Segoe UI Emoji", "Microsoft YaHei", "PingFang SC", "Hiragino Sans GB", "SimHei";
            line-height: 1.65;
        }}
        .page {{
            width: 100%;
            max-width: 980px;
            margin: 0 auto;
            padding: 32px 40px;
        }}
        h1, h2, h3, h4, h5, h6 {{
            margin: 1.5em 0 0.6em;
            line-height: 1.25;
            font-weight: 600;
        }}
        h1 {{
            padding-bottom: 0.3em;
            border-bottom: 1px solid #d0d7de;
            font-size: 2em;
        }}
        h2 {{
            padding-bottom: 0.3em;
            border-bottom: 1px solid #d0d7de;
            font-size: 1.5em;
        }}
        p, ul, ol, blockquote, table {{
            margin: 0 0 16px;
        }}
        ul, ol {{
            padding-left: 2em;
        }}
        a {{
            color: #0969da;
            text-decoration: none;
        }}
        blockquote {{
            margin-left: 0;
            padding: 0 1em;
            color: #57606a;
            border-left: 0.25em solid #d0d7de;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            display: table;
        }}
        th, td {{
            padding: 6px 13px;
            border: 1px solid #d0d7de;
        }}
        th {{
            background: #f6f8fa;
            font-weight: 600;
        }}
        img {{
            max-width: 100%;
        }}
        hr {{
            height: 0.25em;
            padding: 0;
            margin: 24px 0;
            background-color: #d0d7de;
            border: 0;
        }}
        code {{
            padding: 0.2em 0.4em;
            margin: 0;
            font-size: 85%;
            white-space: break-spaces;
            background-color: rgba(175, 184, 193, 0.2);
            border-radius: 6px;
            font-family: "Cascadia Code", "JetBrains Mono", "SFMono-Regular", Consolas, monospace;
        }}
        pre {{
            margin: 0 0 16px;
            overflow: auto;
        }}
        pre code {{
            display: block;
            padding: 16px;
            white-space: pre;
            background: transparent;
        }}
        .mermaid {{
            margin: 24px 0;
            text-align: center;
        }}
        .mermaid svg {{
            max-width: 100%;
            height: auto;
        }}
        {pygments_css}
        @page {{
            size: A4;
            margin: 18mm 15mm;
        }}
        @media print {{
            body {{
                background: #ffffff;
            }}
            .page {{
                max-width: none;
                padding: 0;
            }}
        }}
    </style>
    <script src="{mermaid_script}"></script>
</head>
<body>
    <main class="page">
        {content}
    </main>
    <script>
        (async () => {{
            const markDone = (status, message) => {{
                document.body.dataset.renderStatus = status;
                document.body.dataset.renderMessage = message || "";
                document.body.dataset.renderComplete = "1";
            }};

            try {{
                const mermaidNodes = document.querySelectorAll(".mermaid");
                if (mermaidNodes.length > 0) {{
                    if (!window.mermaid) {{
                        throw new Error("Mermaid script failed to load.");
                    }}
                    mermaid.initialize({{
                        startOnLoad: false,
                        theme: "default",
                        securityLevel: "loose"
                    }});
                    await mermaid.run({{ querySelector: ".mermaid" }});
                }}
                markDone("ok", "");
            }} catch (error) {{
                markDone("error", error && error.message ? error.message : String(error));
            }}
        }})();
    </script>
</body>
</html>
"""


class ConversionError(RuntimeError):
    pass


def get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS"))
    return Path(__file__).resolve().parent


def get_resource_path(*parts: str) -> Path:
    return get_base_dir().joinpath(*parts)


def configure_playwright_env() -> None:
    bundled_dir = get_resource_path("playwright-browsers")
    local_dir = Path(__file__).resolve().parent / ".playwright-browsers"

    if bundled_dir.exists():
        os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(bundled_dir)
    elif local_dir.exists():
        os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(local_dir)


def to_dir_uri(path: Path) -> str:
    uri = path.resolve().as_uri()
    return uri if uri.endswith("/") else f"{uri}/"


def default_output_path(markdown_path: str | Path) -> Path:
    return Path(markdown_path).resolve().with_suffix(".pdf")


def report_progress(callback: ProgressCallback | None, percent: int, message: str) -> None:
    if callback is not None:
        callback(percent, message)


def preprocess_markdown(content: str) -> tuple[str, list[str]]:
    mermaid_blocks: list[str] = []

    def replace_block(match: re.Match[str]) -> str:
        mermaid_blocks.append(match.group(1).strip("\n"))
        return f"\n@@MERMAID_BLOCK_{len(mermaid_blocks) - 1}@@\n"

    processed = re.sub(r"```mermaid\s*\n(.*?)```", replace_block, content, flags=re.IGNORECASE | re.DOTALL)
    return processed, mermaid_blocks


def render_markdown(content: str) -> str:
    processed, mermaid_blocks = preprocess_markdown(content)
    html_content = markdown.markdown(
        processed,
        extensions=["fenced_code", "tables", "codehilite"],
        extension_configs={
            "codehilite": {
                "guess_lang": False,
                "use_pygments": True,
                "css_class": "codehilite",
            }
        },
        output_format="html5",
    )

    for index, mermaid_code in enumerate(mermaid_blocks):
        placeholder = f"<p>@@MERMAID_BLOCK_{index}@@</p>"
        mermaid_html = f'<div class="mermaid">{html.escape(mermaid_code)}</div>'
        html_content = html_content.replace(placeholder, mermaid_html)

    return html_content


def resolve_mermaid_script() -> str:
    local_script = get_resource_path("assets", "mermaid.min.js")
    if local_script.exists():
        return local_script.resolve().as_uri()
    return MERMAID_CDN_URL


def build_html_document(markdown_path: Path, content: str) -> str:
    pygments_css = HtmlFormatter(style="default").get_style_defs(".codehilite")
    return HTML_TEMPLATE.format(
        title=markdown_path.stem,
        base_href=to_dir_uri(markdown_path.resolve().parent),
        pygments_css=pygments_css,
        mermaid_script=resolve_mermaid_script(),
        content=content,
    )


def convert_md_to_pdf(markdown_path: str | Path, pdf_path: str | Path, progress_callback: ProgressCallback | None = None) -> Path:
    source = Path(markdown_path).resolve()
    target = Path(pdf_path).resolve()

    if not source.exists():
        raise FileNotFoundError(f"Markdown 文件不存在: {source}")

    target.parent.mkdir(parents=True, exist_ok=True)
    configure_playwright_env()

    report_progress(progress_callback, 10, "读取 Markdown 文件")
    markdown_text = source.read_text(encoding="utf-8")

    report_progress(progress_callback, 30, "渲染 Markdown 为 HTML")
    html_content = render_markdown(markdown_text)
    html_document = build_html_document(source, html_content)

    report_progress(progress_callback, 50, "启动 Chromium")
    with tempfile.TemporaryDirectory(prefix="md2pdf-") as temp_dir:
        temp_html = Path(temp_dir) / "preview.html"
        temp_html.write_text(html_document, encoding="utf-8")

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1)

            report_progress(progress_callback, 70, "加载页面并渲染图表")
            page.goto(temp_html.as_uri(), wait_until="networkidle")
            page.wait_for_function("document.body.dataset.renderComplete === '1'")
            page.evaluate("document.fonts.ready")

            render_status = page.get_attribute("body", "data-render-status") or "ok"
            render_message = page.get_attribute("body", "data-render-message") or ""
            if render_status != "ok":
                browser.close()
                raise ConversionError(render_message or "页面渲染失败")

            report_progress(progress_callback, 90, "导出 PDF")
            page.pdf(
                path=str(target),
                format="A4",
                print_background=True,
                prefer_css_page_size=True,
            )
            browser.close()

    report_progress(progress_callback, 100, f"转换完成: {target}")
    return target


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="将 Markdown 文档转换为 PDF，支持批量转换")
    parser.add_argument("inputs", nargs="*", help="输入 Markdown 文件路径（支持多个）")
    parser.add_argument("-o", "--output", help="输出目录或单个 PDF 文件路径")
    return parser


def run_cli(input_paths: list[str], output_arg: str | None) -> int:
    if not input_paths:
        print("错误：未指定输入文件", file=sys.stderr)
        return 1

    sources = [Path(p).resolve() for p in input_paths]

    for source in sources:
        if not source.exists():
            print(f"错误：文件不存在 {source}", file=sys.stderr)
            return 1

    if len(sources) == 1 and output_arg and not Path(output_arg).is_dir():
        target = Path(output_arg).resolve()
    else:
        output_dir = Path(output_arg).resolve() if output_arg else sources[0].parent
        output_dir.mkdir(parents=True, exist_ok=True)

    def print_progress(_: int, message: str) -> None:
        print(message)

    failed = 0
    for idx, source in enumerate(sources, 1):
        if len(sources) > 1:
            if output_arg and Path(output_arg).is_dir():
                target = Path(output_arg) / source.with_suffix(".pdf").name
            else:
                target = default_output_path(source)
            print(f"\n[{idx}/{len(sources)}] {source.name}")
        else:
            if output_arg and not Path(output_arg).is_dir():
                target = Path(output_arg).resolve()
            else:
                target = default_output_path(source)

        try:
            convert_md_to_pdf(source, target, progress_callback=print_progress)
        except Exception as exc:
            print(f"转换失败: {exc}", file=sys.stderr)
            failed += 1

    if len(sources) > 1:
        print(f"\n批量转换完成：成功 {len(sources) - failed}/{len(sources)}")

    return 1 if failed > 0 else 0


def main() -> int:
    parser = build_arg_parser()
    args = parser.parse_args()

    if args.inputs:
        return run_cli(args.inputs, args.output)

    from gui import start_gui

    start_gui()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
