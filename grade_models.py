"""Grading Logic"""


class BaseGradingScheme:

    def __init__(self, passing_grade: str = "D") -> None:
        """Initialize the grading scheme with a default passing grade."""
        self._passing_grade: str = passing_grade

    @property
    def passing_grade(self) -> str:
        """Return the minimum passing letter grade."""
        return self._passing_grade

    def assign_grade(self, score: int, best_score: int) -> str:
        """Assign a letter grade given a student score and the highest score."""
        raise NotImplementedError("Subclasses must implement assign_grade.")


class RelativeGradingScheme(BaseGradingScheme):
    """Concrete grading scheme assigning grades relative to the best score."""

    def __init__(self, passing_grade: str = "D") -> None:
        """Initialize relative grading thresholds."""
        super().__init__(passing_grade=passing_grade)

    def assign_grade(self, score: int, best_score: int) -> str:
        """Assign grade A-F based on score relative to best_score."""
        if score >= best_score - 10:
            return "A"
        if score >= best_score - 20:
            return "B"
        if score >= best_score - 30:
            return "C"
        if score >= best_score - 40:
            return "D"
        return "F"


class ScoreBatch:
    """Encapsulates student count, validated integer scores, and computed grades."""

    def __init__(
        self,
        student_count: int,
        grading_scheme: BaseGradingScheme | None = None,
    ) -> None:
        """Initialize a score batch with a positive student count and grading scheme."""
        self._student_count: int = self._validate_student_count(student_count)
        self._scores: list[int] = []
        self._grading_scheme: BaseGradingScheme = (
            grading_scheme if grading_scheme is not None else RelativeGradingScheme()
        )

    @property
    def student_count(self) -> int:
        """Return the expected number of students."""
        return self._student_count

    @property
    def scores(self) -> list[int]:
        """Return a defensive copy of the stored scores list."""
        return list(self._scores)

    @staticmethod
    def _validate_student_count(count: int) -> int:
        """Validate that the student count is a positive integer."""
        if count <= 0:
            raise ValueError("Total number of students must be greater than 0.")
        return count

    @staticmethod
    def _validate_single_score(score: int) -> int:
        """Validate that a score is an integer between 0 and 100 inclusive."""
        if not isinstance(score, int) or isinstance(score, bool):
            raise ValueError("Scores must be integers.")
        if score < 0 or score > 100:
            raise ValueError("Scores must be between 0 and 100.")
        return score

    def set_scores(self, scores: list[int]) -> list[int]:
        """Validate and store a list of integer scores matching student_count."""
        if len(scores) != self._student_count:
            raise ValueError(
                f"Expected {self._student_count} score(s), but received {len(scores)}."
            )

        validated_scores: list[int] = [
            self._validate_single_score(score) for score in scores
        ]
        self._scores = validated_scores
        return self.scores

    def parse_and_set_scores(self, raw_line: str) -> list[int]:
        """Parse space-separated integer scores on one line and store the first N scores."""
        tokens: list[str] = raw_line.strip().split()
        if len(tokens) < self._student_count:
            raise ValueError(
                f"Expected at least {self._student_count} score(s), but received {len(tokens)}."
            )

        parsed_scores: list[int] = []
        for token in tokens[: self._student_count]:
            try:
                value: int = int(token)
            except ValueError as exc:
                raise ValueError(f"Invalid integer score: '{token}'.") from exc
            parsed_scores.append(self._validate_single_score(value))

        self._scores = parsed_scores
        return self.scores

    def get_best_score(self) -> int:
        """Return the highest score in the stored batch."""
        if not self._scores:
            raise ValueError("No scores have been recorded yet.")
        return max(self._scores)

    def get_formatted_results(self) -> list[dict[str, object]]:
        """Compute grades for all stored scores and return structured result rows."""
        best_score: int = self.get_best_score()
        results: list[dict[str, object]] = []
        for index, score in enumerate(self._scores, start=1):
            grade: str = self._grading_scheme.assign_grade(score, best_score)
            results.append(
                {
                    "student": index,
                    "score": score,
                    "best_score": best_score,
                    "grade": grade,
                    "summary": f"Student {index} score is {score} and grade is {grade}",
                }
            )
        return results