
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
linear_predictions = []
baseline_predictions = []

print("\nMODEL COMPARISON: 2025-26")
print("=" * 60)

for course, data in courses.items():
    data.sort()

    train_data = [(year, value) for year, value in data if year < 2025]
    test_data = [(year, value) for year, value in data if year == 2025]

    if len(train_data) < 2 or not test_data:
        continue

    X_train = [[year] for year, value in train_data]
    y_train = [value for year, value in train_data]

    model = LinearRegression()
    model.fit(X_train, y_train)

    linear_prediction = model.predict([[2025]])[0]
    baseline_prediction = train_data[-1][1]
    actual = test_data[0][1]

    actual_values.append(actual)
    linear_predictions.append(linear_prediction)
    baseline_predictions.append(baseline_prediction)

    print(f"\n{course}")
    print(f"Actual: {actual:.2f}%")
    print(f"Linear Regression: {linear_prediction:.2f}%")
    print(f"Baseline: {baseline_prediction:.2f}%")

if actual_values:
    linear_mae = mean_absolute_error(actual_values, linear_predictions)
    baseline_mae = mean_absolute_error(actual_values, baseline_predictions)

    print("\n" + "=" * 60)
    print(f"Linear Regression MAE: {linear_mae:.2f}")
    print(f"Baseline MAE: {baseline_mae:.2f}")

    if linear_mae < baseline_mae:
        print("Result: Linear Regression performed better.")
    elif linear_mae > baseline_mae:
        print("Result: Baseline performed better.")
    else:
        print("Result: Both methods performed equally.")

cursor.close()
connection.close()
