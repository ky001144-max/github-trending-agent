import re
from urllib.parse import urlsplit


def normalize_url(value):
    if not isinstance(value, str):
        raise ValueError('invalid URL')
    url = urlsplit(value.strip())
    if url.scheme not in ('http', 'https') or url.netloc.lower() not in ('github.com', 'www.github.com'):
        raise ValueError('only GitHub repository URLs are allowed')
    parts = url.path.strip('/').split('/')
    if len(parts) < 2 or (len(parts) > 2 and parts[2] not in ('tree', 'blob', 'issues', 'pull', 'pulls', 'releases', 'wiki', 'discussions', 'actions', 'commit', 'commits')):
        raise ValueError('invalid repository path')
    owner, repo = parts[:2]
    repo = re.sub(r'\.git$', '', repo, flags=re.I)
    if not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})', owner) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,100}', repo) or repo in ('.', '..'):
        raise ValueError('invalid owner/repository')
    if owner.lower() in ('settings', 'search', 'topics', 'collections', 'marketplace', 'orgs', 'users', 'features', 'sponsors'):
        raise ValueError('not a repository URL')
    return f'https://github.com/{owner.lower()}/{repo.lower()}'
