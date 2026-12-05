import logging

from django.conf import settings
from django.core.cache import cache
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import IsAuthenticated

from ocr.services.images import InvalidPhoto, prepare_photo

from ..services.visual_candidates import locate_visual_labels
from .photo_search import MAX_REQUEST_BYTES, PhotoParser, PhotoThrottle, PhotoTooLarge, PhotoUnavailable, _slots
from .serializers import serialize_candidate

logger = logging.getLogger(__name__)


class VisualPhotoView(APIView):
    parser_classes = [PhotoParser]
    renderer_classes = [JSONRenderer]
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    throttle_classes = [PhotoThrottle]
    analyzer = None

    def post(self, request):
        if not getattr(settings, 'UAGRM_VISUAL_ENABLED', False):
            raise PhotoUnavailable('El reconocimiento visual experimental está deshabilitado.')
        if request.headers.get('X-Photo-External-Consent') != 'yes':
            raise PermissionDenied('Se requiere autorización para enviar la fotografía a OpenAI.')
        if not settings.DEBUG and not request.is_secure():
            raise PermissionDenied('El análisis por fotografía requiere HTTPS.')
        try:
            length = int(request.META.get('CONTENT_LENGTH') or '')
            if length <= 0:
                raise ValueError
        except ValueError as error:
            raise ValidationError({'photo': ['La carga debe indicar su tamaño.']}) from error
        if length > MAX_REQUEST_BYTES:
            raise PhotoTooLarge()
        if not _slots.acquire(blocking=False):
            raise PhotoUnavailable()
        try:
            photo = request.FILES['photo']
            try:
                prepare_photo(photo)
                photo.seek(0)
                content = photo.read()
            except InvalidPhoto as error:
                raise ValidationError({'photo': [str(error)]}) from error
            # Limita el gasto accidental por proceso; no es un control de acceso.
            if cache.add('visual_photo_limit', 1, timeout=3600):
                count = 1
            else:
                count = cache.incr('visual_photo_limit')
            if count > 10:
                raise PhotoUnavailable('Se alcanzó el límite temporal de análisis.')
            try:
                names = self.analyzer(content)
            except Exception as error:
                # Sin el mensaje del proveedor: puede incluir datos de la solicitud.
                logger.warning('Fallo del reconocimiento visual: %s status=%s code=%s', type(error).__name__,
                               getattr(error, 'status_code', None), getattr(error, 'code', None))
                raise PhotoUnavailable() from None
            candidates = [
                {**serialize_candidate(match), 'name': name} if match else {
                    'name': name, 'category': 'Módulo', 'evidence': {'label': 'Candidato visual experimental'},
                    'zone': None, 'element_id': None, 'element_code': None, 'geometry': None,
                    'verification_status': 'NO_VERIFICADO', 'source': 'Dataset de prueba', 'attribution': '',
                } for name, match in locate_visual_labels(names)
            ]
            located = any(candidate['element_id'] is not None for candidate in candidates)
            return Response({
                'status': 'AMBIGUOUS' if candidates else 'INSUFFICIENT',
                'candidates': candidates,
                'warnings': ['Reconocimiento experimental; los candidatos y su ubicación no están verificados.'
                             if located else
                             'Reconocimiento experimental; los candidatos no están verificados ni ubicados.'],
            }, headers={'Cache-Control': 'no-store'})
        finally:
            _slots.release()
