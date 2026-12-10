# --- Patch CustomTkinter Linux scroll bug ---
try:
    import customtkinter.windows.widgets.ctk_scrollable_frame as ctk_sf
    orig_check = ctk_sf.CTkScrollableFrame._check_if_valid_scroll

    def safe_check_if_valid_scroll(self, widget):
        if isinstance(widget, str):
            try:
                widget = self.nametowidget(widget)
            except Exception:
                return False
        if widget is None or not hasattr(widget, "master"):
            return False
        return orig_check(self, widget)

    ctk_sf.CTkScrollableFrame._check_if_valid_scroll = safe_check_if_valid_scroll
except Exception as e:
    pass
# --------------------------------------------
try:
    import customtkinter
except ImportError:
    raise SystemExit("CustomTkinter is missing. Install dependencies with: pip install -r requirements.txt")

from interfaces.desktop.main_window import CodeMindWindow

if __name__ == "__main__":
    app = CodeMindWindow()
    app.mainloop()
