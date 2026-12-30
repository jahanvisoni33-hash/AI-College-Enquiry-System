
import re
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error

try:
    from .db import get_connection
except ImportError:
    from db import get_connection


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
    year = int(re.search(r"\d{4}", row["academic_year"]).group())
    courses.setdefault(row["course_name"], []).append(
        (year, float(row["placement_percentage"]))
    )

actual_values = []
predicted_values = []

print("\nPLACEMENT MODEL ACCURACY TEST")
print("=" * 55)

for course, data in courses.items():
    train_data = [(year, value) for year, value in data if year < 2025]
    test_data = [(year, value) for year, value in data if year == 2025]

    if len(train_data) < 2 or not test_data:
        continue

    X_train = [[year] for year, value in train_data]
    y_train = [value for year, value in train_data]

    model = LinearRegression()
    model.fit(X_train, y_train)

    prediction = model.predict([[2025]])[0]
    actual = test_data[0][1]

    actual_values.append(actual)
    predicted_values.append(prediction)

    print(f"\nCourse: {course}")
    print(f"Predicted: {prediction:.2f}%")
    print(f"Actual: {actual:.2f}%")
    print(f"Error: {abs(actual - prediction):.2f} percentage points")

if actual_values:
    mae = mean_absolute_error(actual_values, predicted_values)

    print("\n" + "=" * 55)
    print(f"Mean Absolute Error: {mae:.2f} percentage points")
    print(f"Courses Tested: {len(actual_values)}")
else:
    print("Not enough historical data.")

cursor.close()
connection.close()
