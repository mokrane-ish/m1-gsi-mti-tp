class DepartmentSite:
    def get_news(self):
        return "[Department Site] Exam schedule for S1 published."


class ElearningInfoPlatform:
    def get_courses(self):
        return "[e-learning-Info] New TP6 Design Patterns PDF uploaded."


class UniversityElearning:
    def get_announcements(self):
        return "[University e-learning] Platform maintenance on Friday."


class FacebookPages:
    def get_posts(self):
        return "[Facebook Pages] Department/Faculty/University: Conference next Tuesday."


class StudentGroups:
    def get_messages(self):
        return "[Student Groups] Reminder: Project submission deadline is Sunday."


class StudentInfoFacade:
    """Unified portal that aggregates all student information sources."""
    def __init__(self):
        self.dept_site = DepartmentSite()
        self.elearning_info = ElearningInfoPlatform()
        self.uni_elearning = UniversityElearning()
        self.fb_pages = FacebookPages()
        self.student_groups = StudentGroups()

    def display_all_info(self):
        print("=== CS Student Information Dashboard ===")
        print(self.dept_site.get_news())
        print(self.elearning_info.get_courses())
        print(self.uni_elearning.get_announcements())
        print(self.fb_pages.get_posts())
        print(self.student_groups.get_messages())


if __name__ == "__main__":
    portal = StudentInfoFacade()
    portal.display_all_info()