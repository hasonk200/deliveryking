"""Only serve the checked-in achievement assets, never the network or source data."""
from pathlib import Path
from urllib.parse import urlsplit

ASSETS = ('achievements-catalog.js', 'achievements-engine.js', 'achievements-facts.js', 'achievements-view.js', 'achievements.css')

def is_achievement_asset(url, origin):
    u = urlsplit(url)
    return u.scheme + '://' + u.netloc == origin and u.path in {'/' + name for name in ASSETS}

def serve_assets(route, root):
    name = urlsplit(route.request.url).path[1:]
    if name not in ASSETS or not (Path(root)/name).is_file():
        return route.abort()
    kind = 'text/css' if name.endswith('.css') else 'application/javascript'
    return route.fulfill(path=str(Path(root)/name), content_type=kind+'; charset=utf-8')
