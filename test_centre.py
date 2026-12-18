import tempfile
import time
import unittest

from centre import Centre


class DesktopTest(unittest.TestCase):
    def setUp(self):
        self.app = Centre()
        self.addCleanup(self.app.close)
        self.app.update()

    def finish(self):
        deadline = time.monotonic() + 5
        while self.app.job and time.monotonic() < deadline:
            self.app.update()
            time.sleep(.01)
        self.assertIsNone(self.app.job)
        return self.app.out.get("1.0", "end")

    def test_shell(self):
        app = self.app
        with tempfile.TemporaryDirectory() as folder:
            app.cwd = folder
            app.load("pwd; echo $((7*8)) >&2; exit 9")
            app.action.invoke()
            self.assertIn(folder + "\n56\n", self.finish())
            self.assertEqual(app.status["text"], "Exit 9")
            app.recall(-1)
            self.assertEqual(app.entry.get(), app.history[-1])
            app.clear()
            self.assertFalse(self.finish().strip())

    def test_cancel(self):
        self.app.load("sleep 30")
        self.app.toggle()
        self.app.toggle()
        self.finish()
        self.assertEqual(self.app.status["text"], "Exit -9")

    def test_dashboard(self):
        self.app.refresh()
        for label, bar in self.app.meters:
            self.assertTrue(0 <= int(label["text"][:-1]) <= 100)
            self.assertTrue(bar.place_info())
