#!/usr/bin/env python3
"""Build blaise and run its desktop test in each backend's Native SDK.

usage: platforms.py [all|BACKEND] [--mode release|debug] [--build-only]
       platforms.py --list
"""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def _native_root():
    """Return Native's checkout, fetching the pinned one unless NATIVE_ROOT
    names another. The Makefile exports NATIVE_ROOT even when it is the
    default clone, which may not have been fetched yet."""
    named = os.environ.get('NATIVE_ROOT')
    if named and Path(named).resolve() != ROOT / 'build/deps/native':
        return Path(named).resolve()
    return Path(subprocess.run(
        ['sh', str(ROOT / 'scripts/build/fetch_native.sh')], check=True,
        capture_output=True, text=True).stdout.strip()).resolve()


NATIVE = _native_root()
PLATFORMS = json.loads((ROOT / 'scripts/build/platforms.json').read_text())
TIMEOUT = 1800
BUILD_TYPES = {'release': 'Release', 'debug': 'Debug'}


def _resolve_images():
    """Rebuild local SDKs when their Dockerfile or copied patches change.

    The SDL2 tag matches the Makefile. Native SDK contexts include patches
    and installers, so hash every file in those contexts as well.
    """
    for spec in PLATFORMS.values():
        if 'dockerfile' in spec and ':' not in spec['image']:
            context = Path(spec['dockerfile'].format(root=ROOT, native=NATIVE))
            digest = hashlib.sha256((context / 'Dockerfile').read_bytes())
            inputs = (sorted(context.rglob('*'))
                      if '{native}' in spec['dockerfile'] else [])
            for path in inputs:
                if path.is_file() and path.name != 'Dockerfile':
                    digest.update(path.relative_to(context).as_posix().encode())
                    digest.update(b'\0')
                    digest.update(path.read_bytes())
            spec['image'] += ':' + digest.hexdigest()[:12]


_resolve_images()


def build_dir(name, mode):
    """Return where a backend builds; launch.json uses the same path."""
    return ROOT / 'build/platforms' / name / mode


def gem_runtime_docker_args(spec):
    """Use an explicitly selected local GEM server with the published SDK."""
    if spec.get('session') != 'gemix':
        return []
    selection = ROOT / 'build/gem-runtime.path'
    named = os.environ.get('GEM_RUNTIME_ROOT')
    if named is None and selection.is_file():
        named = selection.read_text().strip()
    if not named:
        return []
    runtime = Path(named).expanduser().resolve()
    server = runtime / 'core/gemd'
    if not server.is_file() or not (runtime / 'lib/libaes.so').is_file():
        raise RuntimeError(f'Incomplete GEM runtime: {runtime}; rebuild it or '
                           'clear GEM_RUNTIME_ROOT and build/gem-runtime.path')
    print(f'GEM runtime: {runtime}', file=sys.stderr)
    return ['-v', f'{runtime}:{runtime}:ro', '-e', f'GEMD_BIN={server}']


def ensure_image(spec):
    """Build an SDK image that is not on Docker Hub from its Dockerfile."""
    if 'dockerfile' not in spec:
        return True
    image = spec['image']
    if subprocess.run(['docker', 'image', 'inspect', image],
                      capture_output=True).returncode == 0:
        return True
    context = spec['dockerfile'].format(root=ROOT, native=NATIVE)
    return subprocess.run(['docker', 'build', '-t', image, context]
                          ).returncode == 0


def run_one(name, mode, build_only, resources_only=False):
    """Return 'passed', or the failing stage."""
    spec = PLATFORMS[name]
    if not ensure_image(spec):
        return 'image build failed'
    build = build_dir(name, mode)
    resource_args = []
    if any('CMAKE_TOOLCHAIN_FILE' in part for part in spec['cmake']):
        outcome = run_one('linux-sdl2', 'release', True, resources_only=True)
        if outcome != 'passed':
            return f'host resources: {outcome}'
        resource_cpp = build_dir('linux-sdl2', 'release') / 'resources/blaise.cpp'
        resource_args = [f'-DBLAISE_RESOURCE_CPP={resource_cpp}']
    if os.environ.get('BLAISE_VERSION'):
        resource_args.append(f'-DBLAISE_VERSION={os.environ["BLAISE_VERSION"]}')
    docker = ['docker', 'run', '--rm', '--init', '-u',
              f'{os.getuid()}:{os.getgid()}', '-e', 'HOME=/tmp',
              '-e', 'ASAN_OPTIONS=detect_leaks=0', '-v', f'{ROOT}:{ROOT}',
              '-v', f'{NATIVE}:{NATIVE}', '-w', str(ROOT),
              *gem_runtime_docker_args(spec), spec['image']]
    stages = {
        'configure': ['cmake', '-S', '.', '-B', str(build),
                      f'-DNATIVE_ROOT={NATIVE}',
                      f'-DCMAKE_BUILD_TYPE={BUILD_TYPES[mode]}',
                      *resource_args,
                      *[part.format(native=NATIVE) for part in spec['cmake']]],
        'build': ['cmake', '--build', str(build), f'-j{os.cpu_count() or 8}',
                  '--target',
                  *(['blaise_resources'] if resources_only else
                    ['blaise', 'test_desktop'])],
    }
    # Cross builds have no 'run': their test runs on the target machine.
    if not build_only and 'run' in spec:
        run = [part.format(native=NATIVE) for part in spec['run']]
        stages['test'] = run + [str(build / 'bin/test_desktop')]
    build.mkdir(parents=True, exist_ok=True)
    for stage, command in stages.items():
        with (build / f'{stage}.log').open('w') as log:
            result = subprocess.run(docker + command, stdout=log,
                                    stderr=subprocess.STDOUT,
                                    timeout=TIMEOUT)
        if result.returncode != 0:
            return f'{stage} failed ({result.returncode})'
    return 'passed'


def main():
    arguments = sys.argv[1:]
    if '--list' in arguments:
        print('\n'.join(PLATFORMS))
        return 0
    build_only = '--build-only' in arguments
    mode = 'release'
    if '--mode' in arguments:
        mode = arguments[arguments.index('--mode') + 1]
    wanted = arguments[0] if arguments and arguments[0] != '--mode' else 'all'
    if wanted != 'all' and wanted not in PLATFORMS:
        sys.exit(f'unknown backend {wanted}')
    names = list(PLATFORMS) if wanted == 'all' else [wanted]
    failed = False
    for name in names:
        outcome = run_one(name, mode, build_only)
        print(f'{name}: {outcome}', flush=True)
        if build_only and outcome != 'passed':
            log = build_dir(name, mode) / 'build.log'
            if log.exists():
                print(log.read_text()[-4000:], flush=True)
        failed |= outcome != 'passed'
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
