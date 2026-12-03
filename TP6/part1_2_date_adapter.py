class MachineDate:
    """Adaptee: stores date in YYYY/MM/DD format"""
    def __init__(self, date_str):
        self.date_str = date_str  # e.g., "2026/11/25"

    def get_iso_date(self):
        return self.date_str


class DateDisplay:
    """Target interface expected by the display client"""
    def display(self):
        pass


class USDateAdapter(DateDisplay):
    """Converts YYYY/MM/DD -> MM/DD/YYYY"""
    def __init__(self, machine_date: MachineDate):
        self.machine_date = machine_date

    def display(self):
        year, month, day = self.machine_date.get_iso_date().split("/")
        return f"{month}/{day}/{year}"


class EuroDateAdapter(DateDisplay):
    """Converts YYYY/MM/DD -> DD/MM/YYYY"""
    def __init__(self, machine_date: MachineDate):
        self.machine_date = machine_date

    def display(self):
        year, month, day = self.machine_date.get_iso_date().split("/")
        return f"{day}/{month}/{year}"


if __name__ == "__main__":
    raw_date = MachineDate("2026/11/25")

    us_adapter = USDateAdapter(raw_date)
    euro_adapter = EuroDateAdapter(raw_date)

    print("Machine format :", raw_date.get_iso_date())
    print("US format      :", us_adapter.display())
    print("European format:", euro_adapter.display())