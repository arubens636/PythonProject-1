"""CSV persistence helper for saving calculated student grades."""

import csv
from datetime import datetime
from pathlib import Path


class CsvScoreStorage:
    """Appends graded score batches to a CSV file."""

    def __init__(self, file_path: str = "student_grades.csv") -> None:
        self._file_path: Path = Path(file_path)

    @property
    def file_path(self) -> Path:
        return self._file_path

    def save_results(self, results: list[dict[str, object]]) -> Path:
        """Append rows to the CSV, writing a header only when the file is new or empty."""
        if not results:
            raise ValueError("Cannot save empty grade results.")

        timestamp: str = datetime.now().isoformat(timespec="seconds")
        # Check size > 0 too so an empty placeholder file still gets a header row.
        file_exists: bool = self._file_path.exists() and self._file_path.stat().st_size > 0

        try:
            # newline="" is recommended by Python's csv docs to prevent blank lines on Windows.
            with self._file_path.open(mode="a", newline="", encoding="utf-8") as csv_file:
                fieldnames: list[str] = ["timestamp", "student", "score", "best_score", "grade"]
                writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
                if not file_exists:
                    writer.writeheader()
                for row in results:
                    writer.writerow(
                        {
                            "timestamp": timestamp,
                            "student": row["student"],
                            "score": row["score"],
                            "best_score": row["best_score"],
                            "grade": row["grade"],
                        }
                    )
        except OSError as exc:
            raise OSError(f"Failed to write to '{self._file_path}': {exc}") from exc

        return self._file_path
