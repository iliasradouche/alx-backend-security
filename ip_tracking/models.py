from django.db import models
from django.utils import timezone


class RequestLog(models.Model):
    """
    Model to store IP tracking information for incoming requests.
    """
    ip_address = models.GenericIPAddressField(
        help_text="IP address of the client making the request"
    )
    timestamp = models.DateTimeField(
        default=timezone.now,
        help_text="Timestamp when the request was made"
    )
    path = models.CharField(
        max_length=500,
        help_text="URL path of the request"
    )
    country = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="Country name derived from IP geolocation"
    )
    city = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="City name derived from IP geolocation"
    )
    
    class Meta:
        ordering = ['-timestamp']
        verbose_name = "Request Log"
        verbose_name_plural = "Request Logs"
        indexes = [
            models.Index(fields=['ip_address']),
            models.Index(fields=['timestamp']),
            models.Index(fields=['path']),
        ]
    
    def __str__(self):
        return f"{self.ip_address} - {self.path} at {self.timestamp}"


class BlockedIP(models.Model):
    """
    Model to store blocked IP addresses that should be denied access.
    """
    ip_address = models.GenericIPAddressField(
        unique=True,
        help_text="IP address to block from accessing the application"
    )
    created_at = models.DateTimeField(
        default=timezone.now,
        help_text="Timestamp when the IP was blocked"
    )
    reason = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        help_text="Reason for blocking this IP address"
    )
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Blocked IP"
        verbose_name_plural = "Blocked IPs"
        indexes = [
            models.Index(fields=['ip_address']),
        ]
    
    def __str__(self):
        return f"Blocked IP: {self.ip_address}"
    
    @classmethod
    def is_blocked(cls, ip_address):
        """
        Check if an IP address is blocked.
        """
        return cls.objects.filter(ip_address=ip_address).exists()


class SuspiciousIP(models.Model):
    """
    Model to store suspicious IP addresses flagged by anomaly detection.
    """
    ip_address = models.GenericIPAddressField(
        help_text="IP address flagged as suspicious"
    )
    reason = models.CharField(
        max_length=255,
        help_text="Reason why this IP was flagged as suspicious"
    )
    created_at = models.DateTimeField(
        default=timezone.now,
        help_text="Timestamp when the IP was flagged as suspicious"
    )
    resolved = models.BooleanField(
        default=False,
        help_text="Whether this suspicious activity has been resolved"
    )
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Suspicious IP"
        verbose_name_plural = "Suspicious IPs"
        indexes = [
            models.Index(fields=['ip_address']),
            models.Index(fields=['created_at']),
            models.Index(fields=['resolved']),
        ]
    
    def __str__(self):
        return f"Suspicious IP: {self.ip_address} - {self.reason}"
    
    @classmethod
    def flag_ip(cls, ip_address, reason):
        """
        Flag an IP address as suspicious if not already flagged for the same reason.
        """
        obj, created = cls.objects.get_or_create(
            ip_address=ip_address,
            reason=reason,
            resolved=False,
            defaults={'created_at': timezone.now()}
        )
        return obj, created