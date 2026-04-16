import customtkinter as ctk
from tkinter import messagebox
import json
import os
import sys

# --- Theme ---
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# JSON file path — next to the .exe (frozen) or next to the .py (dev)
if getattr(sys, "frozen", False):
    SCRIPT_DIR = os.path.dirname(sys.executable)
else:
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_FILE = os.path.join(SCRIPT_DIR, "clipboard_data.json")


class MultiClipBoard(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("MultiClipBoard")
        self.geometry("500x720")
        self.minsize(400, 400)

        self.text_boxes: list[ctk.CTkTextbox] = []
        self.retain_var = ctk.BooleanVar(value=False)
        self.num_boxes_var = ctk.IntVar(value=5)

        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_toolbar()
        self._build_scroll_area()
        self._load_data()

    # ------------------------------------------------------------------ UI
    def _build_toolbar(self):
        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", padx=12, pady=(12, 4))

        ctk.CTkLabel(toolbar, text="Boxes:").pack(side="left", padx=(0, 4))

        # CTk doesn't have a spinbox — use an OptionMenu for clean look
        box_counts = [str(n) for n in range(5, 21)]
        self.box_menu = ctk.CTkOptionMenu(
            toolbar,
            values=box_counts,
            variable=ctk.StringVar(value=str(self.num_boxes_var.get())),
            command=self._on_box_count_changed,
            width=70,
        )
        self.box_menu.pack(side="left")

        ctk.CTkButton(
            toolbar, text="Purge All", width=90, fg_color="#c0392b",
            hover_color="#e74c3c", command=self._purge_all
        ).pack(side="left", padx=(12, 0))

        ctk.CTkCheckBox(
            toolbar, text="Retain on close", variable=self.retain_var
        ).pack(side="right")

    def _build_scroll_area(self):
        self.scroll_frame = ctk.CTkScrollableFrame(self)
        self.scroll_frame.pack(fill="both", expand=True, padx=12, pady=8)

    # --------------------------------------------------------- Box management
    def _rebuild_boxes(self, texts=None):
        """Destroy and recreate all text-box rows, preserving content."""
        # Capture current content if not supplied
        if texts is None:
            texts = [tb.get("1.0", "end-1c") for tb in self.text_boxes]

        # Clear scroll frame
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()
        self.text_boxes.clear()

        num = self.num_boxes_var.get()
        for i in range(num):
            row = ctk.CTkFrame(self.scroll_frame, fg_color="transparent")
            row.pack(fill="x", pady=(0, 8))

            # Header row: label + copy button
            header = ctk.CTkFrame(row, fg_color="transparent")
            header.pack(fill="x")

            ctk.CTkLabel(header, text=f"Slot {i + 1}", anchor="w").pack(
                side="left", padx=4
            )

            copy_btn = ctk.CTkButton(
                header, text="Copy", width=60,
                command=lambda idx=i: self._copy(idx)
            )
            copy_btn.pack(side="right", padx=4)

            clear_btn = ctk.CTkButton(
                header, text="Clear", width=60,
                fg_color="gray30", hover_color="gray40",
                command=lambda idx=i: self._clear_slot(idx)
            )
            clear_btn.pack(side="right")

            # Textbox
            tb = ctk.CTkTextbox(row, height=65, wrap="word")
            tb.pack(fill="x", padx=4, pady=(4, 0))

            # Restore content
            if i < len(texts) and texts[i]:
                tb.insert("1.0", texts[i])

            # Right-click paste
            tb.bind("<Button-3>", lambda e, t=tb: self._paste_into(t))

            self.text_boxes.append(tb)

    def _on_box_count_changed(self, value):
        self.num_boxes_var.set(int(value))
        self._rebuild_boxes()

    # ------------------------------------------------------------ Actions
    def _copy(self, idx):
        content = self.text_boxes[idx].get("1.0", "end-1c").strip()
        if content:
            self.clipboard_clear()
            self.clipboard_append(content)

    def _paste_into(self, textbox):
        try:
            text = self.clipboard_get()
            textbox.delete("1.0", "end")
            textbox.insert("1.0", text)
        except Exception:
            pass  # clipboard empty or invalid

    def _clear_slot(self, idx):
        self.text_boxes[idx].delete("1.0", "end")

    def _purge_all(self):
        for tb in self.text_boxes:
            tb.delete("1.0", "end")

    # --------------------------------------------------------- Persistence
    def _save_data(self):
        if self.retain_var.get():
            data = {
                "retain": True,
                "num_boxes": self.num_boxes_var.get(),
                "texts": [tb.get("1.0", "end-1c").strip() for tb in self.text_boxes],
            }
        else:
            data = {"retain": False, "num_boxes": self.num_boxes_var.get(), "texts": []}
        try:
            with open(JSON_FILE, "w") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save: {e}")

    def _load_data(self):
        if os.path.exists(JSON_FILE):
            try:
                with open(JSON_FILE, "r") as f:
                    data = json.load(f)
                self.retain_var.set(data.get("retain", False))
                num = max(5, min(20, data.get("num_boxes", 5)))
                self.num_boxes_var.set(num)
                self.box_menu.set(str(num))
                texts = data.get("texts", [])
                self._rebuild_boxes(texts=texts)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load data: {e}")
                self._rebuild_boxes()
        else:
            self._rebuild_boxes()

    def _on_close(self):
        self._save_data()
        self.destroy()


if __name__ == "__main__":
    app = MultiClipBoard()
    app.mainloop()
