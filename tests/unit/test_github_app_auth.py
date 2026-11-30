import os
from unittest import mock

from engine.providers import github_app_auth as auth


def test_production_rejects_static_pat_without_app():
    with mock.patch.dict(
        os.environ,
        {
            "RAILWAY_ENVIRONMENT": "production",
            "SKILLRIVET_GITHUB_APP_TOKEN": "ghp_fake",
            "SKILLRIVET_GITHUB_APP_ID": "",
            "SKILLRIVET_ALLOW_LEGACY_GITHUB_TOKEN": "",
        },
        clear=False,
    ):
        auth._CACHE = {"token": "", "expires_at": 0}
        assert auth.refresh_installation_token(force=True) == ""