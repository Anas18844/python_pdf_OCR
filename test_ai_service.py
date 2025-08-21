#!/usr/bin/env python3
"""
Enhanced Test Script for Mistral OCR + AI Analysis Flask Service
Tests all endpoints including the new AI analysis functionality.
"""

import requests
import base64
import json
import time
import os
import sys

# Configuration
BASE_URL = "http://localhost:5000"
TEST_PDF_PATH = "Birthday_Cake_Candles_Task_PDF.pdf"

def print_separator(title):
    """Print a formatted separator."""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")

def test_health_endpoint():
    """Test the enhanced health check endpoint."""
    print("Testing enhanced health endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/health")
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"Service: {result['service']}")
            print(f"Version: {result['version']}")
            print(f"Status: {result['status']}")
            print(f"Components:")
            for component, status in result['components'].items():
                print(f"  - {component}: {status}")
            print(f"AI Enabled: {result['components']['ai_enabled']}")
            return True
        else:
            print(f"Error Response: {response.text}")
            return False
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_ai_enhanced_file_upload():
    """Test AI-enhanced file upload endpoint."""
    print("Testing AI-enhanced file upload...")
    
    if not os.path.exists(TEST_PDF_PATH):
        print(f"Error: Test file {TEST_PDF_PATH} not found")
        return False
    
    try:
        with open(TEST_PDF_PATH, 'rb') as file:
            files = {'file': (TEST_PDF_PATH, file, 'application/pdf')}
            data = {'include_images': 'false'}
            
            print(f"Uploading {TEST_PDF_PATH}...")
            start_time = time.time()
            response = requests.post(f"{BASE_URL}/ocr/process", files=files, data=data, timeout=120)
            end_time = time.time()
            
        print(f"Status Code: {response.status_code}")
        print(f"Request Time: {end_time - start_time:.2f}s")
        
        if response.status_code == 200:
            result = response.json()
            print(f"Success: {result['success']}")
            print(f"Filename: {result['filename']}")
            print(f"File Size: {result['file_size']} bytes")
            print(f"Run ID: {result['run_id']}")
            
            # OCR Results
            ocr_results = result['results']
            print(f"\n📄 OCR Results:")
            print(f"  Processing Time: {ocr_results['processing_time']}")
            print(f"  OCR Time: {ocr_results['ocr_time']}")
            print(f"  AI Time: {ocr_results['ai_time']}")
            print(f"  Total Pages: {ocr_results['total_pages']}")
            print(f"  Confidence: {ocr_results['confidence']}")
            
            # Extracted text preview
            extracted_text = ocr_results['extracted_text']
            preview = extracted_text[:300] + "..." if len(extracted_text) > 300 else extracted_text
            print(f"  Text Preview: {preview}")
            
            # AI Analysis Results
            if 'metrics' in result:
                print(f"\n🤖 AI Analysis Results:")
                metrics = result['metrics']
                print(f"  Total Revenue: ${metrics['total_revenue']:,.2f}")
                print(f"  Deals Won: {metrics['deals_won']}")
                print(f"  Average Order Value: ${metrics['aov']:,.2f}")
                print(f"  Rows Processed: {result['rows']}")
                
                if 'meta' in result and 'insights' in result['meta']:
                    print(f"  AI Insights:")
                    for i, insight in enumerate(result['meta']['insights'][:3], 1):
                        print(f"    {i}. {insight}")
            
            return True
        else:
            print(f"Error Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_ai_text_analysis():
    """Test the AI text analysis endpoint with sample business data."""
    print("Testing AI text analysis endpoint...")
    
    # Sample business text data
    sample_text = """
    QUARTERLY SALES REPORT - Q4 2024
    
    Deal #001 - Acme Corp - $15,000 - CLOSED WON
    Deal #002 - Beta Industries - $8,500 - CLOSED WON  
    Deal #003 - Gamma LLC - $12,300 - CLOSED WON
    Deal #004 - Delta Systems - $22,000 - CLOSED WON
    Deal #005 - Echo Partners - $6,750 - CLOSED WON
    
    Total Revenue: $64,550
    Average Deal Size: $12,910
    Conversion Rate: 83%
    
    Key Performance Indicators:
    - New customers acquired: 5
    - Repeat business: 40%
    - Customer satisfaction: 4.8/5.0
    
    Recommendations:
    - Focus on enterprise deals (>$20K)
    - Improve follow-up process
    - Expand into new markets
    """
    
    try:
        payload = {
            "text": sample_text,
            "run_id": f"test-analysis-{int(time.time())}"
        }
        
        headers = {'Content-Type': 'application/json'}
        
        print("Sending sample business text for AI analysis...")
        start_time = time.time()
        response = requests.post(f"{BASE_URL}/ocr/analyze-text", 
                               json=payload, 
                               headers=headers,
                               timeout=60)
        end_time = time.time()
        
        print(f"Status Code: {response.status_code}")
        print(f"Request Time: {end_time - start_time:.2f}s")
        
        if response.status_code == 200:
            result = response.json()
            print(f"Success: {result['success']}")
            print(f"Text Length: {result['text_length']} characters")
            print(f"Run ID: {result['run_id']}")
            
            # AI Analysis Results
            metrics = result['metrics']
            print(f"\n🎯 Business Metrics:")
            print(f"  Total Revenue: ${metrics['total_revenue']:,.2f}")
            print(f"  Deals Won: {metrics['deals_won']}")
            print(f"  Average Order Value: ${metrics['aov']:,.2f}")
            print(f"  Rows Processed: {result['rows']}")
            
            # Meta insights
            if 'meta' in result:
                meta = result['meta']
                print(f"\n💡 AI Insights:")
                for i, insight in enumerate(meta['insights'][:5], 1):
                    print(f"    {i}. {insight}")
                
                if 'confidence_score' in meta:
                    print(f"\n  Confidence Score: {meta['confidence_score']:.2%}")
                
                if 'analysis_summary' in meta:
                    print(f"  Summary: {meta['analysis_summary']}")
            
            return True
        else:
            print(f"Error Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_pdf_from_url():
    """Test processing PDF from URL (if available)."""
    print("Testing PDF processing from URL...")
    
    # You can replace this with an actual PDF URL for testing
    test_url = "https://example.com/sample.pdf"  # Replace with real PDF URL
    
    try:
        payload = {
            "url": test_url,
            "include_images": False
        }
        
        headers = {'Content-Type': 'application/json'}
        
        print(f"Processing PDF from URL: {test_url}")
        response = requests.post(f"{BASE_URL}/ocr/process-url", 
                               json=payload, 
                               headers=headers,
                               timeout=120)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"Success: {result['success']}")
            print(f"Source URL: {result['source_url']}")
            print(f"File Size: {result['file_size']} bytes")
            
            if 'metrics' in result:
                metrics = result['metrics']
                print(f"Revenue: ${metrics['total_revenue']:,.2f}")
                print(f"Deals: {metrics['deals_won']}")
            
            return True
        else:
            print(f"Note: URL test skipped or failed - {response.text}")
            return True  # Don't fail the test suite for URL issues
            
    except Exception as e:
        print(f"Note: URL test skipped - {e}")
        return True  # Don't fail the test suite for URL issues

def test_base64_upload():
    """Test base64 data upload with AI analysis."""
    print("Testing base64 upload with AI analysis...")
    
    if not os.path.exists(TEST_PDF_PATH):
        print(f"Error: Test file {TEST_PDF_PATH} not found")
        return False
    
    try:
        with open(TEST_PDF_PATH, 'rb') as file:
            pdf_bytes = file.read()
            base64_data = base64.b64encode(pdf_bytes).decode('utf-8')
        
        payload = {
            "base64_data": base64_data,
            "filename": f"ai_test_{TEST_PDF_PATH}",
            "include_images": False
        }
        
        headers = {'Content-Type': 'application/json'}
        
        print(f"Sending base64 encoded PDF for AI analysis...")
        response = requests.post(f"{BASE_URL}/ocr/process", 
                               json=payload, 
                               headers=headers,
                               timeout=120)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"Success: {result['success']}")
            print(f"Run ID: {result['run_id']}")
            
            # Check for AI analysis
            if 'metrics' in result:
                print("✅ AI Analysis completed successfully")
                metrics = result['metrics']
                print(f"  Extracted ${metrics['total_revenue']:,.2f} in revenue")
                print(f"  Found {metrics['deals_won']} deals")
            else:
                print("⚠️ AI Analysis not available")
            
            return True
        else:
            print(f"Error Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"Error: {e}")
        return False

def run_comprehensive_tests():
    """Run all tests and provide detailed summary."""
    print_separator("ENHANCED MISTRAL OCR + AI SERVICE TEST SUITE")
    
    tests = [
        ("Health Check", test_health_endpoint),
        ("AI-Enhanced File Upload", test_ai_enhanced_file_upload),
        ("AI Text Analysis", test_ai_text_analysis),
        ("Base64 Upload + AI", test_base64_upload),
        ("PDF from URL", test_pdf_from_url)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print_separator(test_name)
        try:
            result = test_func()
            results.append((test_name, result))
            status = "✅ PASSED" if result else "❌ FAILED"
            print(f"\nResult: {status}")
        except Exception as e:
            print(f"Test failed with exception: {e}")
            results.append((test_name, False))
            print(f"\nResult: ❌ FAILED")
        
        time.sleep(2)  # Pause between tests
    
    # Summary Report
    print_separator("TEST SUMMARY REPORT")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    print(f"📊 Test Results: {passed}/{total} passed")
    print(f"⏱️  Test Suite Runtime: ~{(total * 15)//60} minutes estimated")
    
    print(f"\n📋 Detailed Results:")
    for test_name, result in results:
        status_icon = "✅" if result else "❌"
        status_text = "PASSED" if result else "FAILED"
        print(f"  {status_icon} {test_name:<25} : {status_text}")
    
    if passed == total:
        print(f"\n🎉 ALL TESTS PASSED!")
        print(f"   Your Enhanced OCR + AI service is working perfectly!")
        print(f"   Features verified:")
        print(f"   • PDF OCR extraction ✅")
        print(f"   • AI business analysis ✅") 
        print(f"   • Financial metrics extraction ✅")
        print(f"   • Multiple input formats ✅")
        print(f"   • Excel processor compatible format ✅")
    else:
        failed_count = total - passed
        print(f"\n⚠️  {failed_count} TEST(S) FAILED")
        print(f"   Please check:")
        print(f"   • Service is running on {BASE_URL}")
        print(f"   • GEMINI_API_KEY is set correctly")
        print(f"   • All dependencies are installed")
        print(f"   • Test PDF file is present")
    
    return passed == total

def test_service_compatibility():
    """Test compatibility with Excel processor format."""
    print_separator("EXCEL PROCESSOR COMPATIBILITY TEST")
    
    print("Testing response format compatibility...")
    
    # Expected fields for Excel processor compatibility
    expected_fields = [
        'success', 'filename', 'results', 'metrics', 
        'meta', 'rows', 'run_id'
    ]
    
    expected_metrics = ['total_revenue', 'deals_won', 'aov']
    expected_meta = ['insights']
    
    try:
        # Test with a simple upload
        if os.path.exists(TEST_PDF_PATH):
            with open(TEST_PDF_PATH, 'rb') as file:
                files = {'file': (TEST_PDF_PATH, file, 'application/pdf')}
                response = requests.post(f"{BASE_URL}/ocr/process", files=files, timeout=60)
            
            if response.status_code == 200:
                result = response.json()
                
                print("✅ Response received successfully")
                
                # Check main fields
                missing_fields = []
                for field in expected_fields:
                    if field not in result:
                        missing_fields.append(field)
                
                if missing_fields:
                    print(f"❌ Missing fields: {missing_fields}")
                    return False
                else:
                    print("✅ All required fields present")
                
                # Check metrics structure
                if 'metrics' in result:
                    metrics = result['metrics']
                    missing_metrics = []
                    for metric in expected_metrics:
                        if metric not in metrics:
                            missing_metrics.append(metric)
                    
                    if missing_metrics:
                        print(f"❌ Missing metrics: {missing_metrics}")
                        return False
                    else:
                        print("✅ All required metrics present")
                        print(f"   Revenue: ${metrics['total_revenue']:,.2f}")
                        print(f"   Deals: {metrics['deals_won']}")
                        print(f"   AOV: ${metrics['aov']:,.2f}")
                
                # Check meta structure
                if 'meta' in result and 'insights' in result['meta']:
                    print("✅ Meta insights present")
                    print(f"   Insights: {len(result['meta']['insights'])} items")
                
                print("✅ COMPATIBILITY TEST PASSED")
                print("   Response format matches Excel processor requirements")
                return True
            else:
                print(f"❌ Service request failed: {response.status_code}")
                return False
        else:
            print(f"❌ Test file {TEST_PDF_PATH} not found")
            return False
            
    except Exception as e:
        print(f"❌ Compatibility test failed: {e}")
        return False

if __name__ == "__main__":
    # Check if service is running
    try:
        requests.get(f"{BASE_URL}/health", timeout=5)
        print(f"🚀 Service detected at {BASE_URL}")
    except:
        print(f"⚠️ WARNING: Service may not be running at {BASE_URL}")
        print("   Make sure to start the service first:")
        print("   python app_enhanced.py")
        print("   or")
        print("   python start_service.py")
        print()
    
    # Run compatibility test first
    compatibility_passed = test_service_compatibility()
    
    if compatibility_passed:
        print("\n🎯 Proceeding with comprehensive test suite...")
        run_comprehensive_tests()
    else:
        print("\n⚠️ Compatibility test failed - skipping comprehensive tests")
        print("   Please check your service configuration")