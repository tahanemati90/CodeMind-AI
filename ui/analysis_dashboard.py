from __future__ import annotations

import queue
import threading

import customtkinter as ctk

from codemind.engine import AnalysisEngine
from models.finding import Finding
from services.core_analysis_service import CoreAnalysisService
from ui.theme import COLORS


class AnalysisDashboard(ctk.CTkToplevel):
    """Dashboard for static Python analysis."""

    FILTERS = ("All", "Critical", "Errors", "Warnings", "Info")
    SEVERITY_COLORS = {
        "critical": COLORS["danger"],
        "error": COLORS["danger"],
        "warning": COLORS["warning"],
        "info": COLORS["cyan"],
    }

    SAMPLE_SNIPPET = """def calculate_average(items):
    total = 0
    for val in items:
        total += val
    # Potential divide by zero and missing return check
    if len(items) > 0:
        return total / len(items)
    """

    def __init__(self, master, project):
        super().__init__(master)
        self.project = project
        self.service = CoreAnalysisService()
        self.runtime_engine = AnalysisEngine()
        self.is_executing = False
        self.result_queue: queue.Queue = queue.Queue()
        self.findings: list[Finding] = []
        self.is_running = False

        self.title(f"CodeMind AI - Code Analysis [{self.project.name}]")
        self.geometry("1100x720")
        self.minsize(960, 620)
        self.configure(fg_color=COLORS["bg"])

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        self._build_ui()
        self.after(100, self._poll_worker)

    def _build_ui(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 10))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header, text="Code Analysis Studio", text_color=COLORS["text"],
            font=("Segoe UI", 24, "bold")
        ).grid(row=0, column=0, sticky="w")

        btn_frame = ctk.CTkFrame(header, fg_color="transparent")
        btn_frame.grid(row=0, column=1, sticky="e")

        self.clear_button = ctk.CTkButton(
            btn_frame, text="Clear Results", height=36, width=110,
            fg_color="#4a4a4a", hover_color="#5e5e5e",
            command=self.clear_results
        )
        self.clear_button.pack(side="left")

        ctk.CTkLabel(
            self, text=f"Project: {self.project.name}  •  {self.project.root_path}",
            text_color=COLORS["muted"], font=("Segoe UI", 11),
            anchor="w"
        ).grid(row=1, column=0, sticky="ew", padx=26, pady=(0, 8))

        notice = ctk.CTkFrame(self, fg_color="#302817", corner_radius=8)
        notice.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 12))
        ctk.CTkLabel(
            notice,
            text="STATIC ANALYSIS  •  Instant AST analysis without running untrusted code.",
            text_color="#f6c66b", font=("Segoe UI", 11, "bold"), anchor="w"
        ).pack(fill="x", padx=14, pady=8)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=3, column=0, sticky="nsew", padx=24, pady=(0, 20))
        body.grid_columnconfigure(0, weight=3)
        body.grid_columnconfigure(1, weight=2)
        body.grid_rowconfigure(1, weight=1)

        # کارت‌های آمار
        stats = ctk.CTkFrame(body, fg_color="transparent")
        stats.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        for col in range(4):
            stats.grid_columnconfigure(col, weight=1)
        self.stat_labels = {}
        for col, (key, label) in enumerate((("critical", "Critical"), ("error", "Errors"),
                                             ("warning", "Warnings"), ("info", "Info"))):
            card = ctk.CTkFrame(stats, fg_color=COLORS["surface"], corner_radius=10)
            card.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 7, 7))
            ctk.CTkLabel(
                card, text=label, text_color=COLORS["muted"],
                font=("Segoe UI", 11)
            ).pack(anchor="w", padx=13, pady=(8, 2))
            value = ctk.CTkLabel(
                card, text="0", text_color=COLORS["text"],
                font=("Segoe UI", 20, "bold")
            )
            value.pack(anchor="w", padx=13, pady=(0, 8))
            self.stat_labels[key] = value

        # بخش اصلی سمت چپ (تب‌ویو: اسکن پروژه یا اسنیپت مستقیم)
        self.tabs = ctk.CTkTabview(
            body, fg_color=COLORS["surface"],
            segmented_button_selected_color=COLORS["emerald"],
            segmented_button_selected_hover_color=COLORS["emerald_hover"],
            corner_radius=12
        )
        self.tabs.grid(row=1, column=0, sticky="nsew", padx=(0, 8))

        tab_playground = self.tabs.add("Code Playground (Instant)")
        tab_project = self.tabs.add("Project Scan (Folder)")

        self._build_playground_tab(tab_playground)
        self._build_project_tab(tab_project)

        # بخش سمت راست (جزئیات یافته)
        right = ctk.CTkFrame(body, fg_color=COLORS["surface"], corner_radius=12)
        right.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        right.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            right, text="Finding Details", text_color=COLORS["text"],
            font=("Segoe UI", 16, "bold")
        ).pack(anchor="w", padx=16, pady=(16, 10))

        self.detail_title = ctk.CTkLabel(
            right, text="Select a finding", text_color=COLORS["muted"],
            font=("Segoe UI", 13, "bold"), wraplength=320,
            justify="left", anchor="w"
        )
        self.detail_title.pack(fill="x", padx=16, pady=(4, 6))

        self.detail_meta = ctk.CTkLabel(
            right, text="", text_color=COLORS["cyan"],
            font=("Segoe UI", 11), anchor="w"
        )
        self.detail_meta.pack(fill="x", padx=16, pady=4)

        ctk.CTkLabel(
            right, text="Suggestion & Auto-fix Hint", text_color=COLORS["muted"],
            font=("Segoe UI", 11, "bold")
        ).pack(anchor="w", padx=16, pady=(16, 4))

        self.detail_suggestion = ctk.CTkLabel(
            right, text="Choose an item from the findings list.",
            text_color=COLORS["text"], font=("Segoe UI", 12), wraplength=320,
            justify="left", anchor="nw"
        )
        self.detail_suggestion.pack(fill="x", padx=16, pady=4)

        self.status_label = ctk.CTkLabel(
            right, text="Status: Ready", text_color=COLORS["muted"],
            font=("Segoe UI", 11), anchor="w"
        )
        self.status_label.pack(side="bottom", fill="x", padx=16, pady=16)

    def _build_playground_tab(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=3)
        tab.grid_rowconfigure(2, weight=1)
        tab.grid_rowconfigure(3, weight=2)

        # تولبار بالای ادیتور
        toolbar = ctk.CTkFrame(tab, fg_color="transparent")
        toolbar.grid(row=0, column=0, sticky="ew", padx=8, pady=(4, 6))

        ctk.CTkLabel(
            toolbar, text="Paste or type Python code here:",
            text_color=COLORS["muted"], font=("Segoe UI", 11)
        ).pack(side="left")

        self.btn_run_code = ctk.CTkButton(
            toolbar, text="▶ Run Code", height=32, width=110,
            fg_color="#167a50", hover_color="#126640",
            command=self.run_snippet_execution
        )
        self.btn_run_code.pack(side="right", padx=(6, 0))

        self.btn_analyze_snippet = ctk.CTkButton(
            toolbar, text="⚡ Analyze Snippet", height=32, width=130,
            fg_color=COLORS["emerald"], hover_color=COLORS["emerald_hover"],
            command=self.run_snippet_analysis
        )
        self.btn_analyze_snippet.pack(side="right", padx=(6, 0))

        btn_sample = ctk.CTkButton(
            toolbar, text="Load Sample", height=32, width=95,
            fg_color="#3a3a3a", hover_color="#4d4d4d",
            command=self._load_sample_snippet
        )
        btn_sample.pack(side="right")

        # کادر ادیتور کد
        self.code_editor = ctk.CTkTextbox(
            tab, font=("Consolas", 12),
            fg_color=COLORS["bg"],
            text_color="#e0e0e0",
            wrap="none", corner_radius=8
        )
        self.code_editor.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 4))
        self.code_editor.insert("1.0", self.SAMPLE_SNIPPET)

        # لیست نتایج و هشدارهای تحلیلی
        self.snippet_findings_frame = ctk.CTkScrollableFrame(
            tab, fg_color="transparent", height=90
        )
        self.snippet_findings_frame.grid(row=2, column=0, sticky="nsew", padx=8, pady=(2, 4))

        # پنل خروجی ترمینال / خطاهای ران‌تایم
        output_frame = ctk.CTkFrame(tab, fg_color=COLORS["surface"], corner_radius=8)
        output_frame.grid(row=3, column=0, sticky="nsew", padx=8, pady=(2, 6))

        ctk.CTkLabel(
            output_frame,
            text="💻 Program Terminal & Runtime Output:",
            text_color=COLORS["cyan"],
            font=("Segoe UI", 11, "bold")
        ).pack(anchor="w", padx=10, pady=(4, 2))

        self.runtime_output = ctk.CTkTextbox(
            output_frame,
            font=("Consolas", 11),
            fg_color=COLORS["bg"],
            text_color="#00e5a0",
            wrap="word"
        )
        self.runtime_output.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.runtime_output.insert("1.0", "--- Output will appear here upon Run Code ---")
        self.runtime_output.configure(state="disabled")

    def _build_project_tab(self, tab):
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(2, weight=1)

        bar = ctk.CTkFrame(tab, fg_color="transparent")
        bar.grid(row=0, column=0, sticky="ew", padx=8, pady=(4, 8))

        self.run_button = ctk.CTkButton(
            bar, text="Scan Project Files", height=32, width=130,
            fg_color=COLORS["emerald"], hover_color=COLORS["emerald_hover"],
            command=self.run_analysis
        )
        self.run_button.pack(side="left", padx=(0, 8))

        self.filter_menu = ctk.CTkOptionMenu(
            bar, values=list(self.FILTERS), width=115, height=30,
            fg_color=COLORS["surface_alt"], button_color=COLORS["emerald"],
            command=self._render_findings
        )
        self.filter_menu.set("All")
        self.filter_menu.pack(side="right")

        self.progress = ctk.CTkProgressBar(tab, progress_color=COLORS["emerald"])
        self.progress.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 6))
        self.progress.set(0)

        self.finding_list = ctk.CTkScrollableFrame(tab, fg_color="transparent")
        self.finding_list.grid(row=2, column=0, sticky="nsew", padx=8, pady=(0, 4))
        self.empty_label = ctk.CTkLabel(
            self.finding_list,
            text="No analysis results yet.\nSelect Scan Project Files to analyze.",
            text_color=COLORS["muted"], font=("Segoe UI", 13)
        )
        self.empty_label.pack(expand=True, pady=45)

    def _load_sample_snippet(self):
        self.code_editor.delete("1.0", "end")
        self.code_editor.insert("1.0", self.SAMPLE_SNIPPET)


    def run_snippet_execution(self):
        """Execute the editor code using CodeMind's runtime engine in a background thread."""
        if self.is_executing:
            return

        code = self.code_editor.get("1.0", "end-1c")
        if not code.strip():
            self.status_label.configure(text="Status: Code editor is empty.")
            return

        self.is_executing = True
        self.btn_run_code.configure(state="disabled", text="Running...")

        self.runtime_output.configure(state="normal")
        self.runtime_output.delete("1.0", "end")
        self.runtime_output.insert("end", "Executing isolated process...\n")
        self.runtime_output.configure(state="disabled")

        self.status_label.configure(text="Status: Executing Python snippet...")

        import threading

        def worker():
            try:
                static_diagnostics = self.runtime_engine.analyze_source(code, filename="playground.py")
                result, runtime_diagnostics = self.runtime_engine.run_source(
                    code,
                    filename="playground.py",
                    timeout_seconds=5.0
                )
                # Prefer the runtime explanation for the same division-by-zero line.
                runtime_division_lines = {
                    getattr(d, "line", None)
                    for d in runtime_diagnostics
                    if getattr(d, "rule_id", None) == "CMR002"
                }
                seen = set()
                combined = []
                for d in list(runtime_diagnostics) + list(static_diagnostics):
                    rule_id = getattr(d, "rule_id", None)
                    line = getattr(d, "line", None)
                    if rule_id == "CM002" and line in runtime_division_lines:
                        continue
                    key = (line, rule_id, getattr(d, "message", None))
                    if key not in seen:
                        seen.add(key)
                        combined.append(d)
                combined.sort(key=lambda d: (getattr(d, "line", 0) or 0, getattr(d, "column", 0) or 0))
                self.result_queue.put(("runtime_done", (result, combined)))
            except Exception as exc:
                self.result_queue.put(("runtime_error", str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def run_snippet_analysis(self):
        """Analyze code from the editor box instantaneously."""
        if self.is_running:
            return
        code = self.code_editor.get("1.0", "end-1c").strip()
        if not code:
            self.status_label.configure(text="Status: Code editor is empty.")
            return

        self.status_label.configure(text="Status: Analyzing snippet…")
        try:
            results = self.service.analyze_source(code, filename="<snippet>")
            self.findings = results
            self._update_stats()
            self._render_findings()
            self.status_label.configure(text=f"Status: Done ({len(results)} issues found)")
        except Exception as exc:
            self.status_label.configure(text=f"Status: Error - {exc}")

    def run_analysis(self):
        if self.is_running:
            return
        self.is_running = True
        self.findings = []
        self.detail_title.configure(text="Select a finding", text_color=COLORS["muted"])
        self.detail_meta.configure(text="")
        self.detail_suggestion.configure(text="Choose an item from the findings list.")
        self._update_stats()
        self._render_findings()
        self.progress.set(0)
        self.run_button.configure(state="disabled", text="Analyzing…")
        self.status_label.configure(text="Status: Analyzing Python files…")

        def progress_update(value):
            self.result_queue.put(("progress", value))

        def worker():
            try:
                result = self.service.analyze(self.project.root_path, progress_update)
                self.result_queue.put(("done", result))
            except Exception as exc:
                self.result_queue.put(("error", str(exc)))

        threading.Thread(target=worker, name="codemind-core-analysis", daemon=True).start()

    def _poll_worker(self):
        try:
            while True:
                kind, payload = self.result_queue.get_nowait()
                if kind == "progress":
                    self.progress.set(payload / 100)
                elif kind == "done":
                    self.is_running = False
                    self.findings = payload
                    self.progress.set(1.0)
                    self.run_button.configure(state="normal", text="Scan Project Files")
                    self.status_label.configure(text=f"Status: Done ({len(self.findings)} findings)")
                    self._update_stats()
                    self._render_findings()
                elif kind == "error":
                    self.is_running = False
                    self.progress.set(0)
                    self.run_button.configure(state="normal", text="Scan Project Files")
                    self.status_label.configure(text=f"Status: Error - {payload}")
                elif kind in ("runtime_done", "runtime_error"):
                    self._finish_snippet_execution(kind, payload)
        except queue.Empty:
            pass
        finally:
            self.after(100, self._poll_worker)

    def _finish_snippet_execution(self, kind, payload):
        try:
            if kind == "runtime_error":
                output = f"CodeMind could not complete the execution:\n{payload}"
                status = "Status: Execution error"
            else:
                result, diagnostics = payload
                sections = []
                for field in ("stdout", "stderr", "traceback"):
                    text = getattr(result, field, None)
                    if text:
                        sections.append(f"[{field}]\n{text.rstrip()}")

                if diagnostics:
                    diag_lines = []
                    for item in diagnostics:
                        msg = getattr(item, 'message', str(item))
                        sugg = getattr(item, 'suggestion', None)
                        line_no = getattr(item, 'line', None)
                        line_str = f" (خط {line_no})" if line_no else ""
                        diag_lines.append(f"💡 توضیح انسانی{line_str}:\n{msg}")
                        if sugg:
                            diag_lines.append(f"🛠️ پیشنهاد اصلاح:\n{sugg}")
                    sections.append("[CodeMind Diagnostics]\n" + "\n\n".join(diag_lines))
                output = "\n\n".join(sections) if sections else "Execution completed with no output."
                status = "Status: Success" if result.exit_code == 0 else f"Status: Exit code {result.exit_code}"

                output = "\n\n".join(sections) or "Program produced no output."
                status = "Status: Execution finished"

            self.runtime_output.configure(state="normal")
            try:
                self.runtime_output.delete("1.0", "end")
                self.runtime_output.insert("1.0", output)
            finally:
                self.runtime_output.configure(state="disabled")
            self.status_label.configure(text=status)
        finally:
            self.is_executing = False
            self.btn_run_code.configure(state="normal", text="▶ Run Code")

    def _update_stats(self):
        counts = {"critical": 0, "error": 0, "warning": 0, "info": 0}
        for finding in self.findings:
            sev = finding.severity.lower()
            if sev in counts:
                counts[sev] += 1
        for sev, label in self.stat_labels.items():
            label.configure(text=str(counts[sev]))

    def _render_findings(self, _value=None):
        target_container = self.finding_list
        # پاکسازی ویجت‌های قبلی
        for widget in target_container.winfo_children():
            widget.destroy()

        # همچنین پاکسازی کادر اسنیپت اگر باز است
        if hasattr(self, "snippet_findings_frame"):
            for widget in self.snippet_findings_frame.winfo_children():
                widget.destroy()

        filter_val = self.filter_menu.get().lower() if hasattr(self, "filter_menu") else "all"
        filtered = [
            f for f in self.findings
            if filter_val == "all"
            or (filter_val == "critical" and f.severity.lower() == "critical")
            or (filter_val == "errors" and f.severity.lower() == "error")
            or (filter_val == "warnings" and f.severity.lower() == "warning")
            or (filter_val == "info" and f.severity.lower() == "info")
        ]

        # رندر در هر دو کادر تا کاربر در هر تبی بود ببیند
        containers = [target_container]
        if hasattr(self, "snippet_findings_frame"):
            containers.append(self.snippet_findings_frame)

        for container in containers:
            if not filtered:
                ctk.CTkLabel(
                    container, text="No issues found for this filter.",
                    text_color=COLORS["muted"], font=("Segoe UI", 12)
                ).pack(pady=20)
                continue

            for finding in filtered:
                sev_color = self.SEVERITY_COLORS.get(finding.severity.lower(), COLORS["text"])
                card = ctk.CTkFrame(container, fg_color=COLORS["surface_alt"], corner_radius=8)
                card.pack(fill="x", padx=4, pady=4)

                top_row = ctk.CTkFrame(card, fg_color="transparent")
                top_row.pack(fill="x", padx=8, pady=(6, 2))

                badge = ctk.CTkLabel(
                    top_row, text=finding.severity.upper(),
                    text_color="#ffffff", fg_color=sev_color,
                    corner_radius=4, font=("Segoe UI", 10, "bold"),
                    width=60, height=20
                )
                badge.pack(side="left")

                loc_text = self._finding_location(finding)
                ctk.CTkLabel(
                    top_row, text=f" {finding.rule_id}  •  {loc_text}",
                    text_color=COLORS["muted"], font=("Segoe UI", 11)
                ).pack(side="left", padx=8)

                msg = ctk.CTkButton(
                    card, text=finding.message,
                    font=("Segoe UI", 12), text_color=COLORS["text"],
                    fg_color="transparent", hover_color="#2b2b2b",
                    anchor="w",
                    command=lambda f=finding: self._show_details(f)
                )
                msg.pack(fill="x", padx=6, pady=(0, 6))

    @staticmethod
    def _finding_location(finding: Finding) -> str:
        loc = f"Line {finding.line}"
        if finding.column:
            loc += f":{finding.column}"
        return f"{finding.file} ({loc})"

    def _show_details(self, finding: Finding):
        self.detail_title.configure(
            text=f"[{finding.rule_id}] {finding.message}",
            text_color=COLORS["text"]
        )
        loc = self._finding_location(finding)
        self.detail_meta.configure(text=f"Location: {loc}  |  Severity: {finding.severity}")
        sugg = finding.suggestion if finding.suggestion else "No specific auto-fix suggestion available."
        self.detail_suggestion.configure(text=sugg)

    def clear_results(self):
        self.findings = []
        self._update_stats()
        self._render_findings()
        self.detail_title.configure(text="Select a finding", text_color=COLORS["muted"])
        self.detail_meta.configure(text="")
        self.detail_suggestion.configure(text="Choose an item from the findings list.")
        self.status_label.configure(text="Status: Cleared")
