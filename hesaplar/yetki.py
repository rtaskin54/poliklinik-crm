from functools import wraps

from django.core.exceptions import PermissionDenied


def rol_gerekli(*roller):
    """Görünümü yalnızca verilen rollerdeki Kullanıcılara açar (giriş zorunluluğu middleware'de)."""

    def dekorator(gorunum):
        @wraps(gorunum)
        def sarmal(request, *args, **kwargs):
            if request.user.rol not in roller:
                raise PermissionDenied
            return gorunum(request, *args, **kwargs)

        return sarmal

    return dekorator
