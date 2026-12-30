"""Deterministic ACNJ answers backed only by the existing MySQL tables."""

import re
from decimal import Decimal
from sklearn.linear_model import LinearRegression
from pathlib import Path
import joblib
# Load the locally trained ML intent model
DATA_DIR = Path(__file__).resolve().parent
MODEL_PATH = DATA_DIR / "intent_model.joblib"

intent_model = joblib.load(MODEL_PATH)


def predict_intent(question):
    """Predict the user's question category using the trained ML model."""
    probabilities = intent_model.predict_proba([question])[0]
    best_index = probabilities.argmax()
    confidence = probabilities[best_index]

    if confidence < 0.35:
        return None

    return intent_model.classes_[best_index]
if __package__:
    from .db import get_connection
else:  # Supports the existing `python backend/data/app.py` launcher.
    from db import get_connection


COURSE_ALIASES = {
    "bca": "Bachelor of Computer Applications (BCA)",
    "b.tech cse": "Bachelor of Technology in Computer Science and Engineering (B.Tech CSE)",
    "btech cse": "Bachelor of Technology in Computer Science and Engineering (B.Tech CSE)",
    "cse": "Bachelor of Technology in Computer Science and Engineering (B.Tech CSE)",
    "b.tech": "Bachelor of Technology in Computer Science and Engineering (B.Tech CSE)",
    "mca": "Master of Computer Applications (MCA)",
    "bba": "Bachelor of Business Administration (BBA)",
    "mba": "Master of Business Administration (MBA)",
    "b.com": "Bachelor of Commerce (B.Com)",
    "bcom": "Bachelor of Commerce (B.Com)",
    "b.sc mathematics": "Bachelor of Science in Mathematics (B.Sc Mathematics)",
    "bsc mathematics": "Bachelor of Science in Mathematics (B.Sc Mathematics)",
    "b.sc physics": "Bachelor of Science in Physics (B.Sc Physics)",
    "bsc physics": "Bachelor of Science in Physics (B.Sc Physics)",
    "b.a.": "Bachelor of Arts (B.A.)",
    "ba": "Bachelor of Arts (B.A.)",
}

PLACEMENT_WORDS = ("placement", "placements", "placed", "students", "eligible", "percentage", "job", "jobs", "salary", "highest", "average", "lowest", "package", "packages", "lpa", "internship", "internships", "recruiter", "recruiters", "career", "companies")
PLACEMENT_STOP_WORDS = {
    "acnj", "university", "college", "demo", "only", "sample", "placement", "placements", "placed",
    "job", "jobs", "salary", "package", "packages", "lpa", "internship",
    "internships", "recruiter", "recruiters", "career", "companies", "company",
    "tell", "me", "about", "the", "at", "for", "in", "what", "where", "which",
    "are", "is", "of", "and", "any", "available", "show", "list", "find",
    "details", "detail", "data", "record", "records", "status", "rate", "rates",
    "information", "info", "please", "year", "role", "course", "courses", "give",
    "can", "could", "was", "were", "last", "latest", "most", "percentage", "visited",
}
FEE_WORDS = ("fee", "fees", "tuition", "cost", "semester fee", "sem fee", "payable", "shulk")
ADMISSION_WORDS = ("admission", "apply", "application", "eligibility", "eligible", "documents", "deadline", "intake")
FACILITY_WORDS = ("hostel", "library", "laboratory", "laboratories", "lab", "sports", "cafeteria", "transport", "wifi", "wi-fi", "facility", "facilities", "campus life")


def _normalise(value):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", value.casefold())).strip()


def _has_any(text, words):
    return any(re.search(r"\b" + re.escape(word) + r"\b", text) for word in words)


def _course_name(text):
    # Prefer longer aliases so "b.tech cse" wins before "b.tech".
    for alias, name in sorted(COURSE_ALIASES.items(), key=lambda item: len(item[0]), reverse=True):
        normal_alias = _normalise(alias)
        if f" {normal_alias} " in f" {text} ":
            return name
    return None


def _unknown_placement_course(text, course_name):
    if course_name:
        return None
    patterns = (
        r"\b(?:show|for|in)\s+([a-z0-9]+)\s+placements?\b",
        r"\bplacements?\s+(?:details\s+)?(?:for|in)\s+([a-z0-9]+)\b",
    )
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(1)
    return None


