"""Download pinned browser libraries once; no network is used by the application."""
from pathlib import Path
from urllib.request import urlopen
import io
import tarfile

ROOT = Path(__file__).resolve().parent / 'static' / 'vendor'

def prepare() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    with urlopen('https://cdn.plot.ly/plotly-2.35.2.min.js', timeout=60) as response:
        content = response.read()
    if len(content) < 1_000_000:
        raise RuntimeError('Plotly download incomplete')
    (ROOT / 'plotly.min.js').write_bytes(content)
    with urlopen('https://registry.npmjs.org/mathjax/-/mathjax-3.2.2.tgz', timeout=60) as response:
        archive = response.read()
    # Copy only es5 assets; never extract archive paths directly.
    with tarfile.open(fileobj=io.BytesIO(archive), mode='r:gz') as tar:
        for member in tar.getmembers():
            if member.isfile() and member.name == 'package/LICENSE':
                target = ROOT / 'mathjax' / 'LICENSE'
                target.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(member) as source:
                    target.write_bytes(source.read())
            if member.isfile() and member.name.startswith('package/es5/'):
                relative = Path(member.name.removeprefix('package/es5/'))
                if relative.is_absolute() or '..' in relative.parts:
                    raise RuntimeError('Unsafe asset archive')
                target = ROOT / 'mathjax' / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(member) as source:
                    target.write_bytes(source.read())
    assert (ROOT / 'mathjax' / 'tex-svg.js').stat().st_size > 100_000
    print('Offline assets ready: Plotly 2.35.2, MathJax 3.2.2')

if __name__ == '__main__':
    prepare()
