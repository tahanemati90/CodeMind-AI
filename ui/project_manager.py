import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk

from ui.theme import COLORS
from services.project_service import ProjectService

class ProjectManagerView(ctk.CTk):
    def __init__(self, project_service: ProjectService):
        super().__init__()
        self.project_service = project_service
        self.title("CodeMind AI")
        self.geometry("1120x720")
        self.minsize(900, 600)
        self.configure(fg_color=COLORS["bg"])
        self.selected_project_id = None

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("green")

        self._build_layout()
        self.refresh_projects()

    def _build_layout(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        sidebar = ctk.CTkFrame(self, width=230, corner_radius=0,
                               fg_color=COLORS["surface"])
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)

        ctk.CTkLabel(sidebar, text="CodeMind AI", font=("Segoe UI", 24, "bold"),
                     text_color=COLORS["emerald"]).pack(padx=20, pady=(28, 4), anchor="w")
        ctk.CTkLabel(sidebar, text="Developer Workspace", text_color=COLORS["muted"],
                     font=("Segoe UI", 12)).pack(padx=20, pady=(0, 30), anchor="w")

        self._nav_label(sidebar, "▣   Dashboard", active=True)
        self._nav_label(sidebar, "◫   Projects")
        self._nav_label(sidebar, "⌁   Analysis")
        self._nav_label(sidebar, "▤   Reports")
        self._nav_label(sidebar, "⚙   Settings")

        bottom = ctk.CTkFrame(sidebar, fg_color=COLORS["surface_alt"], corner_radius=12)
        bottom.pack(side="bottom", fill="x", padx=14, pady=14)
        ctk.CTkLabel(bottom, text="CORE ENGINE", text_color=COLORS["muted"],
                     font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=12, pady=(10, 3))
        ctk.CTkLabel(bottom, text="Not connected", text_color=COLORS["warning"],
                     font=("Segoe UI", 12)).pack(anchor="w", padx=12, pady=(0, 10))

        main = ctk.CTkFrame(self, fg_color=COLORS["bg"], corner_radius=0)
        main.grid(row=0, column=1, sticky="nsew", padx=28, pady=26)
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(3, weight=1)

        top = ctk.CTkFrame(main, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", pady=(0, 22))
        ctk.CTkLabel(top, text="Workspace", font=("Segoe UI", 28, "bold"),
                     text_color=COLORS["text"]).pack(side="left")
        ctk.CTkButton(top, text="+  New Project", height=38, corner_radius=9,
                      fg_color=COLORS["emerald"], hover_color=COLORS["emerald_hover"],
                      command=self.create_project).pack(side="right")

        welcome = ctk.CTkFrame(main, fg_color=COLORS["surface"], corner_radius=14)
        welcome.grid(row=1, column=0, sticky="ew", pady=(0, 18))
        ctk.CTkLabel(welcome, text="Welcome to CodeMind AI",
                     font=("Segoe UI", 21, "bold"), text_color=COLORS["text"]).pack(anchor="w", padx=20, pady=(18, 5))
        ctk.CTkLabel(welcome, text="Manage projects and prepare them for code analysis.",
                     font=("Segoe UI", 13), text_color=COLORS["muted"]).pack(anchor="w", padx=20, pady=(0, 18))

        stats = ctk.CTkFrame(main, fg_color="transparent")
        stats.grid(row=2, column=0, sticky="ew", pady=(0, 18))
        stats.grid_columnconfigure((0,1,2), weight=1)
        self.total_card = self._stat_card(stats, "Projects", "0", 0)
        self.engine_card = self._stat_card(stats, "Engine Status", "Offline", 1)
        self.mode_card = self._stat_card(stats, "Workspace", "Local", 2)

        projects_frame = ctk.CTkFrame(main, fg_color=COLORS["surface"], corner_radius=14)
        projects_frame.grid(row=3, column=0, sticky="nsew")
        projects_frame.grid_rowconfigure(1, weight=1)
        projects_frame.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(projects_frame, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=18, pady=(16, 10))
        ctk.CTkLabel(header, text="Recent Projects", font=("Segoe UI", 17, "bold"),
                     text_color=COLORS["text"]).pack(side="left")
        ctk.CTkButton(header, text="Refresh", width=80, height=30, fg_color=COLORS["surface_alt"],
                      hover_color=COLORS["border"], command=self.refresh_projects).pack(side="right")

        self.list_frame = ctk.CTkScrollableFrame(projects_frame, fg_color="transparent")
        self.list_frame.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

    def _nav_label(self, parent, text, active=False):
        color = COLORS["emerald"] if active else COLORS["muted"]
        bg = COLORS["surface_alt"] if active else "transparent"
        label = ctk.CTkLabel(parent, text=text, height=42, corner_radius=9,
                             fg_color=bg, text_color=color,
                             font=("Segoe UI", 13, "bold" if active else "normal"),
                             anchor="w")
        label.pack(fill="x", padx=12, pady=4)
        label.configure(padx=12)

    def _stat_card(self, parent, title, value, column):
        card = ctk.CTkFrame(parent, fg_color=COLORS["surface"], corner_radius=12)
        card.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 8, 8))
        ctk.CTkLabel(card, text=title, text_color=COLORS["muted"],
                     font=("Segoe UI", 12)).pack(anchor="w", padx=16, pady=(13, 4))
        label = ctk.CTkLabel(card, text=value, text_color=COLORS["text"],
                             font=("Segoe UI", 20, "bold"))
        label.pack(anchor="w", padx=16, pady=(0, 13))
        return label

    def create_project(self):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Create Project")
        dialog.geometry("460x300")
        dialog.resizable(False, False)
        dialog.configure(fg_color=COLORS["bg"])
        dialog.transient(self)
        dialog.grab_set()

        ctk.CTkLabel(dialog, text="New Project", font=("Segoe UI", 22, "bold")).pack(anchor="w", padx=24, pady=(22, 16))
        name_entry = ctk.CTkEntry(dialog, placeholder_text="Project name", height=38)
        name_entry.pack(fill="x", padx=24, pady=8)

        path_row = ctk.CTkFrame(dialog, fg_color="transparent")
        path_row.pack(fill="x", padx=24, pady=8)
        path_entry = ctk.CTkEntry(path_row, placeholder_text="Select project folder", height=38)
        path_entry.pack(side="left", fill="x", expand=True)

        def browse():
            selected = filedialog.askdirectory(title="Select project folder")
            if selected:
                path_entry.delete(0, tk.END)
                path_entry.insert(0, selected)

        ctk.CTkButton(path_row, text="Browse", width=80, command=browse).pack(side="right", padx=(8, 0))

        def save():
            try:
                project = self.project_service.create_project(name_entry.get(), path_entry.get())
                dialog.destroy()
                self.refresh_projects()
                messagebox.showinfo("Project created", f"'{project.name}' was added.")
            except Exception as exc:
                messagebox.showerror("Unable to create project", str(exc))

        ctk.CTkButton(dialog, text="Create Project", height=40,
                      fg_color=COLORS["emerald"], hover_color=COLORS["emerald_hover"],
                      command=save).pack(fill="x", padx=24, pady=(14, 20))

    def refresh_projects(self):
        for child in self.list_frame.winfo_children():
            child.destroy()
        projects = self.project_service.list_projects()
        self.total_card.configure(text=str(len(projects)))

        if not projects:
            ctk.CTkLabel(self.list_frame, text="No projects yet. Create your first project.",
                         text_color=COLORS["muted"], font=("Segoe UI", 14)).pack(pady=35)
            return

        for project in projects:
            row = ctk.CTkFrame(self.list_frame, fg_color=COLORS["surface_alt"], corner_radius=10)
            row.pack(fill="x", pady=6)
            row.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(row, text=project.name, text_color=COLORS["text"],
                         font=("Segoe UI", 14, "bold")).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 3))
            ctk.CTkLabel(row, text=project.root_path, text_color=COLORS["muted"],
                         font=("Segoe UI", 11)).grid(row=1, column=0, sticky="w", padx=16, pady=(0, 12))
            ctk.CTkButton(row, text="Open Folder", width=100, height=30,
                          fg_color=COLORS["surface"], hover_color=COLORS["border"],
                          command=lambda p=project.root_path: self._open_folder(p)).grid(row=0, column=1, rowspan=2, padx=12)

    @staticmethod
    def _open_folder(path):
        import os, subprocess, sys
        try:
            if sys.platform.startswith("win"):
                os.startfile(path)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception as exc:
            messagebox.showerror("Folder error", str(exc))
