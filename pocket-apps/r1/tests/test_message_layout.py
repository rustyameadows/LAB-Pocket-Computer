"""Long body and title text remain reachable through the physical controls."""
import unittest
from test_instruments import Screen
from fixture import Fixture
from messenger import Comms, Inbox, lines


class MessageLayoutTests(unittest.TestCase):
    def test_long_notice_title_and_body_scroll_through_last_word(self):
        services = Fixture(False)
        notice = {"key": "one", "sender": "Remote", "time": "12:00", "title": "W" * 55 + " End title",
                  "body": "Follow the survey instrument instructions in order. " * 3 + "Finished", "read": False}
        services.link.notices.append(notice)
        app = Inbox(services)
        app.input("a")
        seen = []
        for i in range(25):
            screen = Screen()
            app.draw(screen)
            seen.extend(screen.strings)
            app.input("down")
        self.assertIn("W" * 18, seen)
        self.assertTrue(any("End title" in s for s in seen))
        self.assertTrue(any("Finished" in s for s in seen))
        self.assertEqual(app.scroll, app.max_scroll)

    def test_thread_pages_keep_large_type_for_long_messages(self):
        services = Fixture(False)
        body = "The quick brown fox jumps over the lazy dog. " * 3 + "Final note."
        services.link.messages.append({"body": body, "out": False, "time": "10:00", "sender": "Desk"})
        app = Comms(services)
        screen = Screen()
        app.draw(screen)
        pages = app.pages
        self.assertGreater(pages, 1)
        for _ in range(pages - 1):
            app.input("right")
            app.draw(screen)
        self.assertTrue(any("note." in s for s in screen.strings))
        app.input("right")
        self.assertEqual(app.body_page, 0)

    def test_wrapping_preserves_empty_paragraph(self):
        self.assertEqual(lines(Screen(), "First\n\nSecond", 100, 1), ["First", "", "Second"])
