"""
Run all tests and generate comprehensive test results CSV
"""
import subprocess
import csv
import json
from datetime import datetime


def run_pytest_with_json():
    """Run pytest and capture results as JSON"""
    cmd = [
        "python", "-m", "pytest",
        "tests/",
        "-v",
        "--json-report",
        "--json-report-file=test_results.json",
        "--tb=short",
        "-x"  # Stop on first failure to avoid hanging
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        print(result.stdout)
        print(result.stderr)
        return result.returncode
    except subprocess.TimeoutExpired:
        print("Tests timed out after 120 seconds")
        return -1


def parse_test_results():
    """Parse pytest JSON report and create CSV"""
    try:
        with open("test_results.json", "r") as f:
            data = json.load(f)
    except FileNotFoundError:
        print("test_results.json not found - tests may have failed to run")
        return

    # Prepare CSV data
    csv_data = []
    test_id = 1

    tests = data.get("tests", [])

    for test in tests:
        test_name = test.get("nodeid", "").split("::")[-1]
        test_class = "::".join(test.get("nodeid", "").split("::")[1:-1]) if "::" in test.get("nodeid", "") else "N/A"
        test_function = test_name
        outcome = test.get("outcome", "unknown").upper()

        duration_ms = test.get("duration", 0) * 1000  # Convert to milliseconds

        # Determine expected vs actual result
        if outcome == "PASSED":
            status = "PASSED"
            expected = "PASS"
            actual = "PASS"
        elif outcome == "FAILED":
            status = "FAILED"
            expected = "PASS"
            failure_msg = test.get("call", {}).get("longrepr", "")
            if isinstance(failure_msg, str):
                actual = f"FAIL - {failure_msg[:100]}"
            else:
                actual = "FAIL"
        elif outcome == "SKIPPED":
            status = "SKIPPED"
            expected = "SKIP"
            actual = "SKIP"
        else:
            status = "ERROR"
            expected = "PASS"
            actual = f"ERROR - {outcome}"

        csv_data.append({
            "Test Case ID": f"T{test_id:03d}",
            "Test Function": test_function,
            "Test Class": test_class,
            "Status": status,
            "Expected Result": expected,
            "Actual Result": actual,
            "Duration (ms)": f"{duration_ms:.2f}"
        })

        test_id += 1

    # Write CSV
    if csv_data:
        with open("test_results.csv", "w", newline="") as f:
            fieldnames = ["Test Case ID", "Test Function", "Test Class", "Status", "Expected Result", "Actual Result", "Duration (ms)"]
            writer = csv.DictWriter(f, fieldnames=fieldnames)

            writer.writeheader()
            for row in csv_data:
                writer.writerow(row)

        print(f"\nTest results written to test_results.csv ({len(csv_data)} tests)")

        # Print summary
        passed = sum(1 for t in csv_data if t["Status"] == "PASSED")
        failed = sum(1 for t in csv_data if t["Status"] == "FAILED")
        skipped = sum(1 for t in csv_data if t["Status"] == "SKIPPED")
        errors = sum(1 for t in csv_data if t["Status"] == "ERROR")

        print(f"\nTest Summary:")
        print(f"  PASSED:  {passed}")
        print(f"  FAILED:  {failed}")
        print(f"  SKIPPED: {skipped}")
        print(f"  ERRORS:  {errors}")
        print(f"  TOTAL:   {len(csv_data)}")
    else:
        print("No test data to write")


if __name__ == "__main__":
    print("=" * 80)
    print("RUNNING ALL TESTS")
    print("=" * 80)
    print()

    return_code = run_pytest_with_json()

    print()
    print("=" * 80)
    print("GENERATING TEST RESULTS CSV")
    print("=" * 80)
    print()

    parse_test_results()

    print()
    print("=" * 80)
    print("TEST RUN COMPLETE")
    print("=" * 80)