def _money(value):
    if value is None:
        return "not listed"
    return "₹{:,.2f}".format(Decimal(value))


def best_value(value):
    return str(value)

def _recruiter_names(value):
    if not value:
        return "Not listed"
    names = re.sub(r"(?i)^\s*demo only\s*:\s*", "", value.strip())
    names = re.sub(r"(?i)\s*\(fictional test names\)\s*", "", names).strip(" ,;")
    return names or "Not listed"


def _dict_rows(cursor, sql, params=()):
    cursor.execute(sql, params)
    return cursor.fetchall()


def get_courses():
    connection = get_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        try:
            return _dict_rows(cursor, """
                SELECT c.course_id, c.course_name, c.course_level, c.duration,
                       c.eligibility, c.description, d.department_name,
                       f.tuition_fee, f.admission_fee, f.examination_fee,
                       f.other_fee, f.academic_year
                FROM courses c
                LEFT JOIN departments d ON d.department_id = c.department_id
                LEFT JOIN fees f ON f.course_id = c.course_id
                    AND f.academic_year = (
                        SELECT MAX(f2.academic_year) FROM fees f2 WHERE f2.course_id = c.course_id
                    )
                ORDER BY c.course_id
            """)
        finally:
            cursor.close()
    finally:
        connection.close()


def get_departments():
    connection = get_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        try:
            return _dict_rows(cursor, """
                SELECT department_id, department_name, description, hod_name, contact_email
                FROM departments ORDER BY department_id
            """)
        finally:
            cursor.close()
    finally:
        connection.close()


def get_placement_summaries(course_name=None, academic_year=None, record_status=None):
    """Read the legacy course-level summary table without altering its rows."""
    connection = get_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        try:
            sql = """
                SELECT c.course_name, p.academic_year, p.eligible_students,
                       p.students_placed, p.placement_percentage, p.highest_package,
                       p.average_package, p.lowest_package, p.companies_visited,
                       p.internships_count, p.top_recruiters, p.report_status
                FROM placement_records p
                JOIN courses c ON c.course_id = p.course_id
                WHERE 1=1
            """
            params = []
            if course_name:
                sql += " AND c.course_name = %s"
                params.append(course_name)
            if academic_year:
                sql += " AND p.academic_year = %s"
                params.append(academic_year)
            if record_status == "DEMO":
                sql += " AND p.report_status = %s"
                params.append("Simulated")
            elif record_status == "VERIFIED":
                sql += " AND p.report_status = %s"
                params.append("Verified")
            sql += " ORDER BY p.academic_year DESC, c.course_name"
            return _dict_rows(cursor, sql, tuple(params))
        finally:
            cursor.close()
    finally:
        connection.close()

def predict_course_placement(course_name):
    connection = get_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        try:
            rows = _dict_rows(cursor, """
                SELECT p.academic_year, p.placement_percentage
                FROM placement_records p
                JOIN courses c ON c.course_id = p.course_id
                WHERE c.course_name = %s
                ORDER BY p.academic_year
            """, (course_name,))

            if len(rows) < 2:
                return None

            years = [
                int(re.search(r"\d{4}", row["academic_year"]).group())
                for row in rows
            ]
            percentages = [
                float(row["placement_percentage"]) for row in rows
            ]

            model = LinearRegression()
            model.fit([[year] for year in years], percentages)

            prediction = model.predict([[2026]])[0]
            prediction = max(0, min(100, prediction))

            return {
                "latest_year": rows[-1]["academic_year"],
                "latest_percentage": percentages[-1],
                "predicted_percentage": prediction
            }
        finally:
            cursor.close()
    finally:
        connection.close()

def get_facilities():
    connection = get_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        try:
            return _dict_rows(cursor, """
                SELECT facility_id, facility_name, description, availability, location
                FROM facilities ORDER BY facility_id
            """)
        finally:
            cursor.close()
    finally:
        connection.close()


def get_admissions(course_name=None):
    connection = get_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        try:
            sql = """
                SELECT c.course_name, c.eligibility, a.admission_process,
                       a.required_documents, a.selection_process,
                       a.application_start_date, a.application_end_date
                FROM admissions a
                JOIN courses c ON c.course_id = a.course_id
            """
            params = ()
            if course_name:
                sql += " WHERE c.course_name = %s"
                params = (course_name,)
            sql += " ORDER BY c.course_id"
            return _dict_rows(cursor, sql, params)
        finally:
            cursor.close()
    finally:
        connection.close()


