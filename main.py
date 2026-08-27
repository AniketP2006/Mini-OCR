"""
Main application launcher for Desktop OCR Studio.
"""
from gui.main_window import MainWindow


def main():
    app = MainWindow()
    app.mainloop()


if __name__ == "__main__":
    main()
