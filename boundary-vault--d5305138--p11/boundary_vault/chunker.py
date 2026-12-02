"""Build the C++ executable and consume its bounded, checked frame protocol."""
from pathlib import Path
import os
import struct
import subprocess
import tempfile

from .errors import IntegrityError, VaultError

PACKAGE = Path(__file__).resolve().parent
NATIVE = PACKAGE / '_bin' / 'bv-chunker'
DEFAULT = {'profile': 'bv-fastcdc-1', 'mode': 'fastcdc', 'min': 2048,
           'avg': 8192, 'max': 65536, 'normalization': 2}


def validate_params(params):
    if not isinstance(params, dict) or set(params) != set(DEFAULT):
        raise VaultError('invalid chunker configuration fields')
    if params['profile'] != 'bv-fastcdc-1' or params['mode'] not in ('fastcdc', 'gear', 'fixed'):
        raise VaultError('unsupported chunker profile or mode')
    for key in ('min', 'avg', 'max', 'normalization'):
        if type(params[key]) is not int:
            raise VaultError(f'chunker {key} must be an integer')
    a, lo, hi, n = params['avg'], params['min'], params['max'], params['normalization']
    if not (64 <= lo <= a <= hi <= 2**24 and 256 <= a <= 2**20 and not a & (a - 1) and 0 <= n <= 3):
        raise VaultError('require 64 <= min <= power-of-two avg (256..1048576) <= max <= 16777216 and normalization 0..3')
    return params


def build_native(output=None):
    output = Path(output) if output else NATIVE
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.build-', dir=output.parent)
    os.close(fd)
    try:
        command = [os.environ.get('CXX', 'g++'), '-std=c++20', '-O2', '-Wall',
                   '-Wextra', '-Wpedantic', str(PACKAGE / 'native' / 'fastcdc.cpp'),
                   '-o', temporary]
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode:
            raise VaultError('C++ build failed: ' + result.stderr.strip())
        os.chmod(temporary, 0o755)
        os.replace(temporary, output)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return {'executable': str(output), 'compiler': command[0], 'profile': 'bv-fastcdc-1'}


def _exact(stream, count):
    data = bytearray()
    while len(data) < count:
        part = stream.read(count - len(data))
        if not part:
            raise IntegrityError('chunker ended inside a frame')
        data.extend(part)
    return bytes(data)


def validate_read_buffer(read_buffer):
    if type(read_buffer) is not int or not 1 <= read_buffer <= 2**23:
        raise VaultError('read buffer must be 1..8388608 bytes')
    return read_buffer


def iter_chunks(file, params, read_buffer=65536):
    validate_params(params)
    validate_read_buffer(read_buffer)
    if not NATIVE.is_file():
        raise VaultError('native chunker is missing; run python -m boundary_vault build')
    command = [str(NATIVE)]
    for key in ('mode', 'min', 'avg', 'max', 'normalization'):
        command.extend(['--' + key, str(params[key])])
    command.extend(['--read-buffer', str(read_buffer)])
    process = subprocess.Popen(command, stdin=file, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        while True:
            size = struct.unpack('>I', _exact(process.stdout, 4))[0]
            if size == 0:
                break
            if size > params['max']:
                raise IntegrityError('chunker emitted an oversized frame')
            yield _exact(process.stdout, size)
        trailing = process.stdout.read(1)
        error = process.stderr.read(8192).decode('utf-8', 'replace')
        code = process.wait()
        if trailing or code:
            raise IntegrityError(f'chunker protocol/exit failure ({code}): {error.strip()}')
    finally:
        if process.poll() is None:
            process.kill()
        process.wait()
        process.stdout.close()
        process.stderr.close()
