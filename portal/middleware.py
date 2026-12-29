from django.utils.cache import add_never_cache_headers


class NoCacheDynamicPagesMiddleware:
    """Prevent CDN and browser caching/bfcache of dynamic pages and CSRF tokens."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if not request.path.startswith('/static/'):
            add_never_cache_headers(response)
            response['Cache-Control'] = 'private, no-store, no-cache, must-revalidate, max-age=0'
            response['Pragma'] = 'no-cache'
        return response
