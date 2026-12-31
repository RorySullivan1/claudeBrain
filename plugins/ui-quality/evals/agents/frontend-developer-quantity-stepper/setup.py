"""Install the fixture's pinned packages: python3 -I setup.py PROJECT.

The React app needs its node_modules for vitest and tsc, and 84 MB of them can't be committed.
`npm ci` installs exactly package-lock.json, using the npm cache when it can. Needs npm and
network (or a warm cache); without them setup fails loudly and the case doesn't run.
"""
import shutil
import subprocess
import sys

npm = shutil.which("npm")
if not npm:
    sys.exit("npm is not installed, so the React fixture can't be set up")
r = subprocess.run([npm, "ci", "--no-audit", "--no-fund", "--ignore-scripts", "--prefer-offline", "--loglevel=error"],
                   cwd=sys.argv[1], capture_output=True, text=True)
if r.returncode:
    sys.exit(f"npm ci failed: {r.stderr[-400:]}")
