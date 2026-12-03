class SportsHallAccess:
    """RealSubject: represents direct access to the sports hall or stadium."""
    def enter(self, visitor_name: str):
        print(f"SportsHall: Welcome {visitor_name}! Access granted to the facility.")


class HealthPassProxy(SportsHallAccess):
    """Protection Proxy: verifies the COVID-19 health pass before granting entry."""
    def __init__(self, sports_hall: SportsHallAccess):
        self._sports_hall = sports_hall

    def enter(self, visitor_name: str, has_health_pass: bool = False):
        if self.check_health_pass(visitor_name, has_health_pass):
            self._sports_hall.enter(visitor_name)
            self.log_entry(visitor_name)
        else:
            print(f"Proxy: Access DENIED for {visitor_name} (valid COVID-19 health pass required).")

    def check_health_pass(self, visitor_name: str, has_health_pass: bool) -> bool:
        print(f"Proxy: Checking COVID-19 health pass for {visitor_name}...")
        return has_health_pass

    def log_entry(self, visitor_name: str):
        print(f"Proxy: Entry logged for {visitor_name}.")


if __name__ == "__main__":
    stadium = SportsHallAccess()
    security_proxy = HealthPassProxy(stadium)

    security_proxy.enter("Ahmed", has_health_pass=True)
    print("-" * 45)
    security_proxy.enter("Karim", has_health_pass=False)