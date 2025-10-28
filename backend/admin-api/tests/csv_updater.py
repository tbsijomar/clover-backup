"""
Pytest plugin to automatically update test case CSV with test results.

This plugin hooks into pytest's test execution lifecycle and updates
the auth_test_cases.csv file with:
- Actual Result (pass/fail with error details)
- Status (PASSED/FAILED)
- Date and Time Tested (timestamp)

Usage:
    The plugin is automatically loaded via conftest.py.
    Results are written after all tests complete.
"""
import csv
import os
from datetime import datetime
from typing import Dict, List
import re


class TestResultsCollector:
    """Collects test results and updates CSV file."""
    
    def __init__(self):
        self.results: Dict[str, Dict] = {}
        self.csv_path = os.path.join(
            os.path.dirname(__file__),
            'auth_test_cases.csv'
        )
    
    def extract_test_case_id(self, test_name: str) -> str:
        """
        Extract test case ID from test function name.
        
        Example:
            test_CL_AUTHAPI_001_successful_login -> CL-AUTHAPI-001
        """
        # Match pattern: test_CL_AUTHAPI_XXX_...
        match = re.search(r'test_(CL[_-]AUTHAPI[_-]\d{3})', test_name)
        if match:
            # Convert underscores to hyphens for consistency
            test_id = match.group(1).replace('_', '-')
            return test_id
        return None
    
    def add_result(self, test_case_id: str, status: str, actual_result: str):
        """Add test result to collection."""
        self.results[test_case_id] = {
            'Actual Result': actual_result,
            'Status': status,
            'Date and Time Tested': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
    
    def update_csv(self):
        """Update CSV file with collected test results."""
        if not self.results:
            return
        
        if not os.path.exists(self.csv_path):
            print(f"Warning: CSV file not found at {self.csv_path}")
            return
        
        # Read existing CSV
        rows = []
        with open(self.csv_path, 'r', encoding='utf-8', newline='') as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames
            
            for row in reader:
                test_id = row.get('Test Case ID', '').strip()
                
                # Update row if we have results for this test case
                if test_id in self.results:
                    row['Actual Result'] = self.results[test_id]['Actual Result']
                    row['Status'] = self.results[test_id]['Status']
                    row['Date and Time Tested'] = self.results[test_id]['Date and Time Tested']
                
                rows.append(row)
        
        # Write updated CSV
        with open(self.csv_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        
        print(f"\n✓ Updated {len(self.results)} test case(s) in {self.csv_path}")


# Global collector instance
collector = TestResultsCollector()


def pytest_runtest_makereport(item, call):
    """
    Hook called after each test phase (setup, call, teardown).
    We capture the result during the 'call' phase.
    """
    if call.when == 'call':
        test_name = item.nodeid
        test_case_id = collector.extract_test_case_id(test_name)
        
        if test_case_id:
            if call.excinfo is None:
                # Test passed
                status = 'PASSED'
                actual_result = 'Test executed successfully. All assertions passed.'
            else:
                # Test failed
                status = 'FAILED'
                # Get failure details
                exc_type = call.excinfo.type.__name__
                exc_value = str(call.excinfo.value)
                
                # Truncate if too long
                if len(exc_value) > 200:
                    exc_value = exc_value[:197] + '...'
                
                actual_result = f'{exc_type}: {exc_value}'
            
            collector.add_result(test_case_id, status, actual_result)


def pytest_sessionfinish(session, exitstatus):
    """
    Hook called after all tests have been executed.
    This is where we write results to the CSV.
    """
    collector.update_csv()


def pytest_configure(config):
    """
    Hook called during pytest configuration.
    Register our custom markers if needed.
    """
    config.addinivalue_line(
        "markers", 
        "csv_update: automatically updates test case CSV with results"
    )
