from interfaces.desktop.main_window import CodeMindWindow


def main() -> None:
    app = CodeMindWindow()
    app.mainloop()


if __name__ == "__main__":
    main()
