"""Do not silently skip the Data series when a workstation is ahead of main."""
import sys
from check_sources import series_of
from validate_arch_post import series_for_slug


def check(path, slug):
    key, spec = series_for_slug(slug)
    if (key != 'datalab' or spec.get('file_prefix') != 'data-' or series_of(path) != 'data'):
        raise SystemExit('Data post held: publish the reviewed data- source and series rules first.')
    print('Data validator routes:', key, series_of(path))


if __name__ == '__main__':
    if len(sys.argv) == 1:
        # Full-site preflight must catch a broken registry even before Data #01.
        check("posts/data-01-routing-probe.html", "data-01-routing-probe")
        from pathlib import Path
        import yaml
        for source in sorted((Path(__file__).resolve().parents[1] / "posts").glob("data-*.html")):
            front = source.read_text(encoding="utf-8-sig").split("---", 2)
            if len(front) != 3 or front[0].strip():
                raise SystemExit(f"Missing front matter in {source.name}")
            check(str(source), yaml.safe_load(front[1])["slug"])
    else:
        check(*sys.argv[1:])
