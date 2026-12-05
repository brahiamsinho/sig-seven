from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command, CommandError
from django.test import TestCase, override_settings


class SeedVisualUserTests(TestCase):
    @override_settings(DEBUG=True)
    def test_creates_non_privileged_user_and_preserves_existing_user(self):
        with patch('infraestructura.management.commands.seed_visual_user.getpass', return_value='test-password'):
            call_command('seed_visual_user', username='sample', stdout=StringIO())
        user = get_user_model().objects.get(username='sample')
        self.assertTrue(user.check_password('test-password'))
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        with patch('infraestructura.management.commands.seed_visual_user.getpass', return_value='new-password'):
            with self.assertRaises(CommandError):
                call_command('seed_visual_user', username='sample', stdout=StringIO())
        user.refresh_from_db()
        self.assertTrue(user.check_password('test-password'))

    @override_settings(DEBUG=False)
    def test_refuses_outside_development(self):
        with self.assertRaises(CommandError):
            call_command('seed_visual_user', username='sample', stdout=StringIO())
