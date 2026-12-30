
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
lr_predictions = []
baseline_predictions = []

print("\nCOMBINED WALK-FORWARD VALIDATION")
print("=" * 55)

for course, data in course_data.items():

    for test_year in [2024, 2025]:

        train_data = [
            (year, value)
            for year, value in data
            if year < test_year
        ]

        test_data = [
            (year, value)
            for year, value in data
            if year == test_year
        ]

        if len(train_data) < 2 or not test_data:
            continue

        X_train = [[year] for year, value in train_data]
        y_train = [value for year, value in train_data]

        model = LinearRegression()
        model.fit(X_train, y_train)

        lr_prediction = model.predict([[test_year]])[0]
        actual = test_data[0][1]

        # Baseline: use the most recent previous year's value
        baseline_prediction = train_data[-1][1]

        actual_values.append(actual)
        lr_predictions.append(lr_prediction)
        baseline_predictions.append(baseline_prediction)

        print(
            f"{course} | {test_year}: "
            f"Actual={actual:.2f}% | "
            f"LR={lr_prediction:.2f}% | "
            f"Baseline={baseline_prediction:.2f}%"
        )

if actual_values:
    lr_mae = mean_absolute_error(
        actual_values, lr_predictions
    )

    baseline_mae = mean_absolute_error(
        actual_values, baseline_predictions
    )

    print("\n" + "=" * 55)
    print(f"Total predictions tested: {len(actual_values)}")
    print(f"Linear Regression MAE: {lr_mae:.2f} percentage points")
    print(f"Baseline MAE: {baseline_mae:.2f} percentage points")

    if lr_mae < baseline_mae:
        print("Result: Linear Regression performed better.")
    elif lr_mae > baseline_mae:
        print("Result: Baseline performed better.")
    else:
        print("Result: Both methods performed equally.")
else:
    print("No suitable data found.")
