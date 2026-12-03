class DepartmentSite:
    """Subject: notifies registered students whenever a new post is published."""
    def __init__(self):
        self._students = set()
        self._latest_post = None

    def register(self, student):
        self._students.add(student)
        print(f"[DepartmentSite] {student.name} subscribed to post notifications.")

    def unregister(self, student):
        self._students.discard(student)
        print(f"[DepartmentSite] {student.name} unsubscribed from post notifications.")

    def publish_post(self, post_title: str):
        self._latest_post = post_title
        print(f"\n[DepartmentSite] New Post Published: '{post_title}'")
        self._notify()

    def _notify(self):
        for student in self._students:
            student.update(self._latest_post)


class Student:
    """Observer: receives notifications from the department site."""
    def __init__(self, name: str):
        self.name = name

    def update(self, post_title: str):
        print(f"  -> Notification for {self.name}: Check out the new post '{post_title}'")


if __name__ == "__main__":
    dept_site = DepartmentSite()

    student1 = Student("Mokrane")
    student2 = Student("Alla")
    student3 = Student("Sara")

    dept_site.register(student1)
    dept_site.register(student2)
    dept_site.register(student3)

    dept_site.publish_post("Master 1 GSI Exam Schedule")

    dept_site.unregister(student2)
    dept_site.publish_post("TP6 Design Patterns Submission Link")