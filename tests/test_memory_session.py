from pathlib import Path
from unittest.mock import patch

import pytest
from requests import Response
from requests.adapters import HTTPAdapter
from requests.cookies import RequestsCookieJar

from pyicloud_ipd.base import MemorySession, PyiCloudService


def test_memory_session(tmp_path: Path) -> None:
    cookies = RequestsCookieJar()
    cookies.set("test", "opaque", domain="icloud.com")
    state = MemorySession({"client_id": "existing"}, cookies, HTTPAdapter())
    with (
        patch.object(PyiCloudService, "authenticate"),
        patch("pyicloud_ipd.base.gettempdir", return_value=str(tmp_path)),
        patch("pyicloud_ipd.session.Session.request") as request,
    ):
        service = PyiCloudService("com", "test@example.invalid", lambda: None, memory_session=state)
        assert service.client_id == "existing"
        assert service.session.cookies is cookies
        assert not service.session.trust_env
        assert list(service.session.adapters.values()) == [state.transport]
        response = Response()
        response.status_code = 200
        response.headers["X-Apple-Session-Token"] = "refreshed"
        request.return_value = response
        service.session.get("https://www.icloud.com/")
        assert state.data["session_token"] == "refreshed"
        assert not list(tmp_path.iterdir())


def test_no_disk_fallback(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        PyiCloudService(
            "com",
            "test@example.invalid",
            lambda: None,
            memory_session=MemorySession({}, RequestsCookieJar(), HTTPAdapter()),
            cookie_directory=str(tmp_path),
        )