def _answer_from_rows(cursor, question):

    text = _normalise(question)
    course_name = _course_name(text)
    predicted_intent = predict_intent(question)
    if text in {"hi", "hello", "hey", "good morning", "good afternoon", "good evening"}:
        return "Hello! Welcome to ACNJ University. How can I help you today?"

    
    asks_placement = predicted_intent == "placements" or _has_any(text, PLACEMENT_WORDS)

    asks_fees = _has_any(text, FEE_WORDS)

    asks_admission = _has_any(text, ADMISSION_WORDS)

    
    if asks_placement:
        unknown_course = _unknown_placement_course(text, course_name)
        if unknown_course:
            return f"I couldn't match '{unknown_course}' to a course. Please check the course name and try again."

                # Course-wise ML placement prediction
        if _has_any(text, ("predict", "prediction", "forecast", "estimate")):
            if not course_name:
                return "Please mention a course name, such as BCA, BBA, MCA, or MBA, for placement prediction."

            prediction = predict_course_placement(course_name)

            if not prediction:
                return "Not enough historical placement data to make a prediction."

            return (
                f"2026-27 Placement Prediction for {course_name}:\n"
                f"- Latest Actual Placement ({prediction['latest_year']}): "
                f"{prediction['latest_percentage']:.2f}%\n"
                f"- Predicted Placement: "
                f"{prediction['predicted_percentage']:.2f}%\n"
                "- Model: Linear Regression\n"
                "Note: This is an illustrative ML estimate based on historical demo data, not a guaranteed result."
            )
        year_match = re.search(r"\b(20\d{2}\s*[-/]\s*(?:20)?\d{2})\b", question)
        year = re.sub(r"\s+", "", year_match.group(1)) if year_match else None
        if _has_any(text, ("predict", "prediction", "forecast", "estimate")):
            if not course_name:
                return "Please mention a course name, such as BCA, BBA, MCA, or MBA, for placement prediction."

            prediction = predict_course_placement(course_name)

            if not prediction:
                return "Not enough historical placement data to make a prediction."

            return (
                f"2026-27 Placement Prediction for {course_name}:\n"
                f"- Latest Actual Placement ({prediction['latest_year']}): "
                f"{prediction['latest_percentage']:.2f}%\n"
                f"- Predicted Placement: "
                f"{prediction['predicted_percentage']:.2f}%\n"
                "- Model: Linear Regression\n"
                "Note: This is an illustrative ML estimate based on historical demo data, not a guaranteed result."
            )
        summaries = get_placement_summaries(course_name, year)

        if not summaries:
            target = f" for {course_name}" if course_name else ""
            target += f" in {year}" if year else ""
            return f"I couldn't find placement details{target}."

        if not year:
            latest_year = summaries[0]["academic_year"]
            summaries = [
                row for row in summaries
                if row["academic_year"] == latest_year
            ]

        def course_label(row):
            return "CSE" if "B.Tech CSE" in row["course_name"] else row["course_name"]

        if _has_any(text, ("highest", "maximum", "max")):
            valid_rows = [row for row in summaries if row["highest_package"] is not None]
            if not valid_rows:
                return "Highest package information is not available."

            best = max(valid_rows, key=lambda row: Decimal(str(row["highest_package"])))
            return (
                f"Highest placement package ({best['academic_year']}):\n"
                f"- Course: {course_label(best)}\n"
                f"- Highest Package: {_money(best['highest_package'])} LPA\n"
                "Note: This is illustrative demo data, not a verified university result."
            )

        if _has_any(text, ("average", "mean")) and _has_any(text, ("package", "salary", "lpa")):
            lines = ["Average placement packages:"]
            for row in summaries:
                lines.append(f"- {course_label(row)}: {_money(row['average_package'])} LPA")
            lines.append("Note: These figures are illustrative demo data.")
            return "\n".join(lines)

        if _has_any(text, ("lowest", "minimum")):
            valid_rows = [row for row in summaries if row["lowest_package"] is not None]
            if not valid_rows:
                return "Lowest package information is not available."

            lowest = min(valid_rows, key=lambda row: Decimal(str(row["lowest_package"])))
            return (
                f"Lowest placement package ({lowest['academic_year']}):\n"
                f"- Course: {course_label(lowest)}\n"
                f"- Lowest Package: {_money(lowest['lowest_package'])} LPA\n"
                "Note: This is illustrative demo data."
            )

        if _has_any(text, ("percentage", "percent", "rate")):
            lines = ["Placement percentages:"]
            for row in summaries:
                lines.append(f"- {course_label(row)}: {row['placement_percentage']}%")
            lines.append("Note: These figures are illustrative demo data.")
            return "\n".join(lines)

        if _has_any(text, ("companies", "company", "recruiters", "recruiter")):
            lines = ["Company visit information:"]
            for row in summaries:
                count = row["companies_visited"]
                recruiters = _recruiter_names(row["top_recruiters"])
                lines.append(
                    f"- {course_label(row)}: "
                    f"{count if count is not None else 'Not listed'} companies visited; "
                    f"Recruiter names: {recruiters}"
                )
            lines.append("Note: Company counts are illustrative demo data.")
            return "\n".join(lines)

        lines = []
        for row in summaries:
            lines.append(f"Placement details for {course_label(row)} ({row['academic_year']}):")
            lines.append(f"- Placement Percentage: {row['placement_percentage']}%")
            lines.append(f"- Students Placed: {row['students_placed']} of {row['eligible_students']} eligible")
            lines.append(f"- Highest Package: {_money(row['highest_package'])} LPA")
            lines.append(f"- Average Package: {_money(row['average_package'])} LPA")
            lines.append(f"- Lowest Package: {_money(row['lowest_package'])} LPA")
            lines.append(f"- Top Recruiters: {_recruiter_names(row['top_recruiters'])}")
            lines.append(f"- Companies Visited: {row['companies_visited']}")
            lines.append(f"- Internships: {row['internships_count']}")
            lines.append("")

        lines.append("Note: These figures are illustrative and have not been verified as university results.")
        return "\n".join(lines)


    if asks_fees:
        asks_semester = _has_any(text, ("semester", "sem", "term"))
        asks_admission_fee = _has_any(text, ("admission", "admission fee"))
        asks_tuition = _has_any(text, ("tuition",))

        sql = """
            SELECT c.course_name, f.tuition_fee, f.admission_fee, f.examination_fee,
                   f.other_fee, f.academic_year
            FROM fees f JOIN courses c ON c.course_id = f.course_id
            WHERE f.academic_year = (
                SELECT MAX(f2.academic_year) FROM fees f2 WHERE f2.course_id = f.course_id
            )
        """

        params = []
        year_match = re.search(r"\b(20\d{2})\s*[-/]\s*(20\d{2}|\d{2})\b", question)

        if year_match:
            sql += " AND f.academic_year = %s"
            params.append(f"{year_match.group(1)}-{year_match.group(2)}")

        if course_name:
            sql += " AND c.course_name = %s"
            params.append(course_name)

        sql += " ORDER BY c.course_id"
        rows = _dict_rows(cursor, sql, tuple(params))

        if not rows:
            return "I couldn't find fee details matching that question."

        if asks_admission_fee:
            lines = ["Admission fees:"]
            for row in rows:
                lines.append(f"- {row['course_name']} ({row['academic_year']}): {_money(row['admission_fee'])}")

        elif asks_tuition:
            lines = ["Tuition fees:"]
            for row in rows:
                lines.append(f"- {row['course_name']} ({row['academic_year']}): {_money(row['tuition_fee'])} per year")

        else:
            lines = ["Annual course fees:"]
            for row in rows:
                total = sum((Decimal(row[key] or 0) for key in ("tuition_fee", "admission_fee", "examination_fee", "other_fee")), Decimal(0))
                lines.append(f"- {row['course_name']} ({row['academic_year']}): tuition {_money(row['tuition_fee'])}, admission {_money(row['admission_fee'])}, examination {_money(row['examination_fee'])}, other {_money(row['other_fee'])}; listed total {_money(total)}.")

        lines.append("Note: These illustrative amounts aren't confirmed as ACNJ's official fee schedule. Please check with Admissions.")

        if asks_semester:
            lines.append("Note: Semester-wise amounts aren't listed; these are annual fee figures.")

        return "\n".join(lines)


    if asks_admission:
        rows = get_admissions(course_name)
        if not rows:
            return "I couldn't find admission details matching that question."
        lines = ["Admission information:"]
        for row in rows:
            lines.append(f"• {row['course_name']}: {row['admission_process']} Eligibility: {row['eligibility']} Required documents: {row['required_documents']} Selection: {row['selection_process']} Application dates: {row['application_start_date'] or 'not listed'} to {row['application_end_date'] or 'not listed'}.")
        if _has_any(text, ("exam", "examination", "result")):
            lines.append("Examination dates and results aren't available here.")
        return "\n".join(lines)

    if _has_any(text, ("faculty", "teacher", "professor", "staff", "mentor", "hod")):
        rows = _dict_rows(cursor, "SELECT department_name, hod_name FROM departments WHERE hod_name IS NOT NULL ORDER BY department_id")
        if not rows:
            return "I couldn't find department head details right now."
        return "Department heads (a teaching staff list is not available):\n" + "\n".join(f"• {row['department_name']}: {row['hod_name']}" for row in rows)

    if predicted_intent == "facilities" or _has_any(text, FACILITY_WORDS):
        rows = get_facilities()
        selected = [row for row in rows if any(word in _normalise(row["facility_name"] + " " + row["description"]) for word in text.split() if len(word) > 2)]
        rows = selected or rows
        if not rows:
            return "I couldn't find campus facility details right now."
        return "Campus facilities:\n" + "\n".join(f"• {row['facility_name']} ({row['availability']}, {row['location']}): {row['description']}" for row in rows)

    if predicted_intent == "courses" or course_name:
        rows = _dict_rows(cursor, """
            SELECT c.course_name, c.course_level, c.duration, c.eligibility,
                   c.description, d.department_name
            FROM courses c LEFT JOIN departments d ON d.department_id = c.department_id
            WHERE c.course_name = %s LIMIT 1
        """, (course_name,))
        if not rows:
            return "That course isn't listed."
        row = rows[0]
        return f"{row['course_name']} ({row['course_level']}, {row['duration']})\nDepartment: {row['department_name'] or 'not listed'}\nEligibility: {row['eligibility'] or 'not listed'}\nAbout: {row['description'] or 'not listed'}"

    if predicted_intent == "departments" or _has_any(text, ("department", "departments")):
        rows = get_departments()
        return "Departments at ACNJ:\n" + "\n".join(f"• {row['department_name']}" for row in rows) if rows else "I couldn't find department details right now."

    if _has_any(text, ("course", "courses", "program", "programs", "programme", "programmes", "degree")):
        rows = _dict_rows(cursor, "SELECT course_name, course_level, duration FROM courses ORDER BY course_id")
        return "Courses listed by ACNJ:\n" + "\n".join(f"• {row['course_name']} ({row['course_level']}, {row['duration']})" for row in rows) if rows else "I couldn't find course details right now."

    if predicted_intent == "contact" or _has_any(text, ("contact", "phone", "email", "address", "location", "university", "college", "founded", "established")):
        rows = _dict_rows(cursor, "SELECT university_name, description, address, phone, email, website, established_year FROM university_info ORDER BY university_id LIMIT 1")
        if not rows:
            return "University contact details aren't available right now."
        row = rows[0]
        return f"{row['university_name']}\n{row['description'] or ''}\nAddress: {row['address'] or 'not listed'}\nPhone: {row['phone'] or 'not listed'}\nEmail: {row['email'] or 'not listed'}\nWebsite: {row['website'] or 'not listed'}\nEstablished: {row['established_year'] or 'not listed'}"

    if _has_any(text, ("exam", "examination", "result", "syllabus", "subject", "subjects", "curriculum")):
        return "I don't have examination dates, results, or syllabus details to share."

    # Search the existing FAQ table. Escape SQL wildcards so user text stays a literal search term.
    return "I can help with ACNJ University enquiries. Please ask me about courses, fees, admissions, placements, departments, facilities, or contact details."

def answer_question(question, session_id=""):
    """Answer and record one question using the existing read tables and chat_history."""
    connection = get_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        try:
            answer = _answer_from_rows(cursor, question)
            cursor.execute(
                "INSERT INTO chat_history (session_id, question, answer) VALUES (%s, %s, %s)",
                (session_id[:100] or "web-session", question[:2000], answer[:10000]),
            )
            connection.commit()
            return answer
        finally:
            cursor.close()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
