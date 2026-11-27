import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class DashboardSmokeTests(unittest.TestCase):
    def test_dashboard_navigation_renders_without_script_errors(self):
        project_root = Path(__file__).resolve().parents[1]
        app = AppTest.from_file(str(project_root / "app.py")).run(timeout=30)
        pages = (
            "Overview",
            "Live replay",
            "Frame explorer",
            "Event search",
            "Alert centre",
            "AI analyst",
            "System configuration",
        )
        for page in pages:
            with self.subTest(page=page):
                app.sidebar.radio[0].set_value(page).run(timeout=30)
                self.assertEqual(len(app.exception), 0, page)


if __name__ == "__main__":
    unittest.main()
