

from db import get_connection
from sklearn.linear_model import LinearRegression
import re

connection = get_connection()
cursor = connection.cursor(dictionary=True)

query = """
SELECT
    c.course_name,
    p.academic_year,
    p.placement_percentage
FROM placement_records p
JOIN courses c ON p.course_id = c.course_id
ORDER BY c.course_name, p.academic_year
"""

cursor.execute(query)
records = cursor.fetchall()

courses = {}

for row in records:
    match = re.search(r"\d{4}", str(row["academic_year"]))

    if not match:
        continue

    year = int(match.group())
    percentage = float(row["placement_percentage"])

    courses.setdefault(row["course_name"], []).append(
        (year, percentage)
    )

print("\nACNJ UNIVERSITY")
print("PLACEMENT TREND AND 2026-27 PREDICTION")
print("=" * 65)

for course, data in courses.items():

    data.sort()

    if len(data) < 2:
        continue

    X = [[year] for year, percentage in data]
    y = [percentage for year, percentage in data]

    model = LinearRegression()
    model.fit(X, y)

    prediction = model.predict([[2026]])[0]
    prediction = max(0, min(100, prediction))

    latest_year, latest_actual = data[-1]

    trend = "Increasing" if model.coef_[0] > 0 else (
        "Decreasing" if model.coef_[0] < 0 else "Stable"
    )

    print(f"\nCourse: {course}")
    print(f"Latest Academic Year: {latest_year}-{str(latest_year + 1)[-2:]}")
    print(f"Latest Actual Placement: {latest_actual:.2f}%")
    print(f"Historical Trend: {trend}")
    print(f"2026-27 Predicted Placement: {prediction:.2f}%")

print("\n" + "=" * 65)
print("MODEL: Linear Regression")
print("INPUT: Historical course-wise placement percentages")
print("OUTPUT: Estimated placement percentage for 2026-27")
print("DISCLAIMER: Illustrative ML estimates, not guaranteed results.")
print("ACNJ University is a fictional project/demo institution.")

cursor.close()
connection.close()
