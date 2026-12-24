# SPDX-License-Identifier: MPL-2.0
"""Build a native preview using the CI-pinned DynLex or patched 2026.49.0."""
import argparse
import concurrent.futures
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
UNITS = re.search(r'^library_units="([^"]+)"', (ROOT / 'build.sh').read_text(), re.M)[1].split()


def normalize(source):
    # Adapt pre-2026.49 spellings in the staging tree only. Keep quoted text,
    # comments and unrelated "cad divided by" patterns unchanged.
    source = re.sub(r'^import (.+)$', lambda match: match[0].replace('\\', '/'), source, flags=re.M)
    source = re.sub(r'^([ \t]*)print (.+) as a line[ \t]*$', r'\1print line \2', source, flags=re.M)
    if 'the remainder of ' not in source and 'the inverse of ' not in source:
        return source

    def convert(match):
        code = match[0]
        if code.startswith(('"', '#')):
            return code
        code = code.replace('the inverse of ', 'not ')
        # Match the innermost remainder first (e.g. TrueType row padding).
        while 'the remainder of ' in code:
            left, _, right = code.rpartition('the remainder of ')
            numerator, separator, denominator = right.partition(' divided by ')
            if not separator:
                break
            code = left + numerator + ' mod ' + denominator
        return code

    return re.sub(r'"(?:\\.|[^"\\])*"|#[^\n]*|[^"#\n]+', convert, source)


def libraries(target):
    if target == 'win32':
        return ['-lglfw3dll', '-lvulkan-1', '-lfreetype', '-llibpng16', '-lz', '-ldwmapi',
                '-luser32', '-lshell32', '-lole32', '-luuid']
    flags = ['-lglfw', '-lvulkan', '-lfreetype', '-lpng', '-lz', '-lm', '-lpthread']
    if target == 'linux':
        flags.extend(['-lX11', '-ldl'])
    return flags


def copy_catalogues(destination):
    folder = destination / 'localisation/messages'
    folder.mkdir(parents=True, exist_ok=True)
    for locale in ('en', 'nl', 'lo'):
        shutil.copy2(ROOT / 'localisation/messages' / f'{locale}.json', folder)


def prepare(stage, target):
    copy_catalogues(stage)
    files = subprocess.check_output(['git', 'ls-files', '-z', '*.dl'], cwd=ROOT).decode().split('\0')
    for name in filter(None, files):
        path = stage / name
        path.parent.mkdir(parents=True, exist_ok=True)
        source = normalize((ROOT / name).read_text(encoding='utf-8-sig'))
        if target == 'darwin' and name in ('viewer/vulkan/context.dl', 'viewer/vulkan/renderer.dl'):
            source = source.replace('"vulkan", "vkCreateInstance"', '"obs_platform", "obs_create_instance"')
            source = source.replace('"vulkan", "vkCreateDevice"', '"obs_platform", "obs_create_device"')
        path.write_text(source, encoding='utf-8')
    generated = stage / 'generated'
    generated.mkdir(exist_ok=True)
    for tool in ['compose_modules', 'write_version']:
        dest = generated if tool == 'compose_modules' else generated / 'version.dl'
        subprocess.run([sys.executable, '-B', ROOT / f'tools/{tool}.py', '--root', ROOT,
                        '--out', dest], cwd=ROOT, check=True)
    style = {'win32': 'windows', 'darwin': 'macos', 'linux': 'linux'}[target]
    (generated / 'platform.dl').write_text(f'import ui/shell/window_style_{style}.dl\n')
    (generated / 'self_test.dl').write_text('to run bim app checks: ignore 0\n')
    for path in generated.glob('*.dl'):
        path.write_text(normalize(path.read_text(encoding='utf-8')), encoding='utf-8')


def build_objects(stage, compiler, jobs):
    sources = {'kernel': 'kernel/api/exposed.dl', 'app': 'ui/shell/main.dl'}
    sources.update({name: f'units/{name}/exposed.dl' for name in UNITS})
    identity = hashlib.sha256(compiler.read_bytes())
    for path in sorted(stage.rglob('*.dl')):
        identity.update(path.relative_to(stage).as_posix().encode() + b'\0' + path.read_bytes())
    key = identity.hexdigest()

    def compile_one(name):
        output = stage / f'{name}.o'
        marker = stage / f'{name}.digest'
        if output.exists() and marker.exists() and marker.read_text() == key:
            return output
        marker.unlink(missing_ok=True)
        flags = [] if name == 'app' else ['--no-main']
        log = stage / f'{name}.log'
        print('Compiling', name, flush=True)
        with log.open('w') as stream:
            result = subprocess.run([compiler, sources[name], '--no-incremental', '--emit-object',
                                     *flags, '-O0', '-o', output], cwd=stage, stdout=stream,
                                    stderr=subprocess.STDOUT)
        if result.returncode:
            print(log.read_text(errors='replace')[:3000], flush=True)
            raise RuntimeError(f'{name} failed, see {log}')
        marker.write_text(key)
        return output

    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        return list(pool.map(compile_one, sources))


