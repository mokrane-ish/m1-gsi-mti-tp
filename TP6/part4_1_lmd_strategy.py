class ProgressionStrategy:
    """Strategy interface for academic year transition."""
    def evaluate(self, average: float, credits: int, required_units_passed: bool) -> str:
        pass


class BachelorProgressionStrategy(ProgressionStrategy):
    """Licence (L1 -> L2 -> L3) transition rules."""
    def evaluate(self, average: float, credits: int, required_units_passed: bool) -> str:
        if average >= 10.0 and credits >= 60:
            return "Bachelor Result: Admitted directly (Session normale)."
        elif credits >= 30 and required_units_passed:
            return "Bachelor Result: Admitted with debt (Admis avec dettes)."
        else:
            return "Bachelor Result: Repeat year (Ajourné)."


class MasterProgressionStrategy(ProgressionStrategy):
    """Master (M1 -> M2) transition rules (stricter credit & unit thresholds)."""
    def evaluate(self, average: float, credits: int, required_units_passed: bool) -> str:
        if average >= 10.0 and credits >= 60:
            return "Master Result: Admitted directly to M2."
        elif credits >= 45 and required_units_passed:
            return "Master Result: Admitted with debt to M2 (requires 45+ credits & core units)."
        else:
            return "Master Result: Repeat M1 (Ajourné)."


class StudentDeliberationContext:
    def __init__(self, strategy: ProgressionStrategy):
        self._strategy = strategy

    def set_strategy(self, strategy: ProgressionStrategy):
        self._strategy = strategy

    def check_transition(self, student_name: str, average: float, credits: int, required_units_passed: bool):
        decision = self._strategy.evaluate(average, credits, required_units_passed)
        print(f"Student: {student_name} | Avg: {average} | Credits: {credits} -> {decision}")


if __name__ == "__main__":
    deliberation = StudentDeliberationContext(BachelorProgressionStrategy())
    deliberation.check_transition("Ahmed (L1)", average=9.4, credits=36, required_units_passed=True)

    # Switch dynamically to Master rules for the same credit/average profile
    deliberation.set_strategy(MasterProgressionStrategy())
    deliberation.check_transition("Sara (M1)", average=9.4, credits=36, required_units_passed=True)
    deliberation.check_transition("Yacine (M1)", average=11.5, credits=60, required_units_passed=True)