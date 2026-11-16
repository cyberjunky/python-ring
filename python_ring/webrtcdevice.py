"""WebRTC live-stream support shared by Ring devices that offer live view."""

from __future__ import annotations

import contextlib
import logging
import time
from typing import TYPE_CHECKING, Any

import aiofiles

from python_ring.const import API_URI_SNAPSHOT, ICE_SERVERS, TAKE_SNAPSHOT_ENDPOINT
from python_ring.exceptions import RingError
from python_ring.webrtcstream import RingWebRtcMessageCallback, RingWebRtcStream

if TYPE_CHECKING:
    from python_ring.ring import Ring

_LOGGER = logging.getLogger(__name__)


class RingWebRtcMixin:
    """WebRTC stream management for devices that support live view.

    Used by doorbells/cameras and by intercoms (``RingOther``), which use the
    same signalling as cameras.
    """

    _ring: Ring
    device_api_id: int
    _webrtc_streams: dict[str, RingWebRtcStream]
    _attrs: dict[str, Any]

    async def async_take_snapshot(
        self, max_age: int = 30, max_wait: int = 10, filename: str | None = None
    ) -> bytes | None:
        """
        Take a snapshot and download it.

        If a snapshot already exists which is less that max_age seconds old, it will
        be returned immediately. Otherwise, we'll wait at most max_wait seconds for
        a fresh one before giving up. A 404 response from this method typically
        indicates a server-side timeout (try increasing max_wait).
        """
        request_time_s = time.time()
        oldest_ms = int(request_time_s - max_age) * 1000

        params = {
            "after-ms": oldest_ms,
            "max-wait-ms": max_wait * 1000,
            "extras": "force",
        }

        resp = await self._ring.async_query(
            TAKE_SNAPSHOT_ENDPOINT.format(self._attrs.get("id")),
            extra_params=params,
            base_uri=API_URI_SNAPSHOT,
            timeout=max_wait + 1,
        )

        snapshot = resp.content
        if filename:
            async with aiofiles.open(filename, "wb") as jpg:
                await jpg.write(snapshot)
            return None
        return snapshot

    async def generate_webrtc_stream(
        self, sdp_offer: str, *, keep_alive_timeout: int | None = 30
    ) -> str:
        """Generate the rtc stream."""
        if session_id := RingWebRtcStream.get_sdp_session_id(sdp_offer):

            async def _close_callback() -> None:
                # The stream is already closing itself; only forget it.
                self._webrtc_streams.pop(session_id, None)

            stream = RingWebRtcStream(
                self._ring,
                self.device_api_id,
                keep_alive_timeout=keep_alive_timeout,
                on_close_callback=_close_callback,
            )
            # Register first so ICE candidates arriving during generate reach
            # the stream (trickle-ICE race).
            self._webrtc_streams[session_id] = stream
            try:
                sdp_answer = await stream.generate(sdp_offer)
                # generate will raise if no sdp answer as no callback passed
                assert sdp_answer  # noqa: S101
            except BaseException:
                await self._discard_webrtc_stream(session_id, stream)
                raise
            return sdp_answer
        msg = "Unable to generate the stream, could not extract session id from offer."
        raise RingError(msg)

    async def generate_async_webrtc_stream(
        self,
        sdp_offer: str,
        session_id: str,
        on_message_callback: RingWebRtcMessageCallback,
        *,
        keep_alive_timeout: int | None = 60 * 5,
    ) -> None:
        """Generate the rtc stream. Will callback with answers and ICE candidates."""

        async def _close_callback() -> None:
            # Called from the stream's own reader task when Ring ends the
            # session. The stream is already closing itself, so only forget
            # it: calling close() again would re-enter _close().
            self._webrtc_streams.pop(session_id, None)

        stream = RingWebRtcStream(
            self._ring,
            self.device_api_id,
            on_message_callback=on_message_callback,
            keep_alive_timeout=keep_alive_timeout,
            on_close_callback=_close_callback,
        )
        self._webrtc_streams[session_id] = stream
        try:
            await stream.generate(sdp_offer)
        except BaseException:
            await self._discard_webrtc_stream(session_id, stream)
            raise

    async def _discard_webrtc_stream(
        self, session_id: str, stream: RingWebRtcStream
    ) -> None:
        """Forget and close a stream whose generation failed or was cancelled."""
        self._webrtc_streams.pop(session_id, None)
        with contextlib.suppress(Exception):
            await stream.close()

    async def on_webrtc_candidate(
        self, session_id: str, candidate: str, multi_line_index: int
    ) -> None:
        """Send an ICE candidate."""
        if stream := self._webrtc_streams.get(session_id):
            await stream.on_ice_candidate(candidate, multi_line_index)
        else:
            _LOGGER.debug(
                "Ignoring ICE candidate for unknown or closed WebRTC session %s",
                session_id,
            )

    async def close_webrtc_stream(self, session_id: str) -> None:
        """Close the rtc stream."""
        stream = self._webrtc_streams.pop(session_id, None)
        if stream:
            await stream.close()

    def sync_close_webrtc_stream(self, session_id: str) -> None:
        """Close the rtc stream."""
        stream = self._webrtc_streams.pop(session_id, None)
        if stream:
            stream.sync_close()

    async def keep_alive_webrtc_stream(self, sdp_session_id: str) -> None:
        """Keep alive the rtc stream."""
        stream = self._webrtc_streams.get(sdp_session_id, None)
        if stream:
            await stream.keep_alive()

    def get_ice_servers(self) -> list[str]:
        """Return the ICE servers."""
        return ICE_SERVERS
