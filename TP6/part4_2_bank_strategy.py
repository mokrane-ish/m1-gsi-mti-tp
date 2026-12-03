class CreditStrategy:
    """Strategy interface for calculating loan repayment."""
    def calculate_total(self, amount: float, years: int) -> float:
        pass


class InterestCreditStrategy(CreditStrategy):
    """Conventional bank credit with annual interest rate."""
    def __init__(self, annual_rate: float):
        self.annual_rate = annual_rate  # e.g., 0.06 for 6%

    def calculate_total(self, amount: float, years: int) -> float:
        return amount * (1 + self.annual_rate * years)


class InterestFreeCreditStrategy(CreditStrategy):
    """Interest-free credit (0% interest / Qard Hasan)."""
    def calculate_total(self, amount: float, years: int) -> float:
        return amount


class BankLoanContext:
    def __init__(self, strategy: CreditStrategy):
        self._strategy = strategy

    def set_strategy(self, strategy: CreditStrategy):
        self._strategy = strategy

    def process_loan(self, client_name: str, amount: float, years: int):
        total = self._strategy.calculate_total(amount, years)
        monthly = total / (years * 12)
        print(f"Client: {client_name} | Principal: {amount:.2f} DA | Duration: {years} yrs "
              f"-> Total: {total:.2f} DA ({monthly:.2f} DA/month)")


if __name__ == "__main__":
    # Conventional loan with 6% annual interest
    bank = BankLoanContext(InterestCreditStrategy(annual_rate=0.06))
    bank.process_loan("Karim", amount=120000, years=2)

    # Switch to interest-free loan
    bank.set_strategy(InterestFreeCreditStrategy())
    bank.process_loan("Amina", amount=120000, years=2)