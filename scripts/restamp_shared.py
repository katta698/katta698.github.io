"""Refresh only existing literal shared asset hashes in tracked site HTML."""
import re
import subprocess
from asset_version import JS_VERSION, CSS_VERSION, REPO_ROOT

TOKEN = re.compile(rb'(/blog/assets/(?:blog\.css|site-footer\.css|(?:blog|hero-media|site-footer|occasion-banner)\.js)\?v=)[a-f0-9]{8}(?![a-zA-Z0-9])')


def stamp(content):
    def replace(match):
        url = match[1]
        return url + (CSS_VERSION if url.endswith(b'/blog.css?v=') else JS_VERSION).encode()
    return TOKEN.sub(replace, content)


def main():
    paths = subprocess.check_output(['git', 'ls-files', '-z', '--', '*.html'], cwd=REPO_ROOT)
    changed = []
    for name in paths.decode().split('\0'):
        if not name or ('/' in name and name.split('/')[0] not in
                        {'blog','connect','data','intelligence','observability','today','reinvent-2026','how-this-was-made'}
                        and name != '_templates/arch-post-template.html'):
            continue
        path = REPO_ROOT / name
        if path.is_symlink() or not path.is_file():
            raise RuntimeError('Full clean checkout required: ' + name)
        old = path.read_bytes()
        # The standalone Connect page only loads the occasion banner. Its
        # version belongs to Connect, not the site's combined theme bundle.
        if name == 'connect/index.html' and b'/blog/assets/site-footer.js' not in old:
            continue
        new = stamp(old)
        if new != old:
            path.write_bytes(new)
            changed.append(name)
    print(len(changed), 'pages updated')
    if changed:
        subprocess.run(['git','add','--',*changed], cwd=REPO_ROOT, check=True)


if __name__ == '__main__':
    main()
