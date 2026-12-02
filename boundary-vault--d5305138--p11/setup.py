from pathlib import Path
import os
import subprocess

from setuptools import Distribution, find_packages, setup
from setuptools.command.build_py import build_py
from setuptools.command.bdist_wheel import bdist_wheel


class BuildNative(build_py):
    def run(self):
        super().run()
        destination = Path(self.build_lib) / 'boundary_vault' / '_bin' / 'bv-chunker'
        destination.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([os.environ.get('CXX', 'g++'), '-std=c++20', '-O2', '-Wall',
                        '-Wextra', '-Wpedantic', 'boundary_vault/native/fastcdc.cpp',
                        '-o', str(destination)], check=True)
        destination.chmod(0o755)


class NativeDistribution(Distribution):
    def has_ext_modules(self):
        return True


class PlatformWheel(bdist_wheel):
    def get_tag(self):
        _, _, platform = super().get_tag()
        return 'py3', 'none', platform


setup(name='boundary-vault', version='1.1.0',
      description='Inspectable unencrypted local content-addressed snapshots',
      long_description=Path('README.md').read_text(encoding='utf-8'),
      long_description_content_type='text/markdown',
      python_requires='>=3.10', packages=find_packages(),
      package_data={'boundary_vault': ['native/*.cpp']},
      entry_points={'console_scripts': ['boundary-vault=boundary_vault.cli:main']},
      cmdclass={'build_py': BuildNative, 'bdist_wheel': PlatformWheel},
      distclass=NativeDistribution,
      license='MIT', platforms=['Linux'],
      extras_require={'plots': ['matplotlib>=3.7']})
