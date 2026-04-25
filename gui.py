from __future__ import annotations

import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from md2pdf import convert_md_to_pdf, default_output_path, get_resource_path


class ModernStyle:
    """现代深色主题配色"""
    BG_PRIMARY = "#1e1e2e"
    BG_SECONDARY = "#2a2a3e"
    BG_HOVER = "#363650"
    FG_PRIMARY = "#e0e0e0"
    FG_SECONDARY = "#a0a0b0"
    ACCENT = "#3b82f6"
    ACCENT_HOVER = "#2563eb"
    SUCCESS = "#10b981"
    ERROR = "#ef4444"
    BORDER = "#404050"


class Md2PdfApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("📄 Markdown 转 PDF")
        self.root.geometry("820x580")
        self.root.minsize(720, 520)

        self.setup_icon()
        self.apply_theme()

        self.output_dir_var = tk.StringVar()
        self.status_var = tk.StringVar(value="请添加 Markdown 文件")
        self.progress_var = tk.IntVar(value=0)
        self.is_running = False
        self.files: list[str] = []

        self.build_ui()

    def setup_icon(self) -> None:
        """设置窗口图标"""
        try:
            icon_path = get_resource_path("assets", "icon.ico")
            if icon_path.exists():
                self.root.iconbitmap(str(icon_path))
        except Exception:
            pass

    def apply_theme(self) -> None:
        """应用深色主题"""
        self.root.configure(bg=ModernStyle.BG_PRIMARY)

        style = ttk.Style()
        style.theme_use("clam")

        style.configure(".", background=ModernStyle.BG_PRIMARY, foreground=ModernStyle.FG_PRIMARY)
        style.configure("TFrame", background=ModernStyle.BG_PRIMARY)
        style.configure("TLabel", background=ModernStyle.BG_PRIMARY, foreground=ModernStyle.FG_PRIMARY)
        style.configure("Title.TLabel", font=("Microsoft YaHei UI", 18, "bold"), foreground=ModernStyle.ACCENT)
        style.configure("Subtitle.TLabel", foreground=ModernStyle.FG_SECONDARY, font=("Microsoft YaHei UI", 9))

        style.configure(
            "TButton",
            background=ModernStyle.ACCENT,
            foreground="white",
            borderwidth=0,
            focuscolor="none",
            padding=(12, 8),
            font=("Microsoft YaHei UI", 9),
        )
        style.map("TButton", background=[("active", ModernStyle.ACCENT_HOVER)])

        style.configure(
            "Accent.TButton",
            background=ModernStyle.ACCENT,
            foreground="white",
            font=("Microsoft YaHei UI", 10, "bold"),
            padding=(16, 10),
        )
        style.map("Accent.TButton", background=[("active", ModernStyle.ACCENT_HOVER)])

        style.configure("TEntry", fieldbackground=ModernStyle.BG_SECONDARY, foreground=ModernStyle.FG_PRIMARY, borderwidth=1)
        style.configure("TProgressbar", background=ModernStyle.ACCENT, troughcolor=ModernStyle.BG_SECONDARY, borderwidth=0)

    def build_ui(self) -> None:
        main_frame = tk.Frame(self.root, bg=ModernStyle.BG_PRIMARY)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        header = tk.Frame(main_frame, bg=ModernStyle.BG_PRIMARY)
        header.pack(fill="x", pady=(0, 20))

        title = ttk.Label(header, text="Markdown 转 PDF", style="Title.TLabel")
        title.pack(anchor="w")

        subtitle = ttk.Label(header, text="支持批量转换 • 中文字体 • 代码高亮 • Mermaid 图表", style="Subtitle.TLabel")
        subtitle.pack(anchor="w", pady=(4, 0))

        toolbar_frame = tk.Frame(main_frame, bg=ModernStyle.BG_SECONDARY, relief="flat", bd=0)
        toolbar_frame.pack(fill="x", pady=(0, 12))

        toolbar = tk.Frame(toolbar_frame, bg=ModernStyle.BG_SECONDARY)
        toolbar.pack(fill="x", padx=12, pady=10)

        ttk.Button(toolbar, text="➕ 添加文件", command=self.add_files).pack(side="left", padx=(0, 8))
        ttk.Button(toolbar, text="📁 添加文件夹", command=self.add_folder).pack(side="left", padx=8)
        ttk.Button(toolbar, text="✖ 移除选中", command=self.remove_selected).pack(side="left", padx=8)
        ttk.Button(toolbar, text="🗑 清空列表", command=self.clear_list).pack(side="left", padx=8)

        self.count_label = ttk.Label(toolbar, text="共 0 个文件", style="Subtitle.TLabel")
        self.count_label.pack(side="right")

        list_container = tk.Frame(main_frame, bg=ModernStyle.BG_SECONDARY, relief="flat", bd=0)
        list_container.pack(fill="both", expand=True, pady=(0, 12))

        list_inner = tk.Frame(list_container, bg=ModernStyle.BG_SECONDARY)
        list_inner.pack(fill="both", expand=True, padx=1, pady=1)

        self.listbox = tk.Listbox(
            list_inner,
            selectmode="extended",
            activestyle="none",
            bg=ModernStyle.BG_SECONDARY,
            fg=ModernStyle.FG_PRIMARY,
            selectbackground=ModernStyle.ACCENT,
            selectforeground="white",
            highlightthickness=0,
            borderwidth=0,
            font=("Consolas", 9),
        )
        self.listbox.pack(side="left", fill="both", expand=True, padx=12, pady=12)

        scrollbar = tk.Scrollbar(list_inner, orient="vertical", command=self.listbox.yview, bg=ModernStyle.BG_SECONDARY)
        scrollbar.pack(side="right", fill="y", padx=(0, 8), pady=12)
        self.listbox.config(yscrollcommand=scrollbar.set)

        output_frame = tk.Frame(main_frame, bg=ModernStyle.BG_PRIMARY)
        output_frame.pack(fill="x", pady=(0, 12))

        output_label = ttk.Label(output_frame, text="输出目录")
        output_label.pack(side="left", padx=(0, 10))

        output_entry = ttk.Entry(output_frame, textvariable=self.output_dir_var)
        output_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

        ttk.Button(output_frame, text="选择", command=self.choose_output_dir).pack(side="left")

        tips = ttk.Label(
            main_frame,
            text="💡 留空输出目录时，PDF 将保存到各自源文件所在目录",
            style="Subtitle.TLabel",
        )
        tips.pack(fill="x", pady=(0, 12))

        progress_frame = tk.Frame(main_frame, bg=ModernStyle.BG_PRIMARY)
        progress_frame.pack(fill="x", pady=(0, 8))

        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, maximum=100, length=400)
        self.progress_bar.pack(fill="x")

        self.status_label = ttk.Label(main_frame, textvariable=self.status_var, style="Subtitle.TLabel")
        self.status_label.pack(fill="x", pady=(0, 16))

        self.convert_button = ttk.Button(main_frame, text="🚀 开始转换", command=self.start_conversion, style="Accent.TButton")
        self.convert_button.pack(fill="x")

    def update_count(self) -> None:
        self.count_label.config(text=f"共 {len(self.files)} 个文件")

    def add_paths(self, paths: list[str]) -> None:
        added = 0
        for path in paths:
            normalized = str(Path(path).resolve())
            if normalized not in self.files:
                self.files.append(normalized)
                self.listbox.insert("end", normalized)
                added += 1
        if added:
            self.status_var.set(f"✓ 已添加 {added} 个文件")
        self.update_count()

    def add_files(self) -> None:
        paths = filedialog.askopenfilenames(
            title="选择 Markdown 文件",
            filetypes=[("Markdown", "*.md *.markdown"), ("All Files", "*.*")],
        )
        if paths:
            self.add_paths(list(paths))

    def add_folder(self) -> None:
        folder = filedialog.askdirectory(title="选择包含 Markdown 文件的文件夹")
        if not folder:
            return
        found: list[str] = []
        for pattern in ("*.md", "*.markdown"):
            found.extend(str(p) for p in Path(folder).rglob(pattern))
        if not found:
            messagebox.showinfo("无文件", "该文件夹中未找到 Markdown 文件。")
            return
        self.add_paths(found)

    def remove_selected(self) -> None:
        selected = list(self.listbox.curselection())
        for index in reversed(selected):
            self.listbox.delete(index)
            self.files.pop(index)
        self.update_count()
        if not self.files:
            self.status_var.set("列表已清空")

    def clear_list(self) -> None:
        self.listbox.delete(0, "end")
        self.files.clear()
        self.update_count()
        self.status_var.set("列表已清空")

    def choose_output_dir(self) -> None:
        folder = filedialog.askdirectory(title="选择输出目录")
        if folder:
            self.output_dir_var.set(folder)

    def update_progress(self, percent: int, message: str) -> None:
        self.root.after(0, lambda: self.progress_var.set(percent))
        self.root.after(0, lambda: self.status_var.set(message))

    def set_running(self, running: bool) -> None:
        self.is_running = running
        state = "disabled" if running else "normal"
        self.root.after(0, lambda: self.convert_button.config(state=state))

    def start_conversion(self) -> None:
        if self.is_running:
            return

        if not self.files:
            messagebox.showerror("缺少文件", "请先添加要转换的 Markdown 文件。")
            return

        output_dir = self.output_dir_var.get().strip()
        self.progress_var.set(0)
        self.status_var.set("⏳ 准备开始转换...")
        self.set_running(True)

        thread = threading.Thread(
            target=self.run_batch,
            args=(list(self.files), output_dir),
            daemon=True,
        )
        thread.start()

    def run_batch(self, files: list[str], output_dir: str) -> None:
        total = len(files)
        succeeded = 0
        failed: list[tuple[str, str]] = []

        for index, file_path in enumerate(files, 1):
            source = Path(file_path)
            if output_dir:
                target = Path(output_dir) / source.with_suffix(".pdf").name
            else:
                target = default_output_path(source)

            base_message = f"[{index}/{total}] {source.name}"
            self.root.after(0, lambda m=base_message: self.status_var.set(m))

            def per_file_progress(percent: int, message: str, idx=index) -> None:
                overall = int(((idx - 1) + percent / 100) / total * 100)
                self.root.after(0, lambda: self.progress_var.set(overall))
                self.root.after(0, lambda: self.status_var.set(f"[{idx}/{total}] {message}"))

            try:
                convert_md_to_pdf(source, target, progress_callback=per_file_progress)
                succeeded += 1
            except Exception as exc:
                failed.append((source.name, str(exc)))

        self.root.after(0, lambda: self.progress_var.set(100))
        self.set_running(False)

        if failed:
            details = "\n".join(f"• {name}: {msg}" for name, msg in failed[:5])
            if len(failed) > 5:
                details += f"\n... 还有 {len(failed) - 5} 个失败"
            self.root.after(
                0,
                lambda: messagebox.showwarning(
                    "部分转换失败",
                    f"成功 {succeeded}/{total}，失败 {len(failed)} 个：\n\n{details}",
                ),
            )
            self.root.after(0, lambda: self.status_var.set(f"⚠ 完成：成功 {succeeded}，失败 {len(failed)}"))
        else:
            self.root.after(
                0,
                lambda: messagebox.showinfo("转换完成", f"✓ 成功转换 {succeeded} 个文件"),
            )
            self.root.after(0, lambda: self.status_var.set(f"✓ 全部转换完成：{succeeded}/{total}"))


def start_gui() -> None:
    root = tk.Tk()
    Md2PdfApp(root)
    root.mainloop()


if __name__ == "__main__":
    start_gui()
