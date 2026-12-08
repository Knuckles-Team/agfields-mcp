"""NASS QuickStats client tests — mocked + credential boundary (row R006, R012).

The 401 posture is live-verified (``.discovery/nass_apiGET_dummy.json``:
``{"error":["unauthorized"]}`` with a dummy ``key`` parameter).
"""

from __future__ import annotations

import pytest
from helpers import RequestCatcher, build_api, json_resp, refusing_responder
from scion_sdk.exceptions import AuthError, ParameterError

from agfields_mcp import config

pytestmark = pytest.mark.spec("CONN-AGFIELDS-MCP-R006")


@pytest.fixture(autouse=True)
def _isolate_key(monkeypatch):
    monkeypatch.delenv(config.NASS_API_KEY_SETTING, raising=False)


def test_refuses_without_key():
    catcher = RequestCatcher(refusing_responder("keyless NASS request escaped"))
    api = build_api(catcher)
    for call in (
        lambda: api.nass_quickstats(commodity_desc="CORN"),
        lambda: api.nass_counts(state_alpha="AR"),
        lambda: api.nass_param_values("sector_desc"),
    ):
        with pytest.raises(AuthError, match=config.NASS_API_KEY_SETTING):
            call()
    assert catcher.count == 0


def test_key_sent_as_query_param(monkeypatch):
    monkeypatch.setenv(config.NASS_API_KEY_SETTING, "TESTKEY")
    catcher = RequestCatcher(
        lambda request: json_resp(
            {"data": [{"commodity_desc": "CORN", "value": "120"}]}
        )
    )
    api = build_api(catcher)
    result = api.nass_quickstats(commodity_desc="CORN", state_alpha="AR", year_ge=2020)
    params = catcher.params(0)
    assert params["key"] == "TESTKEY"
    assert params["commodity_desc"] == "CORN"
    assert params["state_alpha"] == "AR"
    assert params["year__GE"] == "2020"
    assert params["format"] == "JSON"
    assert result["count"] == 1
    assert result["truncated"] is False
    # FR-012: the key is a transport detail, never surfaced in results.
    assert "key" not in result["filters_applied"]
    assert catcher.url(0).startswith(config.NASS_BASE_URL.rstrip("/") + "/api_GET/")


def test_param_values_and_counts_passthrough(monkeypatch):
    monkeypatch.setenv(config.NASS_API_KEY_SETTING, "TESTKEY")

    def responder(request):
        if "get_param_values" in str(request.url):
            return json_resp(["CROPLAND", "FARMS"])
        return json_resp({"count": 42, "group": {"commodity": "CORN"}})

    catcher = RequestCatcher(responder)
    api = build_api(catcher)
    assert api.nass_param_values("sector_desc") == ["CROPLAND", "FARMS"]
    assert catcher.params(0)["param"] == "sector_desc"
    counts = api.nass_counts(commodity_desc="CORN")
    assert counts["count"] == 42
    assert catcher.params(1)["commodity_desc"] == "CORN"


def test_param_values_refuses_bad_name_before_io():
    catcher = RequestCatcher(refusing_responder("bad param request escaped"))
    api = build_api(catcher)
    with pytest.raises(ParameterError):
        api.nass_param_values("Sector Desc!")
    assert catcher.count == 0


def test_quickstats_refuses_implausible_years():
    api = build_api(refusing_responder())
    with pytest.raises(ParameterError):
        api.nass_quickstats(year=1700)
    with pytest.raises(ParameterError):
        api.nass_quickstats(year_le=2300)


def test_quickstats_normalizes_list_and_wrapped_records(monkeypatch):
    monkeypatch.setenv(config.NASS_API_KEY_SETTING, "TESTKEY")
    records = [{"value": str(i)} for i in range(3)]
    wrapped = build_api(lambda request: json_resp(records))
    result = wrapped.nass_quickstats(commodity_desc="CORN")
    assert result["count"] == 3

    data_wrapped = build_api(lambda request: json_resp({"data": records}))
    assert data_wrapped.nass_quickstats(commodity_desc="CORN")["count"] == 3
