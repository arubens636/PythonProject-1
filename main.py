"""Entry point for the PyQt6 relative grade calculator."""

import sys
from PyQt6.QtWidgets import QApplication
from main_window import GradeCalculatorWindow


def main() -> int:
    app = QApplication(sys.argv)
    window = GradeCalculatorWindow()
    window.show()
    # exec() blocks until the GUI event loop exits cleanly.
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())