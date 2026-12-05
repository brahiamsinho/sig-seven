from django.conf import settings
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.exceptions import PermissionDenied
from rest_framework.throttling import SimpleRateThrottle


class LoginThrottle(SimpleRateThrottle):
    scope = 'visual_login'
    rate = '5/min'

    def get_cache_key(self, request, view):
        return self.cache_format % {'scope': self.scope, 'ident': self.get_ident(request)}


class VisualLoginView(ObtainAuthToken):
    throttle_classes = [LoginThrottle]

    def post(self, request, *args, **kwargs):
        if not settings.DEBUG and not request.is_secure():
            raise PermissionDenied('El inicio de sesión requiere HTTPS.')
        response = super().post(request, *args, **kwargs)
        response['Cache-Control'] = 'no-store'
        return response
