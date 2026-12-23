from django.core.management.base import BaseCommand

from cats.demo import seed


class Command(BaseCommand):
    help = "Add the demo Maine Coons. Safe to run more than once."

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS(f"Added {seed()} demo cats."))
