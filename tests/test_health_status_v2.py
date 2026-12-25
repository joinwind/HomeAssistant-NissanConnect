"""The health report is read from v2 of the endpoint, with v1 as the fallback."""
import datetime
import logging

import pytest
import requests

from custom_components.nissan_connect.kamereon import NCISession
from custom_components.nissan_connect.kamereon.kamereon import NissanAuthError

BFF_BASE_URL = "https://nci-bff-web-prod.apps.eu2.kamereon.io/bff-web/"
V1_URL = f"{BFF_BASE_URL}v1/cars/TEST-VIN/health-status"
V2_URL = f"{BFF_BASE_URL}v2/cars/TEST-VIN/health-status"

TYRES = {
    "flPressure": 2520, "frPressure": 2610, "rlPressure": 2580, "rrPressure": 2460,
    "flStatus": 0, "frStatus": 0, "rlStatus": 0, "rrStatus": 0,
}
PRESSURES = {"fl": 2520, "fr": 2610, "rl": 2580, "rr": 2460}
LAMPS = {"absWarning": 0, "airbagWarning": 1}

V1_REPORT = {
    "tyrePressure": TYRES,
    "malfunctionIndicatorLamps": LAMPS,
    "lastUpdateTime": "2026-12-18T11:41:09Z",
}


def _v2_report(tyres=TYRES, lamps=LAMPS):
    return {
        "healthStatus": {
            "status": "success",
            "lastUpdateTime": "2026-12-24T10:00:00Z",
            "maintenance": {"attributes": {}},
            "malfunctionIndicatorLamps": {"attributes": lamps},
        },
        "tyrePressure": {"status": "success", "attributes": tyres},
    }


@pytest.fixture
def vehicle(requests_mock):
    """A vehicle whose session is already authenticated."""
    requests_mock.get(
        "https://alliance-platform-usersadapter-prod.apps.eu2.kamereon.io/"
        "user-adapter/v1/users/current",
        json={"userId": "test-user"})
    requests_mock.get(f"{BFF_BASE_URL}v5/users/test-user/cars", json={"data": [{
        "vin": "test-vin", "modelName": "QASHQAI", "canGeneration": "C1A_HS EVO"}]})
    session = NCISession(region="EU")
    session._install_kamereon_token({
        "access_token": "kamereon-access-token",
        "token_type": "Bearer", "expires_in": 1800})
    return session.fetch_vehicles()[0]


def test_v2_is_enough_when_it_has_the_data(vehicle, requests_mock):
    v1 = requests_mock.get(V1_URL, json=V1_REPORT)
    v2 = requests_mock.get(V2_URL, json=_v2_report())

    vehicle.fetch_health_status()
    vehicle.fetch_warning_lamps()

    assert vehicle.tyre_pressures == PRESSURES
    assert vehicle.tyre_warning is False
    assert vehicle.warning_lamps == LAMPS
    assert vehicle.health_status_last_updated == datetime.datetime(
        2026, 12, 24, 10, 0, tzinfo=datetime.timezone.utc)
    assert v2.last_request.qs["cangen"] == ["c1a_hs evo"]
    assert not v1.called


@pytest.mark.parametrize("answer", [
    {"status_code": 404, "json": {"errors": [{"code": "404"}]}},
    {"status_code": 503, "text": "<html>unavailable</html>"},
    {"json": []},
    {"json": {}},
    {"json": {"healthStatus": None, "tyrePressure": None}},
    {"json": _v2_report(tyres={}, lamps={})},
    {"exc": requests.ConnectTimeout("no answer")},
])
def test_v1_is_used_when_v2_has_nothing(vehicle, requests_mock, answer):
    v2 = requests_mock.get(V2_URL, **answer)
    requests_mock.get(V1_URL, json=V1_REPORT)

    vehicle.fetch_health_status()
    vehicle.fetch_warning_lamps()

    assert vehicle.tyre_pressures == PRESSURES
    assert vehicle.warning_lamps == LAMPS
    assert v2.call_count == 2  # one attempt for each, no retries


def test_only_the_missing_section_comes_from_v1(vehicle, requests_mock):
    v1 = requests_mock.get(V1_URL, json=V1_REPORT)
    requests_mock.get(V2_URL, json=_v2_report(lamps={}))

    vehicle.fetch_health_status()
    assert not v1.called

    vehicle.fetch_warning_lamps()
    assert vehicle.warning_lamps == LAMPS


def test_a_section_the_car_lacks_is_not_an_error_once_v1_is_gone(vehicle, requests_mock):
    requests_mock.get(V1_URL, status_code=404, json={"errors": [{"code": "404"}]})
    requests_mock.get(V2_URL, json=_v2_report(tyres={}))

    vehicle.fetch_health_status()

    assert vehicle.tyre_pressures is None
    assert vehicle.tyre_warning is None


def test_both_versions_failing_raises(vehicle, requests_mock):
    requests_mock.get(V1_URL, json={"errors": [{"code": "403"}]})
    requests_mock.get(V2_URL, json={"errors": [{"code": "403"}]})

    with pytest.raises(ValueError):
        vehicle.fetch_health_status()


def test_refused_credentials_are_not_hidden_by_the_fallback(vehicle, requests_mock):
    v1 = requests_mock.get(V1_URL, json=V1_REPORT)
    requests_mock.get(V2_URL, exc=NissanAuthError("refused"))

    with pytest.raises(NissanAuthError):
        vehicle.fetch_health_status()
    assert not v1.called


def test_absent_and_unknown_values_are_not_warnings(vehicle, requests_mock):
    """-1 is "absent" and -2 "unknown" in the app."""
    requests_mock.get(V2_URL, json=_v2_report(
        tyres={**TYRES, "flPressure": -1, "flStatus": -1, "frStatus": -2},
        lamps={"absWarning": -1, "airbagWarning": -2, "brakeFluidWarning": 0}))

    vehicle.fetch_health_status()
    vehicle.fetch_warning_lamps()

    assert vehicle.tyre_pressures == {**PRESSURES, "fl": None}
    assert vehicle.tyre_warning is False
    assert vehicle.warning_lamps == {"brakeFluidWarning": 0}


def test_the_log_tells_which_version_had_the_data(vehicle, requests_mock, caplog):
    requests_mock.get(V1_URL, json=V1_REPORT)
    requests_mock.get(V2_URL, json=_v2_report(lamps={}))

    with caplog.at_level(logging.DEBUG, logger="custom_components.nissan_connect"):
        vehicle.fetch_health_status()
        vehicle.fetch_warning_lamps()

    assert "health-status v2 has tyrePressure for #VIN" in caplog.text
    assert "health-status v2 has no malfunctionIndicatorLamps for #VIN, trying v1" in caplog.text
