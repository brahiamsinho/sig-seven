import unicodedata
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import resolve
from rest_framework.test import APIClient

from infraestructura.models import SpatialElement, VerificationStatus

from .support import building_polygon, seed_base
from .test_visual_photo import image

URL = '/api/infraestructura/reconocer-modulo/'
LABEL = 'módulo 264 ing comercial'


@override_settings(UAGRM_VISUAL_ENABLED=True)
class VisualCandidateLocationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        base = seed_base()
        cls.element = SpatialElement.objects.create(
            code='OSM-W250729558', name='Módulo 264', geometry=building_polygon(),
            zone=base['zone'], category=base['building'], source=base['osm'])

    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.client.force_authenticate(user=get_user_model().objects.create_user(username='locator'))

    def recognize(self, *labels):
        with patch.dict(resolve(URL).func.view_initkwargs, analyzer=lambda _: list(labels)):
            response = self.client.post(URL, {'photo': image()}, secure=True, HTTP_X_PHOTO_EXTERNAL_CONSENT='yes')
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_linked_label_returns_the_catalog_building_without_claiming_verification(self):
        # The classifier file stores accents decomposed (NFD).
        label = unicodedata.normalize('NFD', LABEL)
        body = self.recognize(label)
        candidate, = body['candidates']
        self.assertEqual(candidate['name'], label)
        self.assertEqual(candidate['element_id'], self.element.pk)
        self.assertEqual(candidate['element_code'], 'OSM-W250729558')
        self.assertEqual(candidate['zone'], self.element.zone.code)
        self.assertEqual(candidate['geometry']['type'], 'Polygon')
        self.assertEqual(candidate['source'], 'OSM')
        self.assertEqual(candidate['verification_status'], self.element.verification_status)
        self.assertIn('sin verificar', candidate['evidence']['label'])
        self.assertEqual(body['status'], 'AMBIGUOUS')
        self.assertIn('ubicación no están verificados', body['warnings'][0])

    def test_modules_225_and_244_resolve_to_their_buildings(self):
        for code in ('OSM-W576077699', 'OSM-R3366925'):
            SpatialElement.objects.create(
                code=code, name=code, geometry=self.element.geometry, zone=self.element.zone,
                category=self.element.category, source=self.element.source)
        body = self.recognize('Modulo 225', unicodedata.normalize('NFD', 'módulo 244 administración'))
        self.assertEqual([candidate['element_code'] for candidate in body['candidates']],
                         ['OSM-W576077699', 'OSM-R3366925'])

    def test_unlinked_or_missing_buildings_stay_without_location(self):
        body = self.recognize('Modulo sin vincular', 'módulo 265 ing financiera')
        for candidate in body['candidates']:
            self.assertIsNone(candidate['element_id'])
            self.assertIsNone(candidate['geometry'])
        self.assertIn('ni ubicados', body['warnings'][0])

    def test_provider_failure_is_logged_without_its_message(self):
        class ProviderError(Exception):
            status_code = 429
            code = 'rate_limit_exceeded'

        def fail(_):
            raise ProviderError('sensitive provider detail')

        with patch.dict(resolve(URL).func.view_initkwargs, analyzer=fail), \
                self.assertLogs('infraestructura.api.visual_photo', 'WARNING') as logs:
            response = self.client.post(URL, {'photo': image()}, secure=True, HTTP_X_PHOTO_EXTERNAL_CONSENT='yes')
        self.assertEqual(response.status_code, 503)
        output = '\n'.join(logs.output)
        self.assertIn('ProviderError status=429 code=rate_limit_exceeded', output)
        self.assertNotIn('sensitive', output + response.content.decode())

    def test_rejected_building_is_not_offered(self):
        SpatialElement.objects.filter(pk=self.element.pk).update(verification_status=VerificationStatus.REJECTED)
        candidate, = self.recognize(LABEL)['candidates']
        self.assertIsNone(candidate['element_id'])
