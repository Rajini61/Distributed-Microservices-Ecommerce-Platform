from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Disabled: Django createsuperuser command is unavailable in ShopZen.'

    def handle(self, *args, **options):
        raise CommandError(
            'createsuperuser is disabled. ShopZen accounts are managed by the application; '
            'create or manage administrator accounts from the application, not Django admin.'
        )
