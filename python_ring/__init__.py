"""Python Package for interacting with Ring devices."""

from importlib.metadata import version

__version__ = version("python_ring")

from python_ring.auth import Auth
from python_ring.chime import RingChime
from python_ring.const import RingCapability, RingEventKind
from python_ring.doorbot import RingDoorBell
from python_ring.event import RingEvent
from python_ring.exceptions import (
    AuthenticationError,
    Requires2FAError,
    RingError,
    RingTimeout,
)
from python_ring.generic import RingGeneric
from python_ring.group import RingLightGroup
from python_ring.listen import RingEventListener, RingEventListenerConfig
from python_ring.other import RingOther
from python_ring.ring import Ring, RingDevices
from python_ring.stickup_cam import RingStickUpCam

__all__ = [
    "Auth",
    "AuthenticationError",
    "Requires2FAError",
    "Ring",
    "RingCapability",
    "RingChime",
    "RingDevices",
    "RingDoorBell",
    "RingError",
    "RingEvent",
    "RingEvent",
    "RingEventKind",
    "RingEventListener",
    "RingEventListenerConfig",
    "RingGeneric",
    "RingLightGroup",
    "RingOther",
    "RingStickUpCam",
    "RingTimeout",
]
