"""Main PyQt6 window for entering student scores, calculating grades, and saving CSVs."""

from pathlib import Path
from PyQt6.QtWidgets import (
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from grade_models import RelativeGradingScheme, ScoreBatch
from storage_manager import CsvScoreStorage


class GradeCalculatorWindow(QMainWindow):
    """GUI controller managing dynamic student rows, input validation, and CSV export."""

    def __init__(self, storage: CsvScoreStorage | None = None) -> None:
        super().__init__()
        self._storage: CsvScoreStorage = (
            storage if storage is not None else CsvScoreStorage("student_grades.csv")
        )
        self._scheme: RelativeGradingScheme = RelativeGradingScheme()
        # Keeps (name_input, score_input) pairs in display order for easy lookup later.
        self._student_inputs: list[tuple[QLineEdit, QLineEdit]] = []

        self.setWindowTitle("Relative Grade Calculator")
        self.resize(620, 500)

        self._build_ui()
        self._connect_signals()
        # Start with 3 rows so the form isn't empty on first launch.
        self._rebuild_score_fields(3)

    def _build_ui(self) -> None:
        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)

        count_row_layout = QHBoxLayout()
        self._count_prompt_label = QLabel("Total number of students:")
        self._student_count_input = QLineEdit()
        self._student_count_input.setPlaceholderText("e.g., 3")
        self._student_count_input.setText("3")
        self._generate_button = QPushButton("Generate Score Fields")
        count_row_layout.addWidget(self._count_prompt_label)
        count_row_layout.addWidget(self._student_count_input)
        count_row_layout.addWidget(self._generate_button)

        self._scores_prompt_label = QLabel(
            "Enter each student's name (letters only) and score (whole numbers 0-100):"
        )

        # Wrap the form in a scroll area so larger classes don't squash the window.
        self._scroll_area = QScrollArea()
        self._scroll_area.setWidgetResizable(True)
        self._scores_container = QWidget()
        self._scores_form_layout = QFormLayout(self._scores_container)
        self._scroll_area.setWidget(self._scores_container)

        button_layout = QHBoxLayout()
        self._calculate_button = QPushButton("Calculate & Save Grades")
        self._clear_button = QPushButton("Clear")
        button_layout.addWidget(self._calculate_button)
        button_layout.addWidget(self._clear_button)

        self._results_output = QTextEdit()
        self._results_output.setReadOnly(True)

        self._status_label = QLabel("Ready.")

        main_layout.addLayout(count_row_layout)
        main_layout.addWidget(self._scores_prompt_label)
        main_layout.addWidget(self._scroll_area)
        main_layout.addLayout(button_layout)
        main_layout.addWidget(self._results_output)
        main_layout.addWidget(self._status_label)

    def _connect_signals(self) -> None:
        self._generate_button.clicked.connect(self._handle_generate_fields)
        self._student_count_input.returnPressed.connect(self._handle_generate_fields)
        self._calculate_button.clicked.connect(self._handle_calculate_and_save)
        self._clear_button.clicked.connect(self._handle_clear)

    def _clear_score_fields(self) -> None:
        # takeAt(0) shrinks the layout each iteration, so loop while items remain.
        while self._scores_form_layout.count() > 0:
            item = self._scores_form_layout.takeAt(0)
            if item.widget() is not None:
                # deleteLater avoids freeing C++ widgets while Qt is still processing events.
                item.widget().deleteLater()
        self._student_inputs.clear()

    def _rebuild_score_fields(self, student_count: int) -> None:
        self._clear_score_fields()
        for student_num in range(1, student_count + 1):
            row_widget = QWidget(self._scores_container)
            row_layout = QHBoxLayout(row_widget)
            row_layout.setContentsMargins(0, 0, 0, 0)

            name_box = QLineEdit(row_widget)
            name_box.setPlaceholderText(f"Student {student_num} Name (letters only)")

            score_box = QLineEdit(row_widget)
            score_box.setPlaceholderText("Score (numbers 0-100)")
            # Pressing Enter on any score box submits the whole batch for convenience.
            score_box.returnPressed.connect(self._handle_calculate_and_save)

            row_layout.addWidget(name_box, stretch=2)
            row_layout.addWidget(score_box, stretch=1)

            self._scores_form_layout.addRow(f"Student {student_num}:", row_widget)
            self._student_inputs.append((name_box, score_box))

    def _validate_student_name(self, raw_name: str, student_num: int) -> str:
        """Normalize spacing and allow letters plus hyphens, apostrophes, and spaces."""
        cleaned: str = " ".join(raw_name.strip().split())
        if not cleaned:
            raise ValueError(f"Please enter a name for Student {student_num}.")

        # Split hyphenated and apostrophe names (like O'Connor or Anne-Marie) into
        # pure alpha chunks so punctuation isn't rejected outright.
        parts: list[str] = []
        for word in cleaned.split(" "):
            segments = word.replace("-", "'").split("'")
            if not segments or any(not seg.isalpha() for seg in segments):
                raise ValueError(
                    f"Student {student_num} name must only contain letters."
                )
            parts.append(word)

        return " ".join(parts)

    def _validate_score_text(self, raw_score: str, student_name: str) -> int:
        cleaned: str = raw_score.strip()
        # Reject signs and decimals (+5, -1, 95.5) up front since scores must be 0-100 ints.
        if not cleaned or not cleaned.isdigit():
            raise ValueError(
                f"Score for {student_name} must only contain numbers (0-100)."
            )

        value: int = int(cleaned)
        if value < 0 or value > 100:
            raise ValueError(f"Score for {student_name} must be between 0 and 100.")
        return value

    def _parse_student_count(self) -> int:
        raw_count: str = self._student_count_input.text().strip()
        if not raw_count:
            raise ValueError("Please enter the total number of students.")
        if not raw_count.isdigit():
            raise ValueError("Total number of students must only contain numbers.")
        count: int = int(raw_count)
        if count <= 0:
            raise ValueError("Total number of students must be greater than 0.")
        if hasattr(ScoreBatch, "_validate_student_count"):
            return ScoreBatch._validate_student_count(count)
        return count

    def _collect_entries_from_fields(self) -> list[tuple[str, int]]:
        if not self._student_inputs:
            raise ValueError("Please generate score fields first.")

        collected: list[tuple[str, int]] = []
        seen_names: set[str] = set()

        for index, (name_box, score_box) in enumerate(self._student_inputs, start=1):
            clean_name: str = self._validate_student_name(name_box.text(), index)
            # Case-fold check catches duplicates like "Alex" and "alex".
            lower_name: str = clean_name.lower()
            if lower_name in seen_names:
                raise ValueError(f"Duplicate student name '{clean_name}' is not allowed.")
            seen_names.add(lower_name)

            value: int = self._validate_score_text(score_box.text(), clean_name)
            collected.append((clean_name, value))

        return collected

    def _handle_generate_fields(self) -> None:
        try:
            student_count: int = self._parse_student_count()
            self._rebuild_score_fields(student_count)
            self._results_output.clear()
            self._status_label.setText(f"Generated {student_count} student field(s).")
        except ValueError as exc:
            self._status_label.setText("Input error.")
            QMessageBox.warning(self, "Invalid Input", str(exc))

    def _handle_calculate_and_save(self) -> None:
        try:
            student_count: int = self._parse_student_count()
            # If the user typed a new count without clicking Generate first, refresh the rows
            # and bail out so stale inputs aren't graded against the wrong count.
            if len(self._student_inputs) != student_count:
                self._rebuild_score_fields(student_count)
                raise ValueError(
                    f"Student count changed to {student_count}. Score fields have been refreshed."
                )

            entries: list[tuple[str, int]] = self._collect_entries_from_fields()
            names: list[str] = [name for name, _ in entries]
            raw_scores: list[int] = [score for _, score in entries]

            batch = ScoreBatch(student_count=student_count, grading_scheme=self._scheme)
            batch.set_scores(raw_scores)
            results: list[dict[str, object]] = batch.get_formatted_results()

            # ScoreBatch only knows positional student numbers; attach names for display.
            enriched_results: list[dict[str, object]] = []
            lines: list[str] = []
            for idx, row in enumerate(results):
                student_name = names[idx]
                updated_row = dict(row)
                updated_row["name"] = student_name
                base_summary = str(row.get("summary", ""))
                updated_row["summary"] = f"{student_name}: {base_summary}"
                enriched_results.append(updated_row)
                lines.append(str(updated_row["summary"]))

            self._results_output.setPlainText("\n".join(lines))

            saved_path: Path = self._storage.save_results(enriched_results)
            self._status_label.setText(
                f"Saved {len(enriched_results)} record(s) to {saved_path.name}."
            )
        except ValueError as exc:
            self._status_label.setText("Input error.")
            QMessageBox.warning(self, "Invalid Input", str(exc))
        except OSError as exc:
            self._status_label.setText("File error.")
            QMessageBox.critical(self, "Storage Error", str(exc))
        except Exception as exc:
            self._status_label.setText("Unexpected error.")
            QMessageBox.critical(
                self, "Application Error", f"An unexpected error occurred: {exc}"
            )

    def _handle_clear(self) -> None:
        for name_box, score_box in self._student_inputs:
            name_box.clear()
            score_box.clear()
        self._results_output.clear()
        self._status_label.setText("Cleared.")