import json
import sys
from pathlib import Path

# Backend folder ko Python path mein add karna
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from db import get_connection

JSON_FILE = Path(__file__).resolve().parent / "college-data.json"

COURSE_IDS = {
    "Bachelor of Computer Applications (BCA)": 1,
    "Bachelor of Technology in Computer Science and Engineering (B.Tech CSE)": 2,
    "Master of Computer Applications (MCA)": 3,
    "Bachelor of Business Administration (BBA)": 4,
    "Master of Business Administration (MBA)": 5,
    "Bachelor of Commerce (B.Com)": 6,
    "Bachelor of Science in Mathematics (B.Sc Mathematics)": 7,
    "Bachelor of Science in Physics (B.Sc Physics)": 8,
    "Bachelor of Arts (B.A.)": 9,
}


def main():
    with JSON_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    records = data["placementRecords"]

    print("Total records:", len(records))
    print("\nCourse names found in JSON:")

    for name in sorted(set(record["course"] for record in records)):
        print(name)

    # Course names check
    missing_courses = [
        record["course"]
        for record in records
        if record["course"] not in COURSE_IDS
    ]

    if missing_courses:
        print("Course names not matching:", missing_courses)
        return

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("SELECT COUNT(*) FROM placement_records")
        existing_count = cursor.fetchone()[0]

        if existing_count > 0:
            print("Table already contains records. Import stopped.")
            return

        sql = """
        INSERT INTO placement_records (
            course_id,
            academic_year,
            eligible_students,
            students_placed,
            placement_percentage,
            highest_package,
            average_package,
            lowest_package,
            companies_visited,
            internships_count,
            top_recruiters,
            report_status
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        values = []

        for record in records:
            eligible = record["eligible"]
            placed = record["placed"]

            percentage = (
                round((placed / eligible) * 100, 2)
                if eligible else 0
            )

            values.append((
                COURSE_IDS[record["course"]],
                record["academicYear"],
                eligible,
                placed,
                percentage,
                record["highestLpa"],
                record["averageLpa"],
                record["lowestLpa"],
                record["companiesVisited"],
                record["internships"],
                json.dumps(record.get("topRecruiters", [])),
                "simulated"
            ))

        cursor.executemany(sql, values)
        connection.commit()

        print("Successfully imported:", cursor.rowcount, "records")

    except Exception as error:
        connection.rollback()
        print("Import failed:", error)

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    main()