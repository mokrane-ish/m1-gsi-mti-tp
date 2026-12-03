class Calendar:
    """Subject: manages calendar events and sends reminders to subscribed users."""
    def __init__(self, calendar_name: str):
        self.calendar_name = calendar_name
        self._subscribers = set()

    def subscribe(self, user):
        self._subscribers.add(user)
        print(f"[{self.calendar_name}] {user.username} signed up for reminders.")

    def unsubscribe(self, user):
        self._subscribers.discard(user)
        print(f"[{self.calendar_name}] {user.username} unsubscribed from reminders.")

    def trigger_reminder(self, event_title: str, event_time: str):
        print(f"\n[{self.calendar_name}] REMINDER: '{event_title}' at {event_time}")
        for user in self._subscribers:
            user.receive_reminder(self.calendar_name, event_title, event_time)


class User:
    """Observer: receives reminders from subscribed calendars."""
    def __init__(self, username: str):
        self.username = username

    def receive_reminder(self, calendar_name: str, event_title: str, event_time: str):
        print(f"  -> Alert to @{self.username}: [{calendar_name}] '{event_title}' starts at {event_time}!")


if __name__ == "__main__":
    academic_calendar = Calendar("M1 GSI Schedule")

    user1 = User("mokrane")
    user2 = User("ahmed")

    academic_calendar.subscribe(user1)
    academic_calendar.subscribe(user2)

    academic_calendar.trigger_reminder("MTI Practical Defense", "Sunday 10:00 AM")

    academic_calendar.unsubscribe(user2)
    academic_calendar.trigger_reminder("Final Project GitHub Push", "Wednesday 23:59")