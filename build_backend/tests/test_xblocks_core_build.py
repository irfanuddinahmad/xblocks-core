"""
Tests for the frontend-build check in the in-tree build backend.
"""

import json

import pytest

from build_backend.xblocks_core_build import check_frontend_built


@pytest.fixture(name="src")
def fixture_src(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path / "src"


def make_assets(src, block, scripts):
    """Create ``src/<block>/assets/package.json`` with the given npm scripts."""
    assets = src / block / "assets"
    assets.mkdir(parents=True)
    (assets / "package.json").write_text(json.dumps({"scripts": scripts}))


def test_built_frontend_passes(src):
    make_assets(src, "xblock_video", {"build": "webpack"})
    (src / "xblock_video" / "public" / "js").mkdir(parents=True)
    (src / "xblock_video" / "public" / "js" / "video-xblock.js").touch()

    check_frontend_built()


def test_missing_or_empty_public_fails(src):
    make_assets(src, "xblock_problem", {"build": "webpack"})
    make_assets(src, "xblock_video", {"build": "webpack"})
    (src / "xblock_video" / "public" / "js").mkdir(parents=True)

    with pytest.raises(RuntimeError, match="src/xblock_problem/public, src/xblock_video/public"):
        check_frontend_built()


def test_sdist_tree_without_assets_passes(src):
    (src / "xblock_video" / "public").mkdir(parents=True)

    check_frontend_built()


def test_assets_without_build_script_pass(src):
    """A test-only workspace (no ``build`` script) has no ``public/`` to check."""
    make_assets(src, "xblock_annotatable", {"test": "karma start karma.conf.js"})
    make_assets(src, "xblock_video", {"build": "webpack"})
    (src / "xblock_video" / "public").mkdir(parents=True)
    (src / "xblock_video" / "public" / "video-xblock.js").touch()

    check_frontend_built()
