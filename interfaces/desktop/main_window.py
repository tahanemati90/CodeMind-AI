from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk

from config import APP_NAME, DATABASE_PATH, ensure_app_directories
from database.database import Database
from database.repository import ProjectRepository
from services.project_service import ProjectService
from ui.analysis_dashboard import AnalysisDashboard

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

BG = "#0d1210"
PANEL = "#151e19"
PANEL_2 = "#1b2821"
GREEN = "#21b779"
TEAL = "#32c9bd"
TEXT = "#e9f4ed"
MUTED = "#9aafa2"

class CodeMindWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        ensure_app_directories()
        db = Database(DATABASE_PATH)
        db.initialize()
        self.project_service = ProjectService(ProjectRepository(db))

        self.title(f"{APP_NAME} | Project Manager")
        self.geometry("1100x720")
        self.minsize(900, 600)
        self.configure(fg_color=BG)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_sidebar()
        self._build_content()
        self.refresh_projects()

    def _build_sidebar(self):
        sidebar = ctk.CTkFrame(self, width=230, corner_radius=0, fg_color=PANEL)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)

        brand = ctk.CTkFrame(sidebar, fg_color="transparent")
        brand.pack(fill="x", padx=22, pady=(26, 20))
        ctk.CTkLabel(brand, text="◆", text_color=GREEN,
                     font=ctk.CTkFont(size=25, weight="bold")).pack(side="left")
        ctk.CTkLabel(brand, text="CodeMind AI", text_color=TEXT,
                     font=ctk.CTkFont(size=20, weight="bold")).pack(side="left", padx=8)

        nav = [
            ("⌂", "Dashboard"),
            ("▣", "Projects"),
            ("⌕", "Analysis"),
            ("▤", "Reports"),
            ("⚙", "Settings"),
        ]
        for icon, name in nav:
            btn = ctk.CTkButton(sidebar, text=f"{icon}   {name}", anchor="w",
                                fg_color=GREEN if name == "Projects" else "transparent",
                                hover_color=PANEL_2, text_color=TEXT,
                                height=42, corner_radius=10,
                                command=lambda n=name: self._nav_action(n))
            btn.pack(fill="x", padx=14, pady=4)

        spacer = ctk.CTkFrame(sidebar, fg_color="transparent")
        spacer.pack(fill="both", expand=True)

        ctk.CTkLabel(sidebar, text="Developer Preview  •  0.1.0",
                     text_color=MUTED, font=ctk.CTkFont(size=11)).pack(padx=18, pady=18)

    def _build_content(self):
        content = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        content.grid(row=0, column=1, sticky="nsew", padx=26, pady=24)
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(2, weight=1)

        top = ctk.CTkFrame(content, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(top, text="Projects", text_color=TEXT,
                     font=ctk.CTkFont(size=28, weight="bold")).pack(side="left")
        ctk.CTkButton(top, text="+  New Project", fg_color=GREEN,
                      hover_color="#159761", height=40,
                      command=self.create_project).pack(side="right")

        ctk.CTkLabel(content, text="Manage, organize and analyze your code projects.",
                     text_color=MUTED, font=ctk.CTkFont(size=14)).grid(
                         row=1, column=0, sticky="w", pady=(8, 20))

        self.project_area = ctk.CTkScrollableFrame(content, fg_color=PANEL,
                                                   corner_radius=14)
        self.project_area.grid(row=2, column=0, sticky="nsew")
        self.project_area.grid_columnconfigure(0, weight=1)

        self.empty_label = ctk.CTkLabel(
            self.project_area,
            text="No projects yet\\n\\nCreate a project to get started.",
            text_color=MUTED, font=ctk.CTkFont(size=16))
        self.empty_label.pack(expand=True, pady=80)

    def refresh_projects(self):
        for widget in self.project_area.winfo_children():
            widget.destroy()
        projects = self.project_service.list_projects(limit=100)
        if not projects:
            ctk.CTkLabel(self.project_area,
                text="No projects yet\\n\\nClick  + New Project  to add a folder.",
                text_color=MUTED, font=ctk.CTkFont(size=16)).pack(expand=True, pady=80)
            return
        for project in projects:
            card = ctk.CTkFrame(self.project_area, fg_color=PANEL_2, corner_radius=12)
            card.pack(fill="x", padx=12, pady=8)
            left = ctk.CTkFrame(card, fg_color="transparent")
            left.pack(side="left", fill="x", expand=True, padx=16, pady=14)
            ctk.CTkLabel(left, text="▣", text_color=TEAL,
                         font=ctk.CTkFont(size=24)).pack(side="left", padx=(0, 12))
            text_frame = ctk.CTkFrame(left, fg_color="transparent")
            text_frame.pack(side="left", fill="x")
            ctk.CTkLabel(text_frame, text=project.name, text_color=TEXT,
                         font=ctk.CTkFont(size=16, weight="bold")).pack(anchor="w")
            ctk.CTkLabel(text_frame, text=project.root_path, text_color=MUTED,
                         font=ctk.CTkFont(size=12)).pack(anchor="w", pady=(4, 0))
            actions = ctk.CTkFrame(card, fg_color="transparent")
            actions.pack(side="right", padx=14, pady=12)
            ctk.CTkLabel(actions, text=project.language.upper(),
                         fg_color="#223c31", text_color=TEAL,
                         corner_radius=8).pack(pady=(0, 7))
            ctk.CTkButton(actions, text="Analyze", width=105, height=30,
                          fg_color=GREEN, hover_color="#159761",
                          command=lambda item=project: self.open_analysis(item)).pack(pady=(0, 5))
            ctk.CTkButton(actions, text="Delete", width=105, height=26,
                          fg_color="#8b2626", hover_color="#a83232",
                          command=lambda item=project: self.delete_project(item)).pack()

    def create_project(self):
        choice = filedialog.askopenfilename(
            title="Select Python file (or Cancel to select a Folder)",
            filetypes=[("Python Files", "*.py"), ("All Files", "*.*")]
        )
        if not choice:
            choice = filedialog.askdirectory(title="Select Project Directory")
            
        if not choice:
            return

        chosen_path = Path(choice).expanduser().resolve()
        # اگر فایل انتخاب شده باشد، پوشه والد آن را به عنوان پوشه پروژه ثبت می‌کنیم
        folder = chosen_path.parent if chosen_path.is_file() else chosen_path
        default_name = chosen_path.stem if chosen_path.is_file() else chosen_path.name

        name_dialog = ctk.CTkInputDialog(
            title="New Project",
            text=f"Project name (default: {default_name}):"
        )
        name = name_dialog.get_input()
        if not name or not name.strip():
            name = default_name

        try:
            project = self.project_service.create_project(name.strip(), str(folder))
            self.refresh_projects()
            messagebox.showinfo("Project created", f"{project.name} was added successfully.")
        except Exception as exc:
            messagebox.showerror("Unable to create project", str(exc))

    def open_analysis(self, project):
        AnalysisDashboard(self, project)

    def _nav_action(self, name):
        if name != "Projects":
            messagebox.showinfo(name, f"{name} module is planned for a future milestone.")

    def delete_project(self, project):
        if messagebox.askyesno("Delete Project", f"Are you sure you want to delete '{project.name}'?"):
            try:
                self.project_service.delete_project(project.id)
                self.refresh_projects()
                messagebox.showinfo("Deleted", f"Project '{project.name}' was removed successfully.")
            except Exception as exc:
                messagebox.showerror("Error", str(exc))
