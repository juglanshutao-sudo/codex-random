"""Bind the actual current source, recipes, evidence and deliverables by SHA-256."""
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from interlock_forge import __version__
from interlock_forge.model import load_recipe,write_json

def main():
    source=[ROOT/name for name in ('README.md','LICENSE','pyproject.toml','project.json','.gitignore')]
    for folder,suffixes in (('interlock_forge',{'.py','.json'}),('tests',{'.py'}),('scripts',{'.py','.cpp'}),('docs',{'.md'})):
        source.extend(p for p in (ROOT/folder).rglob('*') if p.is_file() and p.suffix in suffixes)
    source.extend(ROOT/'examples'/f'{slug}.json' for slug in ('apprentice','paired-slide','changed-key'))
    def row(path):return {'path':str(path.relative_to(ROOT)),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    sources=[row(p) for p in sorted(set(source))];artifacts=[]
    for folder in ('examples','media','evidence'):
        for path in sorted((ROOT/folder).rglob('*')):
            if path.is_file() and path not in source and path.name!='source-manifest.json' and '__pycache__' not in path.parts:artifacts.append(row(path))
    digest=hashlib.sha256('\n'.join(x['path']+'\0'+x['sha256'] for x in sources).encode()).hexdigest()
    result={'schema':1,'project_id':'20261202-d5305138-P15','version':__version__,'stage':'recovered V1 pending independent review','source_digest_sha256':digest,'digest_definition':'UTF-8 newline-separated sorted source path + NUL + file SHA-256; no terminal newline','sources':sources,'artifacts':artifacts,'recipes':{slug:load_recipe(ROOT/'examples'/f'{slug}.json')['fingerprint'] for slug in ('apprentice','paired-slide','changed-key')},'git_identity':'To be bound by root agent; this manifest makes no remote-save claim.'}
    write_json(ROOT/'evidence/source-manifest.json',result);print(f'{len(sources)} source files / {len(artifacts)} artifacts / source digest {digest}')

if __name__=='__main__':main()
