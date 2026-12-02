"""Foreground driver entry point for executor-managed long sessions.

This runtime did not preserve a detached child after its launcher invocation
returned. Keep this command in the caller's native exec session and poll that
session; the root agent should own it when the project agent releases its slot.
"""
from pathlib import Path
import os,sys
ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
os.execv(sys.executable,[sys.executable,'-m','examples.finish_comparison_v3'])
