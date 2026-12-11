"""
setuptools, but refuse to build an sdist or wheel without the webpack bundles.

Blocks whose ``assets/package.json`` has a ``build`` script build their JS and
CSS into ``public/``, which is gitignored, so a fresh checkout has none and
setuptools would package without them.  An ``assets/`` folder without a
``build`` script (only JS tests, for example) has nothing to package.  The
sdist has ``public/`` but not ``assets/``, so building a wheel from it passes
this check without node.  Editable installs are not checked.
"""

import json
from pathlib import Path

from setuptools import build_meta

# The other PEP 517 and PEP 660 hooks pass straight through to setuptools.
from setuptools.build_meta import (  # noqa: F401  # pylint: disable=unused-import
    build_editable,
    get_requires_for_build_editable,
    get_requires_for_build_sdist,
    get_requires_for_build_wheel,
    prepare_metadata_for_build_editable,
    prepare_metadata_for_build_wheel,
)


def check_frontend_built():
    """
    Raise if any block whose ``assets/`` has a ``build`` script has no built ``public/`` files.
    """
    missing = []
    for assets in sorted(Path("src").glob("*/assets")):
        package_json = assets / "package.json"
        scripts = json.loads(package_json.read_text()).get("scripts", {}) if package_json.is_file() else {}
        if "build" not in scripts:
            continue
        public = assets.parent / "public"
        # rglob walks every subfolder of public/ and yields nothing if it doesn't exist.
        # Count only files, since webpack can leave empty folders behind.
        built_files = [path for path in public.rglob("*") if path.is_file()]
        if not built_files:
            missing.append(str(public))

    if missing:
        raise RuntimeError(f"No built frontend in {', '.join(missing)}.  Run `npm ci && npm run build` first.")


def build_sdist(sdist_directory, config_settings=None):
    check_frontend_built()
    return build_meta.build_sdist(sdist_directory, config_settings)


def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    check_frontend_built()
    return build_meta.build_wheel(wheel_directory, config_settings, metadata_directory)
