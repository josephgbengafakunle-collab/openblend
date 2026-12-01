#!/usr/bin/env python3
# Copyright (c) 2026 OpenBlend contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""OpenBlend desktop app - a real window, no browser and no console."""

from __future__ import annotations

import os
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import ttk

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from providers.base import FrameRequest  # noqa: E402
from providers.registry import get_provider  # noqa: E402

OUTPUT_DIR = ROOT / "output" / "desktop"
ICON_PNG = ROOT / "assets" / "openblend_icon.png"


class OpenBlendApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self.images: list[tk.PhotoImage] = []
        self.generating = False

        root.title("OpenBlend")
        root.geometry("820x680")
        root.minsize(640, 520)
        root.configure(bg="#0d1117")
        if ICON_PNG.is_file():
            icon = tk.PhotoImage(file=str(ICON_PNG))
            root.iconphoto(True, icon)
            self.images.append(icon)

        self._build_style()
        self._build_ui()

    def _build_style(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background="#0d1117")
        style.configure("TLabel", background="#0d1117", foreground="#e6edf3")
        style.configure("TCheckbutton", background="#0d1117", foreground="#e6edf3")
        style.configure("TEntry", fieldbackground="#151a22", foreground="#e6edf3")
        style.configure("TCombobox", fieldbackground="#151a22", foreground="#e6edf3")
        style.configure(
            "Accent.TButton",
            background="#ff7a18",
            foreground="#0d1117",
            font=("Segoe UI", 10, "bold"),
        )

    def _build_ui(self) -> None:
        main = ttk.Frame(self.root, padding=16)
        main.pack(fill="both", expand=True)

        header = ttk.Frame(main)
        header.pack(fill="x", pady=(0, 12))
        if ICON_PNG.is_file():
            header_icon = tk.PhotoImage(file=str(ICON_PNG))
            header_icon = header_icon.subsample(4, 4)
            tk.Label(header, image=header_icon, bg="#0d1117").pack(side="left", padx=(0, 12))
            self.images.append(header_icon)
        title = tk.Label(
            header,
            text="OpenBlend",
            bg="#0d1117",
            fg="#ff7a18",
            font=("Segoe UI", 20, "bold"),
        )
        title.pack(side="left")
        tk.Label(
            header,
            text="Lightweight frame generation",
            bg="#0d1117",
            fg="#9aa4b2",
            font=("Segoe UI", 10),
        ).pack(side="left", padx=(12, 0), pady=(8, 0))

        controls = ttk.Frame(main)
        controls.pack(fill="x")

        self.lite = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            controls,
            text="Lite mode - 480p, offline, low-end friendly",
            variable=self.lite,
            command=self._apply_lite,
        ).pack(anchor="w", pady=(0, 8))

        ttk.Label(controls, text="Prompt").pack(anchor="w")
        self.prompt = tk.StringVar(value="a spinning cube")
        ttk.Entry(controls, textvariable=self.prompt).pack(fill="x", pady=(2, 8))

        row = ttk.Frame(controls)
        row.pack(fill="x")
        self.frame_start = tk.IntVar(value=1)
        self.frame_end = tk.IntVar(value=8)
        self.width = tk.IntVar(value=480)
        self.height = tk.IntVar(value=270)
        for label, variable in (
            ("Start", self.frame_start),
            ("End", self.frame_end),
            ("Width", self.width),
            ("Height", self.height),
        ):
            cell = ttk.Frame(row)
            cell.pack(side="left", expand=True, fill="x", padx=(0, 8))
            ttk.Label(cell, text=label).pack(anchor="w")
            ttk.Entry(cell, textvariable=variable).pack(fill="x", pady=(2, 0))

        provider_row = ttk.Frame(controls)
        provider_row.pack(fill="x", pady=(8, 0))
        ttk.Label(provider_row, text="Provider").pack(side="left")
        self.provider = tk.StringVar(value="mock")
        self.provider_box = ttk.Combobox(
            provider_row,
            textvariable=self.provider,
            values=["mock", "interpolate", "http"],
            state="disabled",
            width=16,
        )
        self.provider_box.pack(side="left", padx=(8, 0))

        ttk.Label(controls, text="Keyframe folder (for interpolation)").pack(anchor="w", pady=(8, 0))
        self.keyframes = tk.StringVar(value="")
        self.keyframe_entry = ttk.Entry(controls, textvariable=self.keyframes, state="disabled")
        self.keyframe_entry.pack(fill="x", pady=(2, 0))

        buttons = ttk.Frame(controls)
        buttons.pack(fill="x", pady=(14, 6))
        self.generate_button = ttk.Button(
            buttons, text="Generate frames", style="Accent.TButton", command=self._start
        )
        self.generate_button.pack(side="left")
        ttk.Button(buttons, text="Open output folder", command=self._open_folder).pack(
            side="left", padx=(8, 0)
        )

        self.status = tk.StringVar(value="Ready. Lite mode is on.")
        tk.Label(main, textvariable=self.status, bg="#0d1117", fg="#9aa4b2").pack(anchor="w")

        gallery_frame = ttk.Frame(main)
        gallery_frame.pack(fill="both", expand=True, pady=(10, 0))
        self.canvas = tk.Canvas(gallery_frame, bg="#0d1117", highlightthickness=0)
        scrollbar = ttk.Scrollbar(
            gallery_frame, orient="vertical", command=self.canvas.yview
        )
        self.gallery = ttk.Frame(self.canvas)
        self.gallery.bind(
            "<Configure>", lambda event: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        self.canvas.create_window((0, 0), window=self.gallery, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def _apply_lite(self) -> None:
        lite = self.lite.get()
        state = "disabled" if lite else "normal"
        self.width.set(480 if lite else 1280)
        self.height.set(270 if lite else 720)
        self.provider.set("mock" if lite else "interpolate")
        self.provider_box.configure(state=state)
        self.keyframe_entry.configure(state=state)
        self.status.set("Lite mode on" if lite else "Lite mode off - full controls enabled")

    def _start(self) -> None:
        if self.generating:
            return
        start, end = self.frame_start.get(), self.frame_end.get()
        if end < start:
            self.status.set("End frame must be >= start frame")
            return
        if self.provider.get() == "interpolate" and not self.keyframes.get().strip():
            self.status.set("Interpolation needs a keyframe folder")
            return

        self.generating = True
        self.generate_button.configure(state="disabled")
        self.status.set("Generating frames...")
        args = (
            self.prompt.get(),
            start,
            end,
            self.width.get(),
            self.height.get(),
            self.provider.get(),
            self.keyframes.get().strip() or None,
        )
        threading.Thread(target=self._work, args=args, daemon=True).start()
        self.root.after(120, self._poll)

    def _work(self, prompt, start, end, width, height, provider_name, keyframes) -> None:
        try:
            provider = get_provider(provider_name)
            paths: list[str] = []
            for frame in range(start, end + 1):
                result = provider.generate(
                    FrameRequest(prompt, frame, width, height, None, keyframes),
                    str(OUTPUT_DIR),
                )
                paths.append(result.path)
                self.queue.put(("progress", f"Generated frame {frame} of {end}"))
            self.queue.put(("done", paths))
        except Exception as exc:
            self.queue.put(("error", f"{type(exc).__name__}: {exc}"))

    def _poll(self) -> None:
        try:
            while True:
                kind, value = self.queue.get_nowait()
                if kind == "progress":
                    self.status.set(str(value))
                elif kind == "error":
                    self.status.set(str(value))
                    self.generating = False
                    self.generate_button.configure(state="normal")
                elif kind == "done":
                    self.status.set(f"Done - {len(value)} frames in {OUTPUT_DIR}")
                    self._show_gallery(list(value))
                    self.generating = False
                    self.generate_button.configure(state="normal")
        except queue.Empty:
            pass
        if self.generating:
            self.root.after(120, self._poll)

    def _show_gallery(self, paths: list[str]) -> None:
        for child in list(self.gallery.winfo_children()):
            child.destroy()
        self.images.clear()
        for column, path in enumerate(paths):
            try:
                image = tk.PhotoImage(file=path)
                factor = max(1, image.width() // 260, image.height() // 160)
                if factor > 1:
                    image = image.subsample(factor, factor)
                self.images.append(image)
                cell = ttk.Frame(self.gallery, padding=6)
                cell.grid(row=0, column=column, padx=4, pady=4)
                tk.Label(cell, image=image, bg="#151a22").pack()
                tk.Label(
                    cell, text=Path(path).name, bg="#0d1117", fg="#9aa4b2", font=("Segoe UI", 8)
                ).pack()
            except tk.TclError:
                continue

    @staticmethod
    def _open_folder() -> None:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(str(OUTPUT_DIR))  # type: ignore[attr-defined]
        else:
            tk.messagebox.showinfo("OpenBlend", str(OUTPUT_DIR))


def main() -> None:
    root = tk.Tk()
    OpenBlendApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
