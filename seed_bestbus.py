from django.core.management.base import BaseCommand
from booking.seed import seed_database


class Command(BaseCommand):
    help = 'Seed the BestBus database with Indian cities, operators, RTCs, bus schedules, offers, and owner account.'

    def handle(self, *args, **options):
        seed_database()
        self.stdout.write(self.style.SUCCESS('BestBus database seeded successfully!'))
