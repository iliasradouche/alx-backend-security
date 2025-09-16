#!/usr/bin/env python

import os
import sys
import django
from django.conf import settings

# Configure Django settings
if not settings.configured:
    settings.configure(
        DEBUG=True,
        SECRET_KEY='test-secret-key-for-debugging',
        INSTALLED_APPS=[
            'django.contrib.contenttypes',
            'django.contrib.auth',
            'ip_geolocation',
        ],
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': ':memory:',
            }
        },
        # IP Geolocation settings
        IP_GEOLOCATION_SETTINGS = {
            'BACKEND': 'ip_geolocation.backends.IPGeolocationAPI',
            'API_KEY': '',  # Empty for testing
            'CACHE_BACKEND': None,
        }
    )

# Setup Django
django.setup()

# Now test the geolocation functionality
from ip_geolocation.backends import IPGeolocationAPI

print("=== Testing IPGeolocationAPI Backend ===")

# Test 1: Inspect the class
print("\n1. IPGeolocationAPI class inspection:")
print(f"   Class: {IPGeolocationAPI}")
print(f"   Methods: {[method for method in dir(IPGeolocationAPI) if not method.startswith('_')]}")

# Test 2: Try different initialization approaches
print("\n2. Testing initialization approaches:")

try:
    # Approach 1: Initialize without parameters
    print("   Trying: IPGeolocationAPI()")
    backend1 = IPGeolocationAPI()
    print(f"   Success: {backend1}")
    print(f"   Attributes: {[attr for attr in dir(backend1) if not attr.startswith('_')]}")
except Exception as e:
    print(f"   Failed: {e}")

try:
    # Approach 2: Initialize with IP parameter
    print("   Trying: IPGeolocationAPI(ip='8.8.8.8')")
    backend2 = IPGeolocationAPI(ip='8.8.8.8')
    print(f"   Success: {backend2}")
except Exception as e:
    print(f"   Failed: {e}")

# Test 3: Test geolocate method
print("\n3. Testing geolocate method:")

try:
    backend = IPGeolocationAPI()
    print("   Calling geolocate('8.8.8.8')")
    result = backend.geolocate('8.8.8.8')
    print(f"   Result: {result}")
    print(f"   Type: {type(result)}")
    
    # Check backend attributes after geolocate
    print("   Backend attributes after geolocate:")
    for attr in ['country', 'city', '_country', '_city', 'data']:
        if hasattr(backend, attr):
            value = getattr(backend, attr)
            print(f"     {attr}: {value} (type: {type(value)})")
except Exception as e:
    print(f"   Failed: {e}")

# Test 4: Check class inheritance
print("\n4. Class inheritance:")
print(f"   MRO: {IPGeolocationAPI.__mro__}")
print(f"   Base classes: {IPGeolocationAPI.__bases__}")

# Test 5: Check if there's a specific way to access location data
print("\n5. Testing location data access:")
try:
    backend = IPGeolocationAPI()
    backend.geolocate('8.8.8.8')
    
    # Try different ways to access data
    test_attrs = ['country', 'city', 'country_name', 'city_name', 'location', 'result']
    for attr in test_attrs:
        if hasattr(backend, attr):
            value = getattr(backend, attr)
            print(f"   {attr}: {value}")
except Exception as e:
    print(f"   Failed: {e}")

print("\n=== Debug Complete ===")