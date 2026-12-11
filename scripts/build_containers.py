"""Build images from a minimal context, including on restricted Windows workspaces."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--service', choices=['web', 'pipeline', 'all'], default='all')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix='saguaro-docker-') as temporary:
        context = Path(temporary)
        for name in ['deploy', 'src']:
            shutil.copytree(root / name, context / name, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        for name in ['pyproject.toml', 'requirements-lock.txt', 'README.md']:
            shutil.copyfile(root / name, context / name)
        for service in (['web', 'pipeline'] if args.service == 'all' else [args.service]):
            subprocess.run(['docker', 'build', '-f', str(context / 'deploy' / ('Dockerfile.' + service)),
                            '-t', 'saguarodata-' + service + ':local', str(context)], check=True)


if __name__ == '__main__':
    main()
