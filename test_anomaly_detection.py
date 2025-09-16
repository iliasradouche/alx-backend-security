#!/usr/bin/env python
"""
Test script for anomaly detection functionality.
This script tests the SuspiciousIP model and the anomaly detection task.
"""

import os
import sys
import django
from datetime import datetime, timedelta
from django.utils import timezone

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Configure Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'test_settings')

# Configure minimal Django settings for testing
from django.conf import settings
if not settings.configured:
    settings.configure(
        DEBUG=True,
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': ':memory:',
            }
        },
        INSTALLED_APPS=[
            'django.contrib.contenttypes',
            'django.contrib.auth',
            'ip_tracking',
        ],
        USE_TZ=True,
        SECRET_KEY='test-secret-key-for-anomaly-detection',
        LOGGING={
            'version': 1,
            'disable_existing_loggers': False,
            'handlers': {
                'console': {
                    'class': 'logging.StreamHandler',
                },
            },
            'loggers': {
                'ip_tracking': {
                    'handlers': ['console'],
                    'level': 'INFO',
                },
            },
        },
    )

django.setup()

# Now import Django models and tasks
from django.core.management import execute_from_command_line
from ip_tracking.models import RequestLog, SuspiciousIP
from ip_tracking.tasks import detect_anomalous_ips

def setup_test_data():
    """
    Create test data for anomaly detection.
    """
    print("Setting up test data...")
    
    # Create database tables
    from django.core.management import call_command
    call_command('migrate', verbosity=0, interactive=False)
    
    # Clear existing data
    RequestLog.objects.all().delete()
    SuspiciousIP.objects.all().delete()
    
    now = timezone.now()
    one_hour_ago = now - timedelta(hours=1)
    
    # Test case 1: IP with excessive requests (>100)
    excessive_ip = '192.168.1.100'
    for i in range(150):  # Create 150 requests
        RequestLog.objects.create(
            ip_address=excessive_ip,
            path=f'/api/data/{i}',
            timestamp=one_hour_ago + timedelta(minutes=i % 60, seconds=i % 60)
        )
    
    # Test case 2: IP accessing sensitive paths
    sensitive_ip = '10.0.0.50'
    sensitive_paths = ['/admin', '/login', '/admin/users']
    for i, path in enumerate(sensitive_paths):
        RequestLog.objects.create(
            ip_address=sensitive_ip,
            path=path,
            timestamp=one_hour_ago + timedelta(minutes=i * 10)
        )
    
    # Test case 3: Normal IP (should not be flagged)
    normal_ip = '172.16.0.10'
    for i in range(20):  # Only 20 requests
        RequestLog.objects.create(
            ip_address=normal_ip,
            path=f'/api/normal/{i}',
            timestamp=one_hour_ago + timedelta(minutes=i * 2)
        )
    
    # Test case 4: IP with old requests (should not be flagged)
    old_ip = '203.0.113.25'
    old_time = now - timedelta(hours=2)
    for i in range(200):  # Many requests but old
        RequestLog.objects.create(
            ip_address=old_ip,
            path=f'/api/old/{i}',
            timestamp=old_time + timedelta(minutes=i % 60)
        )
    
    print(f"Created test data:")
    print(f"- {excessive_ip}: 150 requests in last hour (should be flagged)")
    print(f"- {sensitive_ip}: 3 sensitive path accesses (should be flagged)")
    print(f"- {normal_ip}: 20 normal requests (should NOT be flagged)")
    print(f"- {old_ip}: 200 old requests (should NOT be flagged)")
    print(f"Total RequestLog entries: {RequestLog.objects.count()}")

def test_suspicious_ip_model():
    """
    Test the SuspiciousIP model functionality.
    """
    print("\n=== Testing SuspiciousIP Model ===")
    
    # Test flag_ip method
    test_ip = '192.168.1.200'
    test_reason = 'Test flagging'
    
    # First call should create new record
    obj1, created1 = SuspiciousIP.flag_ip(test_ip, test_reason)
    print(f"First flag_ip call - Created: {created1}, IP: {obj1.ip_address}")
    
    # Second call with same IP and reason should not create duplicate
    obj2, created2 = SuspiciousIP.flag_ip(test_ip, test_reason)
    print(f"Second flag_ip call - Created: {created2}, Same object: {obj1.id == obj2.id}")
    
    # Different reason should create new record
    obj3, created3 = SuspiciousIP.flag_ip(test_ip, 'Different reason')
    print(f"Different reason call - Created: {created3}, IP: {obj3.ip_address}")
    
    print(f"Total SuspiciousIP records: {SuspiciousIP.objects.count()}")

def test_anomaly_detection_task():
    """
    Test the anomaly detection Celery task.
    """
    print("\n=== Testing Anomaly Detection Task ===")
    
    # Clear existing suspicious IPs
    SuspiciousIP.objects.all().delete()
    
    # Run the anomaly detection task
    print("Running detect_anomalous_ips task...")
    result = detect_anomalous_ips()
    print(f"Task result: {result}")
    
    # Check results
    suspicious_ips = SuspiciousIP.objects.all()
    print(f"\nFlagged suspicious IPs: {suspicious_ips.count()}")
    
    for suspicious_ip in suspicious_ips:
        print(f"- {suspicious_ip.ip_address}: {suspicious_ip.reason}")
    
    # Verify expected results
    excessive_flagged = SuspiciousIP.objects.filter(
        ip_address='192.168.1.100',
        reason__icontains='Excessive requests'
    ).exists()
    
    sensitive_flagged = SuspiciousIP.objects.filter(
        ip_address='10.0.0.50',
        reason__icontains='sensitive path'
    ).exists()
    
    normal_flagged = SuspiciousIP.objects.filter(
        ip_address='172.16.0.10'
    ).exists()
    
    old_flagged = SuspiciousIP.objects.filter(
        ip_address='203.0.113.25'
    ).exists()
    
    print(f"\nValidation Results:")
    print(f"- Excessive IP flagged: {excessive_flagged} (Expected: True)")
    print(f"- Sensitive path IP flagged: {sensitive_flagged} (Expected: True)")
    print(f"- Normal IP flagged: {normal_flagged} (Expected: False)")
    print(f"- Old requests IP flagged: {old_flagged} (Expected: False)")
    
    return excessive_flagged and sensitive_flagged and not normal_flagged and not old_flagged

def main():
    """
    Main test function.
    """
    print("Starting Anomaly Detection Tests")
    print("=" * 50)
    
    try:
        # Setup test data
        setup_test_data()
        
        # Test SuspiciousIP model
        test_suspicious_ip_model()
        
        # Test anomaly detection task
        success = test_anomaly_detection_task()
        
        print("\n" + "=" * 50)
        if success:
            print("✅ All tests passed! Anomaly detection is working correctly.")
        else:
            print("❌ Some tests failed. Please check the implementation.")
            
    except Exception as e:
        print(f"\n❌ Test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == '__main__':
    main()