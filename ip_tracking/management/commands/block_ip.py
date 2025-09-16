from django.core.management.base import BaseCommand, CommandError
from django.core.exceptions import ValidationError
from ip_tracking.models import BlockedIP
import ipaddress


class Command(BaseCommand):
    help = 'Block an IP address by adding it to the BlockedIP model'
    
    def add_arguments(self, parser):
        parser.add_argument(
            'ip_address',
            type=str,
            help='IP address to block (IPv4 or IPv6)'
        )
        parser.add_argument(
            '--reason',
            type=str,
            default='',
            help='Reason for blocking this IP address'
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force block even if IP is already blocked (updates reason)'
        )
    
    def handle(self, *args, **options):
        ip_address = options['ip_address']
        reason = options['reason']
        force = options['force']
        
        # Validate IP address format
        try:
            ipaddress.ip_address(ip_address)
        except ValueError:
            raise CommandError(f'Invalid IP address format: {ip_address}')
        
        try:
            # Check if IP is already blocked
            blocked_ip, created = BlockedIP.objects.get_or_create(
                ip_address=ip_address,
                defaults={'reason': reason}
            )
            
            if created:
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Successfully blocked IP address: {ip_address}'
                    )
                )
                if reason:
                    self.stdout.write(f'Reason: {reason}')
            else:
                if force:
                    # Update the reason if force is used
                    blocked_ip.reason = reason
                    blocked_ip.save()
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'Updated blocked IP address: {ip_address}'
                        )
                    )
                    if reason:
                        self.stdout.write(f'New reason: {reason}')
                else:
                    self.stdout.write(
                        self.style.WARNING(
                            f'IP address {ip_address} is already blocked.'
                        )
                    )
                    self.stdout.write(
                        'Use --force to update the reason.'
                    )
                    
        except ValidationError as e:
            raise CommandError(f'Validation error: {e}')
        except Exception as e:
            raise CommandError(f'Error blocking IP address: {e}')
        
        # Display current blocked IP count
        total_blocked = BlockedIP.objects.count()
        self.stdout.write(
            f'Total blocked IP addresses: {total_blocked}'
        )