def build_ifcx_save(stage, binary, target):
    """Build the pinned native adapter for the host, alongside the editor."""
    name = {'win32': 'obs_ifcx_save.dll', 'linux': 'libobs_ifcx_save.so',
            'darwin': 'libobs_ifcx_save.dylib'}[target]
    output = stage / 'rust-save'
    args = ['--locked', '--manifest-path', ROOT / 'exchange/ifcx/save/Cargo.toml',
            '--target-dir', output]
    subprocess.run(['cargo', 'test', *args], check=True)
    subprocess.run(['cargo', 'build', '--release', *args], check=True)
    shutil.copy2(output / 'release' / name, binary / name)


def check_windows(stage, compiler, binary, link, libraries, *, full=True):
    """Exercise the packaged objects on the host. Full suites run on Windows."""
    suites = {
        'kernel/api': ['link', 'mesh_round_trip', 'body_round_trip', 'construction_round_trip',
                       'wireframe_round_trip'],
        'ui/shell': ['platform'],
        'ifc': ['ifc_shaped_wall', 'project_identity'],
        'ui/panels': ['ui_layout', 'plan_pan'],
        'ui/editor': ['text_glyphs'],
        'localisation': ['text_atlas_paths', 'interface_language', 'lao_shaping'],
        'views/export': ['png_library'],
        'exchange/ifcx': ['ifcx_binary', 'ifcx_conformance', 'shared_schema', 'system_opening_save'],
    }
    if not full:
        suites = {}
    suites.setdefault('exchange/ifcx', []).append('ifcx_lossless')
    (stage / 'build').mkdir(exist_ok=True)
    checks = stage / 'checks'
    checks.mkdir(exist_ok=True)
    shutil.copytree(binary, checks, dirs_exist_ok=True, ignore=shutil.ignore_patterns('*.exe'))
    shutil.copytree(ROOT / 'ui/shell/fonts', stage / 'ui/shell/fonts', dirs_exist_ok=True)
    for folder, names in suites.items():
        for name in names:
            source = Path(folder) / 'tests' / (name + '.dl')
            expected = (ROOT / source.with_suffix('.expected.txt')).read_text(encoding='utf-8')
            obj, exe = checks / (name + '.o'), checks / (name + ('.exe' if sys.platform == 'win32' else ''))
            with (checks / (name + '.log')).open('w') as log:
                subprocess.run([compiler, source, '--no-incremental', '--emit-object', '-O0', '-o', obj],
                               cwd=stage, stdout=log, stderr=subprocess.STDOUT, check=True)
                subprocess.run([*link, obj, *libraries, '-o', exe], stdout=log,
                               stderr=subprocess.STDOUT, check=True)
            result = subprocess.run([exe], cwd=stage, capture_output=True, text=True,
                                    encoding='utf-8', timeout=120)
            (checks / (name + '.out')).write_text(result.stdout + result.stderr, encoding='utf-8')
            if result.returncode or result.stdout.rstrip() != expected.rstrip():
                raise RuntimeError(f'{name} failed, see {checks}')
            print('PASS', name, flush=True)


def desktop_link(link, target):
    """Use the Windows GUI subsystem only for the desktop executable."""
    return [*link, "-mwindows"] if target == "win32" else link


def check_windows_desktop(program):
    """Reject a console-subsystem binary before copying it into any release."""
    # PE32+ optional header starts after the signature and 20-byte COFF
    # header. Subsystem is a two-byte field at offset 68 in that header.
    with program.open("rb") as stream:
        dos = stream.read(64)
        stream.seek(int.from_bytes(dos[60:64], "little"))
        pe = stream.read(94)
    if (dos[:2] != b"MZ" or pe[:4] != b"PE\0\0" or pe[24:26] != b"\x0b\x02"
            or pe[92:94] != b"\x02\0"):
        raise RuntimeError(f"Expected a Windows GUI executable in {program}")


