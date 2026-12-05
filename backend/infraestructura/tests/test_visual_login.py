from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings


@override_settings(UAGRM_VISUAL_ENABLED=True)
class VisualLoginTests(TestCase):
    def setUp(self):
        get_user_model().objects.create_user(username='demo', password='example-password')

    def test_login_and_invalid_credentials(self):
        url = '/api/infraestructura/login/'
        response = self.client.post(url, {'username': 'demo', 'password': 'example-password'}, secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['token'])
        bad = self.client.post(url, {'username': 'demo', 'password': 'wrong'}, secure=True)
        self.assertEqual(bad.status_code, 400)

    def test_visual_endpoint_rejects_unauthenticated_request(self):
        response = self.client.post('/api/infraestructura/reconocer-modulo/', {}, secure=True,
                                    HTTP_X_PHOTO_EXTERNAL_CONSENT='yes')
        self.assertEqual(response.status_code, 401)
