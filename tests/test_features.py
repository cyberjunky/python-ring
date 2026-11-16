"""Tests for motion snooze, chime do not disturb and per-battery levels."""

from __future__ import annotations

import json
import re
import time

import pytest
from python_ring import Ring, RingCapability, RingError
from python_ring.listen import RingEventListener

from tests.conftest import json_request_kwargs, load_alert_v2, nojson_request_kwargs

API = "https://api.ring.com/clients_api"


def post_kwargs(json_body: dict | None) -> dict:
    if json_body is None:
        return nojson_request_kwargs()
    kwargs = json_request_kwargs()
    kwargs["json"] = json_body
    return kwargs


async def test_motion_snooze(ring: Ring, aiointercept_mock) -> None:
    dev = ring.devices()["doorbots"][0]
    url = f"{API}/doorbots/{dev.device_api_id}/motion_snooze"
    aiointercept_mock.post(re.compile(re.escape(url) + ".*"), status=204, repeat=True)
    assert dev.motion_snoozed is False

    await dev.async_set_motion_snooze(30)
    aiointercept_mock.assert_called_with(
        url=url, method="POST", **post_kwargs({"time": 30})
    )
    assert dev.motion_snoozed is True
    assert dev.motion_snooze_seconds_left == 1800

    await dev.async_clear_motion_snooze()
    aiointercept_mock.assert_called_with(
        url=f"{url}/clear", method="POST", **post_kwargs(None)
    )
    assert dev.motion_snoozed is False
    assert dev.motion_snooze_seconds_left == 0


@pytest.mark.parametrize("minutes", [0, 24 * 60 + 1, "30"])
async def test_motion_snooze_invalid(ring: Ring, minutes: object) -> None:
    dev = ring.devices()["doorbots"][0]
    with pytest.raises(RingError, match="Must be between 1 and 1440 minutes"):
        await dev.async_set_motion_snooze(minutes)  # type: ignore[arg-type]


async def test_chime_do_not_disturb(ring: Ring, aiointercept_mock) -> None:
    chime = ring.devices()["chimes"][0]
    url = f"{API}/chimes/{chime.device_api_id}/do_not_disturb"
    aiointercept_mock.post(url, status=204, repeat=True)

    await chime.async_set_do_not_disturb(60)
    aiointercept_mock.assert_called_with(
        url=url, method="POST", **post_kwargs({"time": 60})
    )
    assert chime.do_not_disturb_seconds_left == 3600

    await chime.async_clear_do_not_disturb()
    aiointercept_mock.assert_called_with(url=url, method="POST", **post_kwargs(None))
    assert chime.do_not_disturb_seconds_left == 0


@pytest.mark.parametrize(
    ("attrs", "level_1", "level_2", "combined"),
    [
        pytest.param({"battery_life": "60", "battery_life_2": "70"}, 60, 70, 100),
        pytest.param({"battery_life": "40", "battery_life_2": None}, 40, None, 40),
        pytest.param({"battery_life": None}, None, None, None),
    ],
)
async def test_battery_levels(
    ring: Ring,
    attrs: dict,
    level_1: int | None,
    level_2: int | None,
    combined: int | None,
) -> None:
    dev = ring.devices()["stickup_cams"][0]
    dev._attrs.pop("battery_life_2", None)
    dev._attrs.update(attrs)
    assert dev.battery_life_1 == level_1
    assert dev.battery_life_2 == level_2
    assert dev.battery_life == combined


@pytest.mark.parametrize("detection_type", ["human", "moving_vehicle", None])
async def test_event_detection_type(ring: Ring, detection_type: str | None) -> None:
    listener = RingEventListener(ring)
    events = []
    listener.add_notification_callback(events.append)

    msg = load_alert_v2("camera_motion", 123456782)
    data = json.loads(msg["data"]["data"])
    if detection_type is None:
        del data["event"]["ding"]["detection_type"]
    else:
        data["event"]["ding"]["detection_type"] = detection_type
    msg["data"]["data"] = json.dumps(data)

    listener._on_notification(msg, "12345671")

    assert len(events) == 1
    assert events[0].detection_type == detection_type


@pytest.mark.parametrize(
    ("kind", "has_video"),
    [
        pytest.param("intercom_handset_video", True, id="video"),
        pytest.param("intercom_handset_audio", False, id="audio"),
    ],
)
@pytest.mark.freeze_time("2026-01-01 00:00:01")
async def test_intercom_video(
    ring: Ring,
    aiointercept_mock,
    kind: str,
    has_video: bool,  # noqa: FBT001
) -> None:
    intercom = ring.devices()["other"][0]
    intercom._attrs["kind"] = kind
    assert intercom.has_capability(RingCapability.VIDEO) is has_video

    aiointercept_mock.get(
        re.compile(r"^https://app-snaps.ring.com.*$"), content_type="image/jpeg"
    )
    assert isinstance(await intercom.async_take_snapshot(), bytes)
    kwargs = nojson_request_kwargs()
    kwargs["params"] = {
        "after-ms": (int(time.time()) - 30) * 1000,
        "max-wait-ms": 10_000,
        "extras": "force",
    }
    kwargs["timeout"] = 11
    aiointercept_mock.assert_called_with(
        url=f"https://app-snaps.ring.com/snapshots/next/{intercom._attrs['id']}",
        method="GET",
        **kwargs,
    )
