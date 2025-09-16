# IP Tracking Django App

This Django app implements middleware to log IP addresses, timestamps, and paths of every incoming request for security monitoring and analytics purposes.

## Features

- **IP Logging**: Captures client IP addresses, including support for proxy headers
- **Request Tracking**: Logs full request paths and timestamps
- **IP Blocking**: Block malicious IPs and return 403 Forbidden responses
- **Management Commands**: Easy-to-use commands for blocking IP addresses
- **Database Storage**: Stores logs and blocked IPs in structured Django models
- **Performance Optimized**: Includes database indexes for efficient querying
- **Error Handling**: Graceful error handling that doesn't break request flow

## Files Structure

```
ip_tracking/
├── __init__.py
├── apps.py          # Django app configuration
├── models.py        # RequestLog and BlockedIP model definitions
├── middleware.py    # IPTrackingMiddleware class with IP blocking
├── management/
│   ├── __init__.py
│   └── commands/
│       ├── __init__.py
│       └── block_ip.py  # Management command to block IPs
└── README.md        # This file
```

## Setup Instructions

### 1. Add to INSTALLED_APPS

Add the app to your Django project's `settings.py`:

```python
INSTALLED_APPS = [
    # ... other apps
    'ip_tracking',
]
```

### 2. Register Middleware

Add the middleware to your `MIDDLEWARE` setting in `settings.py`:

```python
MIDDLEWARE = [
    # ... other middleware
    'ip_tracking.middleware.IPTrackingMiddleware',
    # ... other middleware
]
```

**Note**: Place the middleware early in the list to ensure all requests are logged.

### 3. Run Migrations

Create and apply database migrations:

```bash
python manage.py makemigrations ip_tracking
python manage.py migrate
```

### 4. Optional: Configure Logging

Add logging configuration to `settings.py` for additional console/file logging:

```python
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': 'ip_tracking.log',
        },
    },
    'loggers': {
        'ip_tracking.middleware': {
            'handlers': ['file'],
            'level': 'INFO',
            'propagate': True,
        },
    },
}
```

## Model Details

### RequestLog Model

- **ip_address**: `GenericIPAddressField` - Supports both IPv4 and IPv6
- **timestamp**: `DateTimeField` - Auto-populated with request time
- **path**: `CharField(max_length=500)` - Full request path including query parameters

### BlockedIP Model

- **ip_address**: `GenericIPAddressField` - IP address to block (unique)
- **created_at**: `DateTimeField` - When the IP was blocked
- **reason**: `CharField` - Optional reason for blocking

### Database Indexes

The models include indexes on:
- RequestLog: `ip_address`, `timestamp`, `path`
- BlockedIP: `ip_address`

## IP Blocking Management

### Using the Management Command

```bash
# Block a single IP address
python manage.py block_ip 192.168.1.100

# Block an IP with a reason
python manage.py block_ip 192.168.1.100 --reason "Suspicious activity detected"

# Update reason for already blocked IP
python manage.py block_ip 192.168.1.100 --reason "Updated reason" --force

# Block IPv6 address
python manage.py block_ip 2001:db8::1 --reason "Spam bot"
```

### Programmatic IP Management

```python
from ip_tracking.models import BlockedIP

# Block an IP programmatically
BlockedIP.objects.create(
    ip_address='192.168.1.100',
    reason='Malicious activity'
)

# Check if an IP is blocked
if BlockedIP.is_blocked('192.168.1.100'):
    print("IP is blocked")

# Unblock an IP
BlockedIP.objects.filter(ip_address='192.168.1.100').delete()

# List all blocked IPs
blocked_ips = BlockedIP.objects.all()
for blocked_ip in blocked_ips:
    print(f"{blocked_ip.ip_address} - {blocked_ip.reason}")
```

## Usage Examples

### Querying Request Logs

```python
from ip_tracking.models import RequestLog
from django.utils import timezone
from datetime import timedelta

# Get all requests from a specific IP
ip_requests = RequestLog.objects.filter(ip_address='192.168.1.1')

# Get requests from the last hour
recent_requests = RequestLog.objects.filter(
    timestamp__gte=timezone.now() - timedelta(hours=1)
)

# Get requests to admin paths
admin_requests = RequestLog.objects.filter(path__startswith='/admin/')

# Count requests per IP
from django.db.models import Count
ip_counts = RequestLog.objects.values('ip_address').annotate(
    count=Count('id')
).order_by('-count')
```

### Django Admin Integration

To view logs and manage blocked IPs in Django admin, add to your `admin.py`:

```python
from django.contrib import admin
from ip_tracking.models import RequestLog, BlockedIP

@admin.register(RequestLog)
class RequestLogAdmin(admin.ModelAdmin):
    list_display = ['ip_address', 'path', 'timestamp']
    list_filter = ['timestamp']
    search_fields = ['ip_address', 'path']
    readonly_fields = ['ip_address', 'path', 'timestamp']
    ordering = ['-timestamp']

@admin.register(BlockedIP)
class BlockedIPAdmin(admin.ModelAdmin):
    list_display = ['ip_address', 'reason', 'created_at']
    list_filter = ['created_at']
    search_fields = ['ip_address', 'reason']
    ordering = ['-created_at']
    
    def get_readonly_fields(self, request, obj=None):
        if obj:  # Editing existing object
            return ['created_at']
        return []
```

## Security Considerations

- **Privacy**: Consider anonymizing IP addresses for GDPR compliance
- **Storage**: Implement log rotation to manage database size
- **Performance**: Monitor database performance with high traffic
- **Retention**: Set up automated cleanup of old logs

## Performance Tips

- Consider using async logging for high-traffic sites
- Implement log aggregation for better performance
- Use database partitioning for large datasets
- Consider Redis caching for frequent IP lookups

## Troubleshooting

### Common Issues

1. **Middleware not logging**: Ensure middleware is properly registered in settings
2. **Database errors**: Run migrations and check database permissions
3. **IP not captured**: Check proxy configuration and headers

### Debug Mode

Enable debug logging to troubleshoot issues:

```python
LOGGING = {
    'loggers': {
        'ip_tracking.middleware': {
            'level': 'DEBUG',
        },
    },
}
```

This IP tracking implementation provides a solid foundation for monitoring and analyzing web traffic while maintaining good performance and security practices.