from urllib.parse import urlsplit

from rest_framework.pagination import PageNumberPagination


def _relatif(url):
    """« http://hote/api/v1/x/?page=2 » -> « /api/v1/x/?page=2 » (forme de la spécification)."""
    if url is None:
        return None
    parties = urlsplit(url)
    return parties.path + (f"?{parties.query}" if parties.query else "")


class PaginationStandard(PageNumberPagination):
    """?page=1&pageSize=20 : 20 par défaut, 100 au maximum.

    Le middleware camelCase transforme `pageSize` en `page_size` avant la vue.
    Réponse : {count, next, previous, results}, avec des liens relatifs.
    """

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100

    def get_next_link(self):
        return _relatif(super().get_next_link())

    def get_previous_link(self):
        return _relatif(super().get_previous_link())
