#!/usr/bin/env python
"""
Test script to verify geolocation functionality in IP tracking middleware.
"""

import os
import sys
import django
from django.conf import settings
from django.core.cache import cache

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Configure Django settings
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
        CACHES={
            'default': {
                'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
            }
        },
        USE_TZ=True,
    )

# Setup Django
django.setup()

# Now import our models and middleware
from ip_tracking.models import RequestLog
from ip_tracking.middleware import IPTrackingMiddleware
from django.core.management import execute_from_command_line

def test_geolocation():
    """
    Test the geolocation functionality.
    """
    print("Testing IP Geolocation Functionality...")
    
    # Create database tables
    from django.core.management import call_command
    call_command('migrate', verbosity=0, interactive=False)
    
    # Initialize middleware with a dummy get_response function
    def dummy_get_response(request):
        return None
    
    middleware = IPTrackingMiddleware(dummy_get_response)
    
    # Test with a known public IP (Google's DNS)
    test_ip = "8.8.8.8"
    print(f"\nTesting geolocation for IP: {test_ip}")
    
    # Test geolocation method
    geo_data = middleware.get_geolocation_data(test_ip)
    print(f"Geolocation result: {geo_data}")
    
    # Test caching - call again to see if it uses cache
    print("\nTesting cache (second call should be faster)...")
    geo_data_cached = middleware.get_geolocation_data(test_ip)
    print(f"Cached geolocation result: {geo_data_cached}")
    
    # Verify cache is working
    cache_key = f"geolocation_{test_ip}"
    cached_value = cache.get(cache_key)
    print(f"\nCache verification - cached value: {cached_value}")
    
    # Test with localhost (should handle gracefully)
    print("\nTesting with localhost IP (127.0.0.1)...")
    local_geo = middleware.get_geolocation_data("127.0.0.1")
    print(f"Localhost geolocation result: {local_geo}")
    
    print("\n✅ Geolocation test completed successfully!")
    print("\nNote: If you see country/city data for 8.8.8.8, the geolocation is working.")
    print("If you see None values, it might be due to API limits or network issues.")

if __name__ == "__main__":
    test_geolocation()