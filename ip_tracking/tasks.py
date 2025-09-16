from celery import shared_task
from django.utils import timezone
from django.db.models import Count
from datetime import timedelta
import logging

from .models import RequestLog, SuspiciousIP

logger = logging.getLogger(__name__)

# Sensitive paths that should be monitored for suspicious activity
SENSITIVE_PATHS = [
    '/admin',
    '/admin/',
    '/login',
    '/login/',
    '/api/admin',
    '/api/login',
    '/wp-admin',
    '/phpmyadmin',
    '/administrator',
    '/management',
    '/dashboard/admin',
]


@shared_task
def detect_anomalous_ips():
    """
    Celery task to detect and flag suspicious IP addresses.
    This task should be run hourly to identify:
    1. IPs with more than 100 requests per hour
    2. IPs accessing sensitive paths
    """
    logger.info("Starting anomaly detection task")
    
    # Get the time range for the last hour
    now = timezone.now()
    one_hour_ago = now - timedelta(hours=1)
    
    # Counter for flagged IPs
    flagged_count = 0
    
    try:
        # 1. Flag IPs with excessive requests (>100 per hour)
        excessive_request_ips = (
            RequestLog.objects
            .filter(timestamp__gte=one_hour_ago)
            .values('ip_address')
            .annotate(request_count=Count('id'))
            .filter(request_count__gt=100)
        )
        
        for ip_data in excessive_request_ips:
            ip_address = ip_data['ip_address']
            request_count = ip_data['request_count']
            reason = f"Excessive requests: {request_count} requests in the last hour"
            
            obj, created = SuspiciousIP.flag_ip(ip_address, reason)
            if created:
                flagged_count += 1
                logger.warning(f"Flagged IP {ip_address} for excessive requests: {request_count}")
        
        # 2. Flag IPs accessing sensitive paths
        sensitive_path_ips = (
            RequestLog.objects
            .filter(
                timestamp__gte=one_hour_ago,
                path__in=SENSITIVE_PATHS
            )
            .values('ip_address', 'path')
            .distinct()
        )
        
        for ip_data in sensitive_path_ips:
            ip_address = ip_data['ip_address']
            path = ip_data['path']
            reason = f"Accessed sensitive path: {path}"
            
            obj, created = SuspiciousIP.flag_ip(ip_address, reason)
            if created:
                flagged_count += 1
                logger.warning(f"Flagged IP {ip_address} for accessing sensitive path: {path}")
        
        # 3. Additional check: IPs with multiple sensitive path accesses
        multiple_sensitive_ips = (
            RequestLog.objects
            .filter(
                timestamp__gte=one_hour_ago,
                path__in=SENSITIVE_PATHS
            )
            .values('ip_address')
            .annotate(sensitive_count=Count('id'))
            .filter(sensitive_count__gt=1)
        )
        
        for ip_data in multiple_sensitive_ips:
            ip_address = ip_data['ip_address']
            sensitive_count = ip_data['sensitive_count']
            reason = f"Multiple sensitive path accesses: {sensitive_count} attempts in the last hour"
            
            obj, created = SuspiciousIP.flag_ip(ip_address, reason)
            if created:
                flagged_count += 1
                logger.warning(f"Flagged IP {ip_address} for multiple sensitive path accesses: {sensitive_count}")
        
        logger.info(f"Anomaly detection completed. Flagged {flagged_count} new suspicious IPs")
        return f"Anomaly detection completed. Flagged {flagged_count} new suspicious IPs"
        
    except Exception as e:
        logger.error(f"Error during anomaly detection: {str(e)}")
        raise e


@shared_task
def cleanup_old_suspicious_ips(days=30):
    """
    Optional task to clean up old resolved suspicious IP records.
    """
    cutoff_date = timezone.now() - timedelta(days=days)
    deleted_count = SuspiciousIP.objects.filter(
        resolved=True,
        created_at__lt=cutoff_date
    ).delete()[0]
    
    logger.info(f"Cleaned up {deleted_count} old suspicious IP records")
    return f"Cleaned up {deleted_count} old suspicious IP records"