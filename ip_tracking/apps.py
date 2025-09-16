from django.apps import AppConfig


class IpTrackingConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'ip_tracking'
    verbose_name = 'IP Tracking'
    
    def ready(self):
        """
        Called when the app is ready.
        This is where you can perform any app-specific initialization.
        """
        pass