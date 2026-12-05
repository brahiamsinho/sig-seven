from django.test import SimpleTestCase, override_settings
from rest_framework.test import APIRequestFactory

from infraestructura.api.photo_search import PhotoThrottle


class PhotoThrottleClientTests(SimpleTestCase):
    def key(self, forwarded):
        request = APIRequestFactory().post('/', REMOTE_ADDR='10.0.0.2', HTTP_X_FORWARDED_FOR=forwarded)
        return PhotoThrottle().get_cache_key(request, None)

    @override_settings(BEHIND_PROXY=True)
    def test_behind_the_proxy_each_client_has_its_own_limit(self):
        self.assertNotEqual(self.key('203.0.113.1'), self.key('203.0.113.2'))

    @override_settings(BEHIND_PROXY=False)
    def test_without_proxy_the_forwarded_header_cannot_evade_the_limit(self):
        self.assertEqual(self.key('203.0.113.1'), self.key('203.0.113.2'))
