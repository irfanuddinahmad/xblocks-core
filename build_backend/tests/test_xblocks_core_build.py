"""
Tests for the frontend-build check in the in-tree build backend.
"""

import pytest

from build_backend.xblocks_core_build import check_frontend_built


@pytest.fixture(name="src")
def fixture_src(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path / "src"


def test_built_frontend_passes(src):
    (src / "xblock_video" / "assets").mkdir(parents=True)
    (src / "xblock_video" / "public" / "js").mkdir(parents=True)
    (src / "xblock_video" / "public" / "js" / "video-xblock.js").touch()

    check_frontend_built()


def test_missing_or_empty_public_fails(src):
    (src / "xblock_problem" / "assets").mkdir(parents=True)
    (src / "xblock_video" / "assets").mkdir(parents=True)
    (src / "xblock_video" / "public" / "js").mkdir(parents=True)

    with pytest.raises(RuntimeError, match="src/xblock_problem/public, src/xblock_video/public"):
        check_frontend_built()


def test_sdist_tree_without_assets_passes(src):
    (src / "xblock_video" / "public").mkdir(parents=True)

    check_frontend_built()
