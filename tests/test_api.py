import unittest
from pathlib import Path
from unittest.mock import patch

from backend.data.app import app


class FlaskApiTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()

    def test_existing_frontend_is_served(self):
        home = self.client.get("/")
        css = self.client.get("/styles.css")
        self.assertEqual(home.status_code, 200)
        self.assertIn(b"ACNJ University", home.data)
        self.assertEqual(css.status_code, 200)
        self.assertIn(b"font-family", css.data)
        home.close()
        css.close()

    def test_frontend_calls_flask_and_displays_chat_response(self):
        script = Path("frontend/chatbot.js").read_text(encoding="utf-8")
        self.assertIn("fetch('/api/chat'", script)
        self.assertIn("addMessage(result.data.answer, 'bot')", script)
        course_script = Path("frontend/courses.js").read_text(encoding="utf-8")
        self.assertIn("fetch('/api/courses')", course_script)

    @patch("backend.data.app._read_rows", return_value=[{"connected": 1}])
    def test_health(self, read_rows):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"ok": True, "data": {"service": "ACNJ Flask backend", "database": True}})
        read_rows.assert_called_once_with("SELECT 1 AS connected")

    @patch("backend.data.app.chatbot.get_courses", return_value=[{"course_name": "BCA"}])
    def test_courses(self, _get_courses):
        response = self.client.get("/api/courses")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["data"][0]["course_name"], "BCA")

    @patch("backend.data.app.chatbot.get_departments", return_value=[])
    def test_departments(self, _get_departments):
        self.assertEqual(self.client.get("/api/departments").json["data"], [])

    @patch("backend.data.app.chatbot.get_facilities", return_value=[])
    def test_facilities(self, _get_facilities):
        self.assertEqual(self.client.get("/api/facilities").json["data"], [])

    @patch("backend.data.app.chatbot.get_admissions", return_value=[])
    def test_admissions(self, get_admissions):
        response = self.client.get("/api/admissions?course=BCA")
        self.assertEqual(response.status_code, 200)
        get_admissions.assert_called_once_with("BCA")

    @patch("backend.data.app.chatbot.get_placement_summaries", return_value=[{"course_name": "BCA", "report_status": "Simulated"}])
    def test_placements_and_input_validation(self, get_placement_summaries):
        response = self.client.get("/api/placements?course=BCA&year=2025-26&status=demo")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["data"][0]["report_status"], "Simulated")
        get_placement_summaries.assert_called_once_with("BCA", "2025-26", "DEMO")
        self.assertEqual(self.client.get("/api/placements?year=bad").status_code, 400)
        self.assertEqual(self.client.get("/api/placements?status=unknown").status_code, 400)
        self.assertEqual(self.client.get("/api/placements?role=Developer").status_code, 400)

    @patch("backend.data.app.chatbot.answer_question", return_value="No placement records are available.")
    def test_chat(self, answer_question):
        response = self.client.post("/api/chat", json={"question": "placements", "session_id": "abc"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["data"]["answer"], "No placement records are available.")
        answer_question.assert_called_once_with("placements", "abc")

    def test_chat_rejects_invalid_inputs(self):
        self.assertEqual(self.client.post("/api/chat", data="plain").status_code, 415)
        self.assertEqual(self.client.post("/api/chat", json=[]).status_code, 400)
        self.assertEqual(self.client.post("/api/chat", json={"question": " "}).status_code, 400)

    def test_unknown_api_route_has_json_error(self):
        response = self.client.get("/api/missing")
        self.assertEqual(response.status_code, 404)
        self.assertFalse(response.json["ok"])


if __name__ == "__main__":
    unittest.main()
