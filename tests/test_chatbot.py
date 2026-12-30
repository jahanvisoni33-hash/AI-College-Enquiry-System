import unittest
from decimal import Decimal
from unittest.mock import patch

from backend.data import chatbot


class FakeCursor:
    def __init__(self, responses):
        self.responses = responses
        self.executed = []
        self._rows = []

    def execute(self, sql, params=()):
        self.executed.append((sql, params))
        self._rows = self.responses(sql, params)

    def fetchall(self):
        return self._rows

    def close(self):
        pass


class FakeConnection:
    def __init__(self, cursor):
        self.test_cursor = cursor
        self.committed = False
        self.rolled_back = False

    def cursor(self, dictionary=False):
        return self.test_cursor

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True

    def close(self):
        pass


class ChatbotTests(unittest.TestCase):
    def test_no_placement_rows_get_a_plain_clear_response(self):
        cursor = FakeCursor(lambda _sql, _params: [])
        connection = FakeConnection(cursor)
        with patch.object(chatbot, "get_connection", return_value=connection), patch.object(chatbot, "get_placement_summaries", return_value=[]):
            answer = chatbot.answer_question("Tell me about placements", "test-session")
        self.assertIn("I couldn't find placement details", answer)
        self.assertNotIn("database", answer.casefold())
        self.assertNotIn("demo data", answer.casefold())
        self.assertNotIn("couldn't find the answer for placement question", answer)
        self.assertTrue(connection.committed)
        self.assertIn("INSERT INTO chat_history", cursor.executed[-1][0])

    def test_placement_summary_is_natural_and_keeps_a_brief_accuracy_note(self):
        rows = [{
            "course_name": "Bachelor of Computer Applications (BCA)",
            "academic_year": "2025-26", "eligible_students": 8, "students_placed": 5,
            "placement_percentage": Decimal("62.50"), "highest_package": Decimal("4.50"),
            "average_package": Decimal("3.40"), "lowest_package": Decimal("2.50"),
            "companies_visited": 2, "internships_count": 3,
            "top_recruiters": "DEMO ONLY: Sample Support Services", "report_status": "Simulated",
        }]
        with patch.object(chatbot, "get_placement_summaries", return_value=rows):
            # No write is needed to validate the read formatter.
            cursor = FakeCursor(lambda _sql, _params: [])
            connection = FakeConnection(cursor)
            with patch.object(chatbot, "get_connection", return_value=connection):
                answer = chatbot.answer_question("BCA placement 2025-26")
        self.assertIn("Placement details for Bachelor of Computer Applications (BCA)", answer)
        self.assertIn("62.50%", answer)
        self.assertIn("5 of 8 eligible", answer)
        self.assertIn("\u20b94.50 LPA", answer)
        self.assertIn("- Top Recruiters: Sample Support Services", answer)
        self.assertIn("illustrative", answer)
        self.assertIn("not been verified", answer)
        self.assertNotIn("database", answer.casefold())
        self.assertNotIn("demo data", answer.casefold())

    def test_placement_summary_sql_filters_are_parameterized(self):
        cursor = FakeCursor(lambda _sql, _params: [])
        connection = FakeConnection(cursor)
        with patch.object(chatbot, "get_connection", return_value=connection):
            chatbot.get_placement_summaries("BCA", "2025-26")
        query, params = cursor.executed[0]
        self.assertIn("FROM placement_records p", query)
        self.assertIn("p.academic_year = %s", query)
        self.assertIn("c.course_name = %s", query)
        self.assertEqual(params, ("BCA", "2025-26"))

    def test_migration_is_non_destructive_and_marks_demo_rows(self):
        from pathlib import Path

        migration = Path("database/migrations/20261029_add_placement_opportunities.sql").read_text(encoding="utf-8")
        self.assertIn("CREATE TABLE IF NOT EXISTS `placement_opportunities`", migration)
        self.assertNotIn("DROP TABLE", migration.upper())
        self.assertIn("'DEMO'", migration)
        self.assertIn("NOT EXISTS", migration.upper())
        for column in ("company_name", "job_role", "eligibility", "package_lpa", "location", "placement_year"):
            self.assertIn(column, migration)

    def test_summary_seed_is_non_destructive_and_repeat_safe(self):
        from pathlib import Path

        seed = Path("database/placement_seed.sql").read_text(encoding="utf-8")
        self.assertNotIn("DROP TABLE", seed.upper())
        self.assertIn("@acnj_placement_seed_allowed", seed)
        self.assertIn("NOT EXISTS", seed.upper())
        self.assertEqual(seed.count("'Simulated'"), 3)
        self.assertIn("DEMO ONLY", seed)
        self.assertIn("FROM `courses` c", seed)

    def test_unknown_course_name_does_not_return_unfiltered_placement_rows(self):
        cursor = FakeCursor(lambda _sql, _params: [])
        connection = FakeConnection(cursor)
        with patch.object(chatbot, "get_connection", return_value=connection), patch.object(chatbot, "get_placement_summaries") as read_placements:
            answer = chatbot.answer_question("Show XYZ placements")
        self.assertIn("couldn't match 'xyz' to a course", answer)
        read_placements.assert_not_called()

    def test_cse_alias_returns_cse_placement_summary(self):
        rows = [{
            "course_name": "Bachelor of Technology in Computer Science and Engineering (B.Tech CSE)",
            "academic_year": "2025-26", "eligible_students": 10, "students_placed": 7,
            "placement_percentage": Decimal("70.00"), "highest_package": Decimal("6.00"),
            "average_package": Decimal("4.20"), "lowest_package": Decimal("3.00"),
            "companies_visited": 3, "internships_count": 4,
            "top_recruiters": "DEMO ONLY: Sample Software Co.", "report_status": "Simulated",
        }]
        with patch.object(chatbot, "get_placement_summaries", return_value=rows):
            cursor = FakeCursor(lambda _sql, _params: [])
            connection = FakeConnection(cursor)
            with patch.object(chatbot, "get_connection", return_value=connection):
                answer = chatbot.answer_question("Show CSE placement details")
        self.assertIn("70.00%", answer)
        self.assertIn("Placement details for CSE (2025-26)", answer)
        self.assertIn("- Students Placed: 7 of 10 eligible", answer)
        self.assertIn("not been verified", answer)

    def test_other_empty_answers_avoid_internal_database_wording(self):
        with patch.object(chatbot, "get_departments", return_value=[]):
            cursor = FakeCursor(lambda _sql, _params: [])
            connection = FakeConnection(cursor)
            with patch.object(chatbot, "get_connection", return_value=connection):
                answer = chatbot.answer_question("What departments are there?")
        self.assertEqual(answer, "I couldn't find department details right now.")

    def test_fees_use_parameterized_course_lookup(self):
        def responses(sql, _params):
            if "FROM fees f JOIN courses c" in sql:
                return [{
                    "course_name": "Bachelor of Computer Applications (BCA)",
                    "tuition_fee": Decimal("60000"), "admission_fee": Decimal("5000"),
                    "examination_fee": Decimal("3000"), "other_fee": Decimal("2000"),
                    "academic_year": "2026-27",
                }]
            return []

        cursor = FakeCursor(responses)
        connection = FakeConnection(cursor)
        with patch.object(chatbot, "get_connection", return_value=connection):
            answer = chatbot.answer_question("BCA fees")
        self.assertIn("listed total ₹70,000", answer)
        fee_query = next((query, params) for query, params in cursor.executed if "FROM fees f JOIN courses c" in query)
        self.assertIn("c.course_name = %s", fee_query[0])
        self.assertEqual(fee_query[1], ("Bachelor of Computer Applications (BCA)",))

    def test_semester_fee_question_uses_annual_table_and_explains_limit(self):
        def responses(sql, _params):
            if "FROM fees f JOIN courses c" in sql:
                return [{
                    "course_name": "Bachelor of Technology in Computer Science and Engineering (B.Tech CSE)",
                    "academic_year": "2026-27", "tuition_fee": Decimal("110000"),
                    "admission_fee": Decimal("7500"), "examination_fee": Decimal("4000"),
                    "other_fee": Decimal("3000"),
                }]
            return []

        cursor = FakeCursor(responses)
        connection = FakeConnection(cursor)
        with patch.object(chatbot, "get_connection", return_value=connection):
            answer = chatbot.answer_question("B.Tech CSE semester 1 fee")
        self.assertIn("Annual course fees", answer)
        self.assertIn("listed total", answer)
        self.assertIn("Semester-wise amounts aren't listed", answer)
        self.assertIn("aren't confirmed as ACNJ's official fee schedule", answer)
        self.assertNotIn("database", answer.casefold())

    def test_admission_and_tuition_fee_questions_return_the_requested_amount(self):
        row = {
            "course_name": "Bachelor of Technology in Computer Science and Engineering (B.Tech CSE)",
            "academic_year": "2026-27", "tuition_fee": Decimal("110000"),
            "admission_fee": Decimal("7500"), "examination_fee": Decimal("4000"),
            "other_fee": Decimal("3000"),
        }
        with patch.object(chatbot, "_dict_rows", return_value=[row]):
            cursor = FakeCursor(lambda _sql, _params: [])
            admission = chatbot._answer_from_rows(cursor, "What is the CSE admission fee?")
            tuition = chatbot._answer_from_rows(cursor, "What is the CSE tuition fee?")
        self.assertIn("Admission fees:", admission)
        self.assertIn("₹7,500.00", admission)
        self.assertIn("illustrative amounts", admission)
        self.assertNotIn("tuition", admission.casefold())
        self.assertIn("Tuition fees:", tuition)
        self.assertIn("₹110,000.00", tuition)


if __name__ == "__main__":
    unittest.main()
