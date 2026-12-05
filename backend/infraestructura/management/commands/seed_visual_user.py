from getpass import getpass

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Crea un usuario de prueba sin privilegios para reconocimiento visual.'

    def add_arguments(self, parser):
        parser.add_argument('--username', required=True, help='Nombre del usuario de prueba.')

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError('Este comando solo está disponible en desarrollo.')
        username = options['username'].strip()
        if not username or get_user_model().objects.filter(username=username).exists():
            raise CommandError('El usuario no es válido o ya existe; no se modificó ninguna cuenta.')
        password = getpass('Contraseña de prueba: ')
        if not password:
            raise CommandError('La contraseña no puede estar vacía.')
        get_user_model().objects.create_user(username=username, password=password)
        self.stdout.write(self.style.SUCCESS('Usuario de prueba creado sin privilegios.'))
