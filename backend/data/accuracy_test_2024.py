
import re
from collections import defaultdict

from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error

try:
    from .db import get_connection
except ImportError:
    from db import get_connection


def get_year(academic_year):
    match = re.search(r"\d{4}", str(academic_year))
    return int(match.group()) if match else None


connection = get_connection()
cursor = connection.cursor(dictionary=True)

query = """
    SELECT c.course_name, p.academic_year, p.placement_percentage
    FROM placement_records p
    JOIN courses c ON p.course_id = c.course_id
    ORDER BY c.course_name, p.academic_year
"""

cursor.execute(query)
records = cursor.fetchall()

cursor.close()
connection.close()

course_data = defaultdict(list)

for row in records:
    year = get_year(row["academic_year"])

    if year is not None:
        course_data[row["course_name"]].append(
            (year, float(row["placement_percentage"]))
        )

actual_values = []
predicted_values = []

print("\nSECOND VALIDATION TEST: 2024-25")
print("=" * 55)

for course, data in course_data.items():
    train_data = [(year, value) for year, value in data if year < 2024]
    test_data = [(year, value) for year, value in data if year == 2024]

    if len(train_data) < 2 or not test_data:
        continue

    X_train = [[year] for year, value in train_data]
    y_train = [value for year, value in train_data]

    model = LinearRegression()
    model.fit(X_train, y_train)

    prediction = model.predict([[2024]])[0]
    actual = test_data[0][1]

    predicted_values.append(prediction)
    actual_values.append(actual)

    error = abs(prediction - actual)

    print(f"\n{course}")
    print(f"Predicted: {prediction:.2f}%")
    print(f"Actual:    {actual:.2f}%")
    print(f"Error:     {error:.2f} percentage points")

if actual_values:
    mae = mean_absolute_error(actual_values, predicted_values)

    print("\n" + "=" * 55)
    print(f"Courses tested: {len(actual_values)}")
    print(f"Linear Regression MAE: {mae:.2f} percentage points")
else:
    print("No suitable data found for validation.")
