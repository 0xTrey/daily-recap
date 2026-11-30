import os
import stat

import pytest

from setup_google_auth import _restrict_token_file, _write_token


def test_write_token_restricts_existing_file_permissions(tmp_path):
    token_path = tmp_path / "token.json"
    token_path.write_text("old")
    os.chmod(token_path, 0o644)

    _write_token(token_path, '{"refresh_token":"redacted"}')

    assert token_path.read_text() == '{"refresh_token":"redacted"}'
    assert stat.S_IMODE(token_path.stat().st_mode) == 0o600


def test_existing_valid_token_is_restricted_before_read(tmp_path):
    token_path = tmp_path / "token.json"
    token_path.write_text("existing")
    os.chmod(token_path, 0o644)

    _restrict_token_file(token_path)

    assert token_path.read_text() == "existing"
    assert stat.S_IMODE(token_path.stat().st_mode) == 0o600


def test_token_writer_rejects_symlink(tmp_path):
    target = tmp_path / "target.json"
    target.write_text("untouched")
    link = tmp_path / "token.json"
    link.symlink_to(target)

    with pytest.raises(ValueError, match="symlinked"):
        _write_token(link, "secret")

    assert target.read_text() == "untouched"
