"""
Test script for Ingestion Service
"""
import requests
import time
from pathlib import Path

BASE_URL = "http://localhost:8001/api/v1"


def test_health_check():
    """Test health check endpoint"""
    print("\n=== Testing Health Check ===")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    return response.status_code == 200


def test_upload_file():
    """Test file upload"""
    print("\n=== Testing File Upload ===")
    
    # Create a sample markdown file
    sample_file = Path("test_document.md")
    sample_file.write_text("""
# Sample Document

This is a test document for the ingestion pipeline.

## Section 1: Introduction
This document tests the following:
- PDF parsing
- Text chunking
- Metadata extraction
- Embedding generation

## Section 2: Configuration
System: PeopleNaveeX
Module: Payroll
Version: 17.8.6.47

## Section 3: Details
This section contains detailed information about payroll configuration
and GL account mapping for the payroll module.
""")
    
    files = {"files": ("test_document.md", sample_file.open("rb"), "text/markdown")}
    
    response = requests.post(f"{BASE_URL}/upload", files=files)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    
    sample_file.unlink()  # Clean up
    
    if response.status_code == 200:
        return response.json()[0]["job_id"]
    return None


def test_start_ingestion(job_id):
    """Test starting ingestion"""
    print("\n=== Testing Ingestion Start ===")
    
    payload = {
        "job_id": job_id,
        "collection_name": "direc_docs_main_v1",
        "user_role": "fc",
        "additional_metadata": {
            "test": True
        }
    }
    
    response = requests.post(f"{BASE_URL}/ingest", json=payload)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    
    return response.status_code == 200


def test_job_status(job_id):
    """Test job status check"""
    print("\n=== Testing Job Status ===")
    
    max_retries = 10
    for i in range(max_retries):
        response = requests.get(f"{BASE_URL}/jobs/{job_id}")
        print(f"\nAttempt {i+1}/{max_retries}")
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
        
        if response.json()["status"] in ["completed", "failed"]:
            break
        
        time.sleep(5)
    
    return response.status_code == 200


def test_collection_stats():
    """Test collection statistics"""
    print("\n=== Testing Collection Stats ===")
    
    response = requests.get(f"{BASE_URL}/collections/direc_docs_main_v1/stats")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    
    return response.status_code == 200


def main():
    """Run all tests"""
    print("=" * 60)
    print("Project Clover - Ingestion Service Test Suite")
    print("=" * 60)
    
    try:
        # Test 1: Health check
        if not test_health_check():
            print("\n❌ Health check failed. Is the service running?")
            return
        print("✅ Health check passed")
        
        # Test 2: Upload file
        job_id = test_upload_file()
        if not job_id:
            print("\n❌ File upload failed")
            return
        print(f"✅ File upload passed (Job ID: {job_id})")
        
        # Test 3: Start ingestion
        if not test_start_ingestion(job_id):
            print("\n❌ Ingestion start failed")
            return
        print("✅ Ingestion started")
        
        # Test 4: Check job status
        if not test_job_status(job_id):
            print("\n❌ Job status check failed")
            return
        print("✅ Job status check passed")
        
        # Test 5: Collection stats
        if not test_collection_stats():
            print("\n❌ Collection stats failed")
            return
        print("✅ Collection stats passed")
        
        print("\n" + "=" * 60)
        print("✅ All tests passed!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Test suite failed with error: {e}")


if __name__ == "__main__":
    main()
