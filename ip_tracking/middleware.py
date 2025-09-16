import logging
from django.utils.deprecation import MiddlewareMixin
from django.http import HttpResponseForbidden
from django.core.cache import cache
from django_ip_geolocation.backends import IPGeolocationAPI
from .models import RequestLog, BlockedIP


# Set up logging
logger = logging.getLogger(__name__)


class IPTrackingMiddleware(MiddlewareMixin):
    """
    Middleware to log IP address, timestamp, and path of every incoming request.
    """
    
    def get_client_ip(self, request):
        """
        Get the client's IP address from the request.
        Handles cases where the request comes through proxies.
        """
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            # Get the first IP in the chain (original client IP)
            ip = x_forwarded_for.split(',')[0].strip()
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    def get_geolocation_data(self, ip_address):
        """
        Get geolocation data for an IP address with caching
        """
        cache_key = f'geolocation_{ip_address}'
        cached_data = cache.get(cache_key)
        
        if cached_data is not None:
            return cached_data
        
        try:
            # Initialize the geolocation backend
            geo_backend = IPGeolocationAPI()
            
            # Get geolocation data by calling geolocate with IP
            geo_backend.geolocate(ip_address)
            
            # Extract country and city from the backend attributes
            # Based on the package documentation, the data should be in these attributes
            country = getattr(geo_backend, 'country', '') or ''
            city = getattr(geo_backend, 'city', '') or ''
            
            # If the above doesn't work, try alternative attribute names
            if not country:
                country_data = getattr(geo_backend, '_country', {})
                if isinstance(country_data, dict):
                    country = country_data.get('name', '')
                else:
                    country = str(country_data) if country_data else ''
            
            if not city:
                city = getattr(geo_backend, '_city', '') or ''
            
            result = {
                'country': country,
                'city': city
            }
            
            # Cache for 24 hours (86400 seconds)
            cache.set(cache_key, result, 86400)
            
            return result
            
        except Exception as e:
            # Log the error and return empty data
            logger.error(f"Geolocation error for IP {ip_address}: {e}")
            
            # Cache empty result for 1 hour to avoid repeated API calls
            empty_result = {'country': '', 'city': ''}
            cache.set(cache_key, empty_result, 3600)
            
            return empty_result
    
    def process_request(self, request):
        """
        Process the incoming request, check for blocked IPs, and log the details.
        """
        try:
            # Get client IP address
            ip_address = self.get_client_ip(request)
            
            # Check if IP is blocked
            if BlockedIP.is_blocked(ip_address):
                logger.warning(
                    f"Blocked IP attempted access: {ip_address} - {request.get_full_path()}"
                )
                return HttpResponseForbidden(
                    "Access denied. Your IP address has been blocked."
                )
            
            # Get the request path
            path = request.get_full_path()
            
            # Get geolocation data for the IP
            geo_data = self.get_geolocation_data(ip_address)
            
            # Create and save the request log with geolocation data
            RequestLog.objects.create(
                ip_address=ip_address,
                path=path,
                country=geo_data.get('country'),
                city=geo_data.get('city')
            )
            
            # Optional: Log to Django's logging system as well
            logger.info(
                f"Request logged: IP={ip_address}, Path={path}"
            )
            
        except Exception as e:
            # Log the error but don't break the request flow
            logger.error(
                f"Error in IPTrackingMiddleware: {str(e)}"
            )
        
        # Always return None to continue processing the request
        return None