def link_and_package(stage, compiler, objects, target, windows_checks=False):
    package = stage / 'package'
    binary = package / 'bin'
    binary.mkdir(parents=True, exist_ok=True)
    build_ifcx_save(stage, binary, target)
    windows = target == 'win32'
    program = binary / ('open-bim-studio.exe' if windows else 'open-bim-studio')
    runtime = compiler.parent / 'libdynlex_runtime.a'
    cc = ['cc']
    sources = [ROOT / 'platform/obs_platform.c']
    flags = libraries(target)
    if windows:
        tools = Path(os.environ['DYNLEX_WINDOWS_TOOLCHAIN_ROOT'])
        deps = Path(os.environ['DYNLEX_WINDOWS_DEPENDENCY_ROOT'])
        cc = [tools / 'bin/cc.exe', '--target=x86_64-w64-mingw32']
        runtime = compiler.parent / 'windows-runtime/libdynlex_runtime.a'
        if not runtime.is_file() and compiler.parent.name == 'bin':
            # CMake-installed DynLex (the Windows compiler artifact).
            runtime = compiler.parent.parent / 'lib/dynlex/libdynlex_runtime.a'
        if not runtime.is_file():
            raise FileNotFoundError(runtime)
        flags.insert(0, f'-L{deps / "lib"}')
        for dll in (deps / 'bin').glob('*.dll'):
            shutil.copy2(dll, binary)
        dependency_tree = Path(os.environ.get('OBS_DEPENDENCY_TREE', compiler.parent.parent))
        install = stage / 'text-shaper'
        subprocess.run(['pwsh', '-NoProfile', '-File', ROOT / 'scripts/install-text-shaper-windows.ps1',
                        '-CompilerTree', dependency_tree, '-Output', binary, '-InstallRoot', install],
                       check=True)
        flags.insert(0, f'-L{install / "x64-windows-static-crt/lib"}')
        notices = package / 'licenses/vcpkg'
        notices.mkdir(parents=True, exist_ok=True)
        for notice in (deps / 'share').glob('*/copyright'):
            shutil.copy2(notice, notices / (notice.parent.name + '.txt'))
        shutil.copy2(tools / 'LICENSE.TXT', notices.parent / 'llvm-mingw.txt')
    elif target == 'darwin':
        prefix = subprocess.check_output(['brew', '--prefix'], text=True).strip()
        cc.append(f'-I{prefix}/include')
        flags += [f'-L{prefix}/lib', f'-Wl,-rpath,{prefix}/lib']
        if os.environ.get('OBS_MAC_HARFBUZZ'):
            bundled = package / 'lib/libharfbuzz.0.dylib'
            bundled.parent.mkdir(exist_ok=True)
            shutil.copy2(os.environ['OBS_MAC_HARFBUZZ'], bundled)
            flags += ['-Wl,-rpath,@executable_path/../lib', '-Xlinker', '-needed_library',
                      '-Xlinker', str(bundled)]
        else:
            flags.append('-Wl,-needed-lharfbuzz')
        sources.append(ROOT / 'platform/obs_macos_vulkan.c')
    # COFF and Mach-O lack GNU linker groups. Give duplicated callbacks a
    # unit-specific name while keeping compiler-generated shared constants.
    for index, obj in enumerate(objects):
        if obj.stem not in UNITS:
            continue
        nm = shutil.which('llvm-nm') or 'nm'
        symbols = subprocess.check_output([nm, '--format=posix', '--defined-only', '--extern-only', obj],
                                          text=True)
        rename = []
        for line in symbols.splitlines():
            symbol, kind, *_ = line.split()
            if kind == 'T' and 'obs' + obj.stem not in symbol:
                rename.append(f'{symbol} {symbol}_unit_{obj.stem}')
        if rename:
            mapping = obj.with_suffix('.symbols')
            mapping.write_text('\n'.join(rename) + '\n')
            renamed = obj.with_suffix('.linked.o')
            subprocess.run([shutil.which('llvm-objcopy') or 'objcopy', f'--redefine-syms={mapping}',
                            obj, renamed], check=True)
            objects[index] = renamed
    link = [*cc, '-std=c11', '-O2', *sources]
    libs = [obj for obj in objects if obj.stem != 'app']
    check_windows(stage, compiler, binary, link, [*libs, runtime, *flags], full=windows and windows_checks)
    subprocess.run([*desktop_link(link, target), *objects, runtime, *flags, '-o', program], check=True)
    if windows:
        check_windows_desktop(program)
    for folder in ['fonts', 'icons']:
        shutil.copytree(ROOT / 'ui/shell' / folder, package / folder, dirs_exist_ok=True)
    copy_catalogues(package)
    for source, folder, pattern in [('viewer/shaders', 'shaders', '*.spv'),
                                    ('exchange/import', 'import', '*.py'),
                                    ('installer/licenses', 'licenses', '*')]:
        dest = package / folder
        dest.mkdir(exist_ok=True)
        for file in (ROOT / source).glob(pattern):
            if file.is_file():
                shutil.copy2(file, dest)
    shutil.copy2(ROOT / 'LICENSE', package)
    subprocess.run([program, '--self-test'], cwd=package, check=True, timeout=60)
    if target == 'linux':
        check = subprocess.run(['ldd', '-r', program], check=True, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True)
        if 'undefined symbol:' in check.stdout or 'not found' in check.stdout:
            raise RuntimeError(check.stdout)
    shutil.make_archive(str(stage / 'Open-BIM-Studio'), 'zip' if windows else 'gztar', package)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('compiler', type=Path)
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--prepare-only', action='store_true')
    parser.add_argument('--windows-checks', action='store_true')
    args = parser.parse_args()
    compiler = args.compiler.resolve(strict=True)
    target = sys.platform
    stage = ROOT / 'build' / f'desktop-native-{target}'
    stage.mkdir(exist_ok=True, parents=True)
    prepare(stage, target)
    if args.prepare_only:
        return
    objects = build_objects(stage, compiler, args.jobs)
    link_and_package(stage, compiler, objects, target, args.windows_checks)


if __name__ == '__main__':
    main()
