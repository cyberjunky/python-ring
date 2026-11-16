"""Tests for model names and capabilities of newer Ring device kinds."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
from python_ring import RingCapability
from python_ring.chime import RingChime
from python_ring.doorbot import RingDoorBell
from python_ring.generic import RingGeneric
from python_ring.stickup_cam import RingStickUpCam

DEVICE_ID = 1
DOORBELL_CAPS = {"VIDEO", "MOTION_DETECTION", "DING", "HISTORY", "VOLUME"}
CAMERA_CAPS = {"VIDEO", "MOTION_DETECTION", "HISTORY", "SIREN"}


def make_device(cls: type[RingGeneric], attrs: dict[str, Any]) -> RingGeneric:
    """Return a device backed by the given attributes without any API calls."""
    family = {
        RingChime: "chimes",
        RingDoorBell: "doorbots",
        RingStickUpCam: "stickup_cams",
    }[cls]
    ring = SimpleNamespace(devices_data={family: {DEVICE_ID: attrs}})
    return cls(ring, DEVICE_ID)  # type: ignore[arg-type]


def capabilities(device: RingGeneric) -> set[str]:
    return {cap.name for cap in RingCapability if device.has_capability(cap)}


@pytest.mark.parametrize(
    ("cls", "kind", "model", "expected_caps"),
    [
        pytest.param(
            RingDoorBell,
            "cocoa_doorbell_v3",
            "Battery Doorbell Pro",
            DOORBELL_CAPS | {"BATTERY"},
            id="cocoa_doorbell_v3",
        ),
        pytest.param(
            RingDoorBell,
            "cocoa_doorbell_v4w",
            "Wired Doorbell Plus (2nd Gen)",
            DOORBELL_CAPS | {"PRE_ROLL"},
            id="cocoa_doorbell_v4w",
        ),
        pytest.param(
            RingDoorBell,
            "cocoa_doorbell_v5",
            "Wired Doorbell 4K Pro",
            DOORBELL_CAPS | {"PRE_ROLL"},
            id="cocoa_doorbell_v5",
        ),
        pytest.param(
            RingDoorBell,
            "cocoa_doorbell_v6",
            "Battery Doorbell 4K Pro",
            DOORBELL_CAPS | {"BATTERY"},
            id="cocoa_doorbell_v6",
        ),
        pytest.param(
            RingDoorBell,
            "doorbell_sunray",
            "Battery Doorbell",
            DOORBELL_CAPS | {"BATTERY"},
            id="doorbell_sunray",
        ),
        pytest.param(
            RingDoorBell,
            "doorbell_tahoe",
            "Doorbell Wired",
            DOORBELL_CAPS,
            id="doorbell_tahoe",
        ),
        pytest.param(
            RingStickUpCam,
            "cocoa_floodlight_v2",
            "Floodlight Cam Pro (2nd Gen)",
            CAMERA_CAPS | {"LIGHT"},
            id="cocoa_floodlight_v2",
        ),
        pytest.param(
            RingStickUpCam,
            "cocoa_spotlight_v2",
            "Spotlight Cam 4K Pro",
            CAMERA_CAPS | {"LIGHT"},
            id="cocoa_spotlight_v2",
        ),
        pytest.param(
            RingStickUpCam,
            "hexa_camera_2_v1",
            "Elite 140 4K",
            CAMERA_CAPS,
            id="hexa_camera_2_v1",
        ),
        pytest.param(
            RingStickUpCam,
            "hexa_camera_6_v1",
            "Elite 360 4K",
            CAMERA_CAPS,
            id="hexa_camera_6_v1",
        ),
        pytest.param(
            RingChime, "chime_v4", "Chime (2nd Gen)", {"VOLUME"}, id="chime_v4"
        ),
    ],
)
def test_device_kind(
    cls: type[RingGeneric], kind: str, model: str, expected_caps: set[str]
) -> None:
    device = make_device(cls, {"kind": kind})
    assert device.model == model
    assert capabilities(device) == expected_caps


@pytest.mark.parametrize(
    ("kind", "model"),
    [
        pytest.param("cocoa_camera_v2", "Outdoor Cam Plus", id="cocoa_camera_v2"),
        pytest.param("cocoa_camera_v3", "Outdoor Cam Pro", id="cocoa_camera_v3"),
        pytest.param(
            "stickup_cam_mini_v3", "Indoor Cam Plus", id="stickup_cam_mini_v3"
        ),
    ],
)
@pytest.mark.parametrize(
    ("attrs", "has_battery"),
    [
        pytest.param({"health": {"battery_present": True}}, True, id="health_battery"),
        pytest.param({"health": {"battery_present": False}}, False, id="health_none"),
        pytest.param({"battery_life": "80"}, True, id="battery_life"),
        pytest.param({}, False, id="no_battery_info"),
    ],
)
def test_camera_kind_with_optional_battery(
    kind: str,
    model: str,
    attrs: dict[str, Any],
    has_battery: bool,  # noqa: FBT001
) -> None:
    """These cameras are sold mains-powered and battery-powered."""
    device = make_device(RingStickUpCam, {"kind": kind, **attrs})
    assert device.model == model
    expected = CAMERA_CAPS | ({"BATTERY"} if has_battery else set())
    assert capabilities(device) == expected
