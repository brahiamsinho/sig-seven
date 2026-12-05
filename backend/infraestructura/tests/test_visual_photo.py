from io import BytesIO
from unittest.mock import patch

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import resolve
from PIL import Image
from rest_framework.test import APIClient


def image():
    data = BytesIO()
    Image.new('RGB', (40, 40), 'blue').save(data, 'PNG')
    return SimpleUploadedFile('test.png', data.getvalue(), content_type='image/png')


@override_settings(UAGRM_VISUAL_ENABLED=True)
class VisualPhotoTests(TestCase):
    url = '/api/infraestructura/reconocer-modulo/'

    def setUp(self):
        cache.clear()
        self.client = APIClient()
        user = get_user_model().objects.create_user(username='visual-test', password='not-a-real-secret')
        self.client.force_authenticate(user=user)

    @override_settings(UAGRM_VISUAL_ENABLED=False)
    def test_disabled_by_default_never_calls_provider(self):
        from unittest.mock import Mock
        analyze = Mock()
        with patch.dict(resolve(self.url).func.view_initkwargs, analyzer=analyze):
            response = self.client.post(self.url, {'photo': image()}, secure=True,
                                        HTTP_X_PHOTO_EXTERNAL_CONSENT='yes')
        self.assertEqual(response.status_code, 503)
        analyze.assert_not_called()

    def test_explicit_consent_is_required(self):
        from unittest.mock import Mock
        analyze = Mock()
        with patch.dict(resolve(self.url).func.view_initkwargs, analyzer=analyze):
            response = self.client.post(self.url, {'photo': image()}, secure=True)
        self.assertEqual(response.status_code, 403)
        analyze.assert_not_called()

    def test_experimental_result_is_not_a_verified_match(self):
        with patch.dict(resolve(self.url).func.view_initkwargs,
                        analyzer=lambda _: ['Modulo 225', 'Modulo 236 FICCT']):
            response = self.client.post(self.url, {'photo': image()}, secure=True,
                                        HTTP_X_PHOTO_EXTERNAL_CONSENT='yes')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Cache-Control'], 'no-store')
        self.assertEqual(response.json()['status'], 'AMBIGUOUS')
        self.assertEqual(len(response.json()['candidates']), 2)

    def test_invalid_photo_does_not_call_provider(self):
        from unittest.mock import Mock
        analyze = Mock()
        with patch.dict(resolve(self.url).func.view_initkwargs, analyzer=analyze):
            response = self.client.post(self.url, {'photo': SimpleUploadedFile('x.jpg', b'bad')},
                                        secure=True, HTTP_X_PHOTO_EXTERNAL_CONSENT='yes')
        self.assertEqual(response.status_code, 400)
        analyze.assert_not_called()

    def test_hourly_cap_prevents_additional_provider_call(self):
        from unittest.mock import Mock
        analyze = Mock(return_value=[])
        cache.set('visual_photo_limit', 10, timeout=3600)
        with patch.dict(resolve(self.url).func.view_initkwargs, analyzer=analyze):
            response = self.client.post(self.url, {'photo': image()}, secure=True,
                                        HTTP_X_PHOTO_EXTERNAL_CONSENT='yes')
        self.assertEqual(response.status_code, 503)
        analyze.assert_not_called()
