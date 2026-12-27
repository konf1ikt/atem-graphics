from __future__ import annotations

import logging
from multiprocessing import connection
import queue
import struct
import threading
import time
from concurrent.futures import Future
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Optional, Tuple

from PIL import Image, ImageOps

if TYPE_CHECKING:
    from pyatem.protocol import AtemProtocol
from psd_tools import PSDImage
import PyATEMMax

logger = logging.getLogger(__name__)


class _UnparsedRecordFilter(logging.Filter):
    """Drop PyATEMMax's complaints about switcher records it cannot parse.

    On every connection the switcher sends its whole state, about 120 record
    types on an ATEM Mini Pro. PyATEMMax predates many of them (Fairlight
    audio, streaming, recording...) and logs "Received UNKNOWN command" and
    "Wrong value for ..." for each, hundreds of lines per Take to air. This
    app uses none of those records, so the lines carry no information; the
    diagnostics report lists every record type a switcher sends instead.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:
            return True
        return not ("UNKNOWN" in message or message.startswith("Wrong value for"))


_UNPARSED_RECORD_FILTER = _UnparsedRecordFilter()
for _pyatemmax_logger in ("ATEMConnectionManager", "ATEMMax"):
    logging.getLogger(_pyatemmax_logger).addFilter(_UNPARSED_RECORD_FILTER)


def flatten_psd_to_png(
    psd_path: Path,
    output_path: Optional[Path] = None,
    max_size: Optional[Tuple[int, int]] = None,
    keep_alpha: bool = True,
) -> Path:
    """Flatten a PSD file and save it as PNG.

    The output image is preserved as RGBA by default so it can be used as a
    pre-keyed graphic for an ATEM media player.
    """

    psd_path = Path(psd_path)
    if not psd_path.exists():
        raise FileNotFoundError(f"PSD file not found: {psd_path}")

    try:
        psd = PSDImage.open(psd_path)
        image = psd.composite()
    except Exception as exc:
        try:
            with Image.open(psd_path) as opened:
                image = opened.convert("RGBA")
        except Exception as fallback_exc:
            raise ValueError(
                f"Unable to parse PSD '{psd_path}': {exc}. "
                "The file may be malformed, not a real Photoshop PSD, or use an unsupported color mode."
            ) from fallback_exc

    if max_size is not None:
        image = ImageOps.fit(image, max_size, Image.Resampling.LANCZOS, centering=(0.5, 0.5))

    if keep_alpha:
        if image.mode != "RGBA":
            image = image.convert("RGBA")
    else:
        if image.mode != "RGB":
            image = image.convert("RGB")

    output_path = Path(output_path) if output_path is not None else psd_path.with_suffix(".png")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path, format="PNG")
    logger.info("Flattened PSD saved as %s", output_path)
    return output_path


def select_still_for_media_player(
    switcher: PyATEMMax.ATEMMax, media_player: int, still_slot: int
) -> None:
    """Point a media player at an existing media-pool still.

    ``media_player`` and ``still_slot`` are the one-based values shown in ATEM
    Software Control.  PyATEMMax uses zero-based values internally, so keeping
    the conversion here prevents the most common off-by-one mistake.
    """

    if media_player < 1 or media_player > 4:
        raise ValueError("Media player must be between 1 and 4")
    still_banks = getattr(switcher.mediaPlayer, "stillBanks", 0)
    if still_slot < 1 or (still_banks and still_slot > still_banks):
        raise ValueError(f"Still slot must be between 1 and {still_banks or 32}")

    player = f"mediaPlayer{media_player}"
    switcher.setMediaPlayerSourceType(player, "still")
    switcher.setMediaPlayerSourceStillIndex(player, still_slot - 1)


# Frame rates of the switcher's video modes (VidM codes), as listed by
# pyatem; interlaced modes run at half their field rate in frames.
_VIDEO_MODE_FPS = {
    0: 29.97, 1: 25, 2: 29.97, 3: 25, 4: 50, 5: 59.94, 6: 25, 7: 29.97,
    8: 23.98, 9: 24, 10: 25, 11: 29.97, 12: 50, 13: 59.94,
    14: 23.98, 15: 24, 16: 25, 17: 29.97, 18: 50, 19: 59.94,
    20: 23.98, 21: 24, 22: 25, 23: 29.97, 24: 50, 25: 59.94,
    26: 30, 27: 60, 28: 60, 29: 30,
}
DEFAULT_FPS = 30.0


def switcher_fps(switcher: PyATEMMax.ATEMMax) -> float:
    """Frame rate of the switcher's video mode (30 if it is not known)."""

    return float(_VIDEO_MODE_FPS.get(getattr(switcher, "atemcg_video_mode", None), DEFAULT_FPS))


def fade_frames(seconds: float, fps: float) -> int:
    """A fade length in frames, as the switcher's DSK rate takes it (1-250)."""

    return min(max(round(seconds * fps), 1), 250)


def _dsk_auto(switcher: PyATEMMax.ATEMMax, keyer: int) -> None:
    """Send DDsA: run the DSK's auto transition (a mix over its rate).

    PyATEMMax's execDownstreamKeyerAutoKeyer() refuses to send unless its
    ``connected`` flag is set, which current firmware never makes true (see
    connect_atem), so the command is built the same way here without that check.
    """

    switcher._prepareCommandPacket("DDsA", 4)
    switcher._outBuf.setU8(0, keyer)
    switcher._finishCommandPacket()


def _set_dsk_on_air(switcher: PyATEMMax.ATEMMax, keyer: int, on_air: bool, fade: Optional[int]) -> None:
    """Cut the zero-based ``keyer`` on or off air, or fade it over ``fade`` frames."""

    if not fade:
        switcher.setDownstreamKeyerOnAir(keyer, on_air)
        return
    switcher.setDownstreamKeyerRate(keyer, fade)
    # The auto transition toggles the keyer, so only run it when the keyer is
    # not already where it should end up.
    if bool(switcher.downstreamKeyer[keyer].onAir) != on_air:
        _dsk_auto(switcher, keyer)


def put_media_player_on_dsk(
    switcher: PyATEMMax.ATEMMax,
    media_player: int,
    downstream_keyer: int = 1,
    on_air: bool = True,
    fade: Optional[int] = None,
) -> None:
    """Configure a downstream keyer for an ATEM media-player fill/key pair.

    With ``fade`` (frames, 1-250) the keyer mixes on air instead of cutting.
    """

    if media_player < 1 or media_player > 4:
        raise ValueError("Media player must be between 1 and 4")
    if downstream_keyer < 1 or downstream_keyer > 4:
        raise ValueError("Downstream keyer must be between 1 and 4")

    keyer = downstream_keyer - 1
    switcher.setDownstreamKeyerFillSource(keyer, f"mediaPlayer{media_player}")
    switcher.setDownstreamKeyerKeySource(keyer, f"mediaPlayer{media_player}Key")
    # PSD transparency is supplied by the ATEM media player as a separate key;
    # it is not a pre-multiplied fill signal.
    switcher.setDownstreamKeyerPreMultiplied(keyer, False)
    _set_dsk_on_air(switcher, keyer, on_air, fade)


def take_dsk_off_air(switcher: PyATEMMax.ATEMMax, downstream_keyer: int = 1, fade: Optional[int] = None) -> None:
    """Remove the graphic from program output without deleting its still.

    With ``fade`` (frames, 1-250) the keyer mixes off air instead of cutting.
    """

    if downstream_keyer < 1 or downstream_keyer > 4:
        raise ValueError("Downstream keyer must be between 1 and 4")
    _set_dsk_on_air(switcher, downstream_keyer - 1, False, fade)


def upload_still(
    ip: str,
    image_path: Optional[Path],
    still_slot: int,
    name: Optional[str] = None,
    timeout: int = 90,
    connection: Optional["AtemProtocol"] = None,
    blank: bool = False,
) -> None:
    """Upload a PNG/PSD-rendered image to an ATEM media-pool still slot.

    PyATEMMax does not expose file transfer commands.  The companion
    OpenSwitcher ``pyatem`` protocol implementation handles the required media
    lock, YCbCrA conversion, RLE chunking, flow control, and MD5 confirmation.

    With ``blank=True`` no image file is needed: a fully transparent frame is
    built at the switcher's own resolution, which is only known once connected.
    """

    if still_slot < 1:
        raise ValueError("Still slot must be 1 or greater")
    try:
        from pyatem import media
        from pyatem.command import TransferUploadRequestCommand
        from pyatem.protocol import AtemProtocol
    except ImportError as exc:
        raise RuntimeError("Media transfer requires pyatem. Run: pip install -r requirements.txt") from exc

    if blank:
        image_path = None
    else:
        if image_path is None:
            raise ValueError("image_path is required unless blank=True")
        image_path = Path(image_path)
        if not image_path.is_file():
            raise FileNotFoundError(f"Image not found: {image_path}")

    owns_connection = connection is None

    if owns_connection:
        connection = AtemProtocol(ip)

    assert connection is not None

    def run_upload(
        connection: AtemProtocol,
        compress_upload: bool,
        attempt_timeout: int,
) -> None:
        logger.info("Active Python threads: %d", threading.active_count())

            
        completed = False
        started = False
        error: Optional[str] = None
        waiting_for_prereqs_logged = False
        last_progress_bucket = -1
        last_heartbeat_log = 0.0
        compress_label = "compressed" if compress_upload else "uncompressed"
        original_upload_init = TransferUploadRequestCommand.__init__

        def patched_upload_init(self, transfer, store, slot, length, mode):
            mode = (
                TransferUploadRequestCommand.MODE_WRITE_RLE
                if compress_upload
                else TransferUploadRequestCommand.MODE_WRITE
            )
            return original_upload_init(self, transfer, store, slot, length, mode)

        def start_upload(*_args: object) -> None:
            nonlocal started, error, waiting_for_prereqs_logged
            if started:
                return
            mode = connection.mixerstate.get("video-mode")
            slots = connection.mixerstate.get("mediaplayer-slots")
            if mode is None or slots is None:
                if not waiting_for_prereqs_logged:
                    logger.debug(
                        "Upload (%s) waiting for switcher metadata: video-mode=%s, mediaplayer-slots=%s",
                        compress_label,
                        mode is not None,
                        slots is not None,
                    )
                    waiting_for_prereqs_logged = True
                return
            if still_slot > slots.stills:
                error = f"Still slot must be between 1 and {slots.stills}"
                return
            started = True
            logger.info(
                "Starting still upload to slot %d (%s) at resolution %s",
                still_slot,
                compress_label,
                mode.get_resolution(),
            )
            resolution = mode.get_resolution()

            if blank:
                raw_frame = Image.new("RGBA", resolution, (0, 0, 0, 0)).tobytes()
            else:
                with Image.open(image_path) as source:
                    source = source.convert("RGBA")

                    if source.size != resolution:
                        if source.size == (1280, 720) and resolution == (1920, 1080):
                            logger.info(
                                "Scaling legacy %s artwork to ATEM resolution %s",
                                source.size,
                                resolution,
                            )
                            source = source.resize(resolution, Image.Resampling.LANCZOS)
                        else:
                            raise ValueError(
                                f"Image resolution {source.size} does not match ATEM resolution {resolution}"
                            )

                    frame = source
                    raw_frame = bytes(
                        value for pixel in frame.getdata() for value in pixel
                    )

            logger.info(
                "Queueing upload to ATEM store=0 slot=%d (1-based: %d)",
                still_slot - 1,
                still_slot,
            )

            connection.upload(
                0,
                still_slot - 1,
                media.rgb_to_atem(raw_frame, *resolution),
                name=(name or (image_path.stem if image_path else "blank"))[:63],
                compress=compress_upload,
            )

        def finish_upload(store: int, slot: int) -> None:
            nonlocal completed
            if store == 0 and slot == still_slot - 1:
                logger.info("Upload acknowledged by ATEM for still slot %d", still_slot)
                completed = True

        def on_connected(*_args: object) -> None:
            logger.debug("AtemProtocol connected, starting still upload")
            start_upload()

        def on_video_mode_change(*_args: object) -> None:
            logger.debug("Received video-mode change during upload (%s)", compress_label)
            start_upload()

        def on_media_slots_change(*_args: object) -> None:
            logger.debug("Received mediaplayer-slots change during upload (%s)", compress_label)
            start_upload()

        def on_lock_obtained(store: int) -> None:
            logger.debug("Upload lock obtained for store %s (%s)", store, compress_label)

        def on_transfer_progress(store: int, slot: int, progress: float) -> None:
            nonlocal last_progress_bucket, last_heartbeat_log
            bucket = int(progress * 10)
            now = time.monotonic()
            if bucket == last_progress_bucket and now - last_heartbeat_log < 10:
                return
            last_progress_bucket = bucket
            last_heartbeat_log = now
            logger.debug(
                "Upload transfer progress store=%s slot=%s progress=%.1f%% (%s)",
                store,
                slot,
                progress * 100,
                compress_label,
            )

        def on_upload_progress(store: int, slot: int, percent: float, sent: int, total: int) -> None:
            nonlocal last_progress_bucket, last_heartbeat_log
            bucket = int(percent // 10)
            now = time.monotonic()
            if bucket == last_progress_bucket and now - last_heartbeat_log < 10:
                return
            last_progress_bucket = bucket
            last_heartbeat_log = now
            logger.debug(
                "Upload send progress store=%s slot=%s percent=%.1f sent=%s total=%s (%s)",
                store,
                slot,
                percent,
                sent,
                total,
                compress_label,
            )

        def on_file_transfer_error(*args: object) -> None:
            logger.warning("Upload transfer error during %s: %s", compress_label, args)

        def on_transfer_complete(*_args: object) -> None:
            logger.debug("Upload transfer complete event received (%s)", compress_label)

        connected_cb = connection.on("connected", on_connected)
        video_mode_cb = connection.on("change:video-mode", on_video_mode_change)
        media_slots_cb = connection.on("change:mediaplayer-slots", on_media_slots_change)
        lock_cb = connection.on("lock-obtained", on_lock_obtained)
        transfer_progress_cb = connection.on("transfer-progress", on_transfer_progress)
        upload_progress_cb = connection.on("upload-progress", on_upload_progress)
        file_error_cb = connection.on("file-transfer-error", on_file_transfer_error)
        file_complete_cb = connection.on("file-transfer-data-complete", on_transfer_complete)
        transfer_complete_cb = connection.on("transfer-complete", on_transfer_complete)
        upload_done_cb = connection.on("upload-done", finish_upload)

        if owns_connection:
            logger.info("Connecting to ATEM for still upload (%s)", compress_label)
            connection.connect()

        try:
            TransferUploadRequestCommand.__init__ = patched_upload_init
            deadline = time.monotonic() + attempt_timeout
            last_status_log = 0.0
            lock_deadline = time.monotonic() + min(15, attempt_timeout)
            while not completed and error is None:
                if time.monotonic() >= deadline:
                    raise TimeoutError(
                        "Timed out waiting for ATEM media upload "
                        f"(started={started}, mode={'video-mode' in connection.mixerstate}, "
                        f"slots={'mediaplayer-slots' in connection.mixerstate}, "
                        f"transport={compress_label})"
                    )
                if started and not completed and not connection.transfer_requested and time.monotonic() >= lock_deadline:
                    raise TimeoutError(
                        "Timed out waiting for ATEM lock/transfer start "
                        f"(started={started}, transfer_requested={connection.transfer_requested}, "
                        f"transport={compress_label})"
                    )
                if not started:
                    start_upload()
                _pump(connection)
                now = time.monotonic()
                if now - last_status_log >= 30:
                    logger.debug(
                        "Upload progress (%s): started=%s completed=%s has_video_mode=%s has_slots=%s",
                        compress_label,
                        started,
                        completed,
                        'video-mode' in connection.mixerstate,
                        'mediaplayer-slots' in connection.mixerstate,
                    )
                    last_status_log = now
            if error:
                raise RuntimeError(error)
        finally:
                connection.off("connected", connected_cb)
                connection.off("change:video-mode", video_mode_cb)
                connection.off("change:mediaplayer-slots", media_slots_cb)
                connection.off("lock-obtained", lock_cb)
                connection.off("transfer-progress", transfer_progress_cb)
                connection.off("upload-progress", upload_progress_cb)
                connection.off("file-transfer-error", file_error_cb)
                connection.off("file-transfer-data-complete", file_complete_cb)
                connection.off("transfer-complete", transfer_complete_cb)
                connection.off("upload-done", upload_done_cb)


                TransferUploadRequestCommand.__init__ = original_upload_init


                if owns_connection:
                    _close_pyatem_connection(connection)
                    logger.info("Transport type: %s", type(connection.transport))
                    logger.info(
                    "Transport attrs: %s",
                    [x for x in dir(connection.transport) if not x.startswith("__")]
            )
                    logger.info(
                    "After cleanup: thread alive=%s, socket=%s, state=%s",
                    connection.transport.thread.is_alive(),
                    connection.transport.sock.fileno(),
                    connection.transport.state,
            )
    try:
        logger.info("Upload attempt strategy: standard/compressed")
        run_upload(
            connection,
            compress_upload=True,
            attempt_timeout=timeout,
        )
    except (TimeoutError, RuntimeError) as exc:
        raise RuntimeError(f"ATEM still upload failed: {exc}") from exc


def download_still(ip: str, still_slot: int, output_path: Path, timeout: int = 90) -> Path:
    """Download an ATEM media-pool still and save it as a transparent PNG."""

    if still_slot < 1:
        raise ValueError("Still slot must be 1 or greater")
    try:
        from pyatem import media
        from pyatem.protocol import AtemProtocol
    except ImportError as exc:
        raise RuntimeError("Media transfer requires pyatem. Run: pip install -r requirements.txt") from exc

    connection = AtemProtocol(ip)
    downloaded: Optional[bytes] = None
    started = False
    error: Optional[str] = None

    def start_download(*_args: object) -> None:
        nonlocal started, error
        if started:
            return
        slots = connection.mixerstate.get("mediaplayer-slots")
        if slots is None:
            return
        if still_slot > slots.stills:
            error = f"Still slot must be between 1 and {slots.stills}"
            return
        started = True
        connection.download(0, still_slot - 1)

    def finish_download(store: int, slot: int, data: bytes) -> None:
        nonlocal downloaded
        if store == 0 and slot == still_slot - 1:
            downloaded = data

    connection.on("connected", start_download)
    connection.on("change:mediaplayer-slots", start_download)
    connection.on("download-done", finish_download)
    connection.connect()
    try:
        deadline = time.monotonic() + timeout
        while downloaded is None and error is None:
            if time.monotonic() >= deadline:
                raise TimeoutError("Timed out waiting for ATEM media download")
            _pump(connection)
        if error:
            raise RuntimeError(error)
    finally:
        _close_pyatem_connection(connection)

    mode = connection.mixerstate["video-mode"]
    rgba = media.atem_to_rgb(downloaded, *mode.get_resolution())
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    Image.frombytes("RGBA", mode.get_resolution(), rgba).save(output_path, "PNG")
    return output_path


def download_stills(
    ip: str,
    still_slots: list[int],
    on_still: Callable[[int, str, Image.Image], None],
    should_stop: Callable[[], bool] = lambda: False,
    connect_timeout: float = 20,
    still_timeout: float = 30,
    attempt_timeout: float = 2,
) -> None:
    """Download several stills over one connection.

    ``on_still(slot, hash, image)`` is called for each used slot, with the hash
    the switcher reports for it. Gives up early once ``should_stop()`` is true.
    """

    try:
        from pyatem import media
        from pyatem.protocol import AtemProtocol
    except ImportError as exc:
        raise RuntimeError("Media transfer requires pyatem. Run: pip install -r requirements.txt") from exc

    ready = False
    received: dict[int, bytes] = {}

    def on_connected(*_args: object) -> None:
        nonlocal ready
        ready = True

    def on_download(store: int, index: int, data: bytes) -> None:
        if store == 0:
            received[index] = data

    def open_connection() -> "AtemProtocol":
        opened = AtemProtocol(ip)
        opened.on("connected", on_connected)
        opened.on("download-done", on_download)
        opened.connect()
        return opened

    connection = open_connection()
    try:
        # pyatem asks only once, and a switcher that is full refuses. Places
        # free up within seconds, so keep asking with a new connection.
        deadline = time.monotonic() + connect_timeout
        next_attempt = time.monotonic() + attempt_timeout
        while not ready:
            if should_stop():
                return
            now = time.monotonic()
            if now >= deadline:
                raise TimeoutError("The switcher did not accept a connection; it may have no free connection places")
            if now >= next_attempt and not getattr(connection, "connected", False):
                _close_pyatem_connection(connection)
                connection = open_connection()
                next_attempt = time.monotonic() + attempt_timeout
            _pump(connection)

        size = connection.mixerstate["video-mode"].get_resolution()
        for slot in still_slots:
            index = slot - 1
            info = connection.mixerstate.get("mediaplayer-file-info", {}).get(index)
            if info is None or not info.is_used:
                continue
            still_hash = bytes(info.hash).hex()
            connection.download(0, index)
            deadline = time.monotonic() + still_timeout
            while index not in received:
                if should_stop():
                    return
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"Timed out downloading still slot {slot}")
                _pump(connection)
            rgba = media.atem_to_rgb(received.pop(index), *size)
            on_still(slot, still_hash, Image.frombytes("RGBA", size, rgba))
    finally:
        _close_pyatem_connection(connection)


def _clear_still_command(index: int):
    """The ``CSTL`` (clear still) command: empties one media-pool still slot.

    This is what ATEM Software Control's media-pool "Clear" sends. Neither
    pyatem nor PyATEMMax implements it. Layout, verified on an ATEM Mini Pro
    (protocol 2.32): u8 zero-based still index, then 3 padding bytes.
    """

    import struct

    from pyatem.command import Command

    class ClearStillCommand(Command):
        def get_command(self):
            return self._make_command('CSTL', struct.pack('>B3x', index))

    return ClearStillCommand()


def clear_still_slot(ip: str, still_slot: int, timeout: int = 15) -> None:
    """Empty an ATEM media-pool still slot, like "Clear" in ATEM Software Control.

    The slot is left unused (no image, no name). Waits until the switcher
    reports the slot as empty.
    """

    if still_slot < 1:
        raise ValueError("Still slot must be 1 or greater")
    try:
        from pyatem.protocol import AtemProtocol
    except ImportError as exc:
        raise RuntimeError("Clearing stills requires pyatem. Run: pip install -r requirements.txt") from exc

    connection = AtemProtocol(ip)
    index = still_slot - 1
    ready = False
    sent = False
    cleared = False
    error: Optional[str] = None

    def on_connected(*_args: object) -> None:
        nonlocal ready
        ready = True
        send_clear()

    def send_clear() -> None:
        # Only once the initial state dump is over: the dump still carries the
        # slot's old details, and a clear sent during it is not confirmed.
        nonlocal sent, error
        if sent or not ready:
            return
        slots = connection.mixerstate.get("mediaplayer-slots")
        if slots is None:
            return
        if still_slot > slots.stills:
            error = f"Still slot must be between 1 and {slots.stills}"
            return
        sent = True
        connection.send_commands([_clear_still_command(index)])

    def on_file_info(contents: object) -> None:
        nonlocal cleared
        # Type 0 is a still (1 would be a clip in the same index range).
        if sent and getattr(contents, "type", 0) == 0 and not getattr(contents, "is_used", True):
            cleared = True

    connection.on("connected", on_connected)
    connection.on(f"change:mediaplayer-file-info:{index}", on_file_info)
    connection.connect()
    try:
        deadline = time.monotonic() + timeout
        while not cleared and error is None:
            if time.monotonic() >= deadline:
                raise TimeoutError(
                    "The switcher did not confirm the cleared still slot"
                    if sent else "Timed out connecting to the ATEM to clear the still slot"
                )
            _pump(connection)
        if error:
            raise RuntimeError(error)
    finally:
        _close_pyatem_connection(connection)
    logger.info("Cleared still slot %d", still_slot)


def blank_still_slot(ip: str, still_slot: int, timeout: int = 90) -> None:
    """Fill an ATEM still slot with a fully transparent frame (the slot stays in use).

    Unlike clear_still_slot(), the slot keeps an image, so a media player
    pointed at it shows nothing instead of whatever the switcher shows for an
    empty slot.
    """
    if still_slot < 1:
        raise ValueError("Still slot must be 1 or greater")

    upload_still(
        ip,
        None,
        still_slot,
        name=f"blank-slot-{still_slot}",
        timeout=timeout,
        blank=True,
    )


class _NoPacket(Exception):
    """Nothing arrived from the switcher for a moment."""


def _pump(connection: "AtemProtocol", wait: float = 0.5) -> None:
    """Handle the next packet, waiting at most ``wait`` seconds for one.

    pyatem's own loop() waits forever, so a switcher that refuses the
    connection ("fully booked") or goes quiet would never reach the caller's
    timeout.
    """

    transport = getattr(connection, "transport", None)
    packets = getattr(transport, "thread_recv_queue", None)
    if packets is not None and not getattr(transport, "atemcg_bounded", False):
        def receive():
            # pyatem handles keep-alives without returning, so the limit covers
            # the whole loop() call. Checked before taking a packet: none is lost.
            left = transport.atemcg_deadline - time.monotonic()
            try:
                if left <= 0:
                    raise queue.Empty
                return packets.get(timeout=left)
            except queue.Empty:
                raise _NoPacket from None

        transport._receive_packet = receive
        transport.atemcg_bounded = True
    if packets is not None:
        transport.atemcg_deadline = time.monotonic() + wait
    try:
        connection.loop()
    except _NoPacket:
        pass


def _end_udp_session(transport: object) -> None:
    """Sign off from the switcher and stop pyatem's network thread.

    pyatem cannot close a network connection: its thread would keep answering
    the switcher, which then keeps the connection place taken until the app
    quits.
    """

    sock = getattr(transport, "sock", None)
    thread = getattr(transport, "thread", None)
    outgoing = getattr(transport, "thread_queue", None)
    if sock is None or thread is None or outgoing is None:
        return

    def stop_thread(_packet: object) -> None:
        raise OSError("connection closed")  # pyatem's thread ends on an OSError

    # The thread reports that error; it is expected here.
    transport.log = logging.getLogger("atemcg.closed")
    transport.log.disabled = True
    transport._send_packet_low = stop_thread
    if thread.is_alive():
        outgoing.put(None)
        thread.join(timeout=1)
    session = getattr(transport, "session_id", None)
    try:
        if session is not None:
            # SYN packet with code 4: "disconnect".
            header = struct.pack(">HHH2xHH", (2 << 11) | 20, session, 0, 0, 0)
            sock.sendto(header + bytes([4, 0, 0, 0, 0, 0, 0, 0]), (transport.ip, transport.port))
    except OSError:
        pass
    if not thread.is_alive():
        for closing in (sock, getattr(outgoing, "_putsocket", None), getattr(outgoing, "_getsocket", None)):
            if closing is not None:
                closing.close()


def _close_pyatem_connection(connection: "AtemProtocol") -> None:
    try:
        from pyatem.command import LockCommand
        if getattr(connection, 'connected', False):
            connection.send_commands([LockCommand(0, False)])
            # Give the transport a few loop cycles to actually transmit the unlock.
            deadline = time.monotonic() + 1.0
            while time.monotonic() < deadline:
                try:
                    _pump(connection)
                except Exception:
                    break
    except Exception:
        pass
    try:
        transport = getattr(connection, 'transport', None)
        if transport is None:
            return
        _end_udp_session(transport)

        close_method = getattr(transport, 'close', None)
        if callable(close_method):
            try:
                close_method()
            except Exception:
                pass

        handle = getattr(transport, 'handle', None)
        if handle is not None:
            try:
                close_handle = getattr(handle, 'close', None)
                if callable(close_handle):
                    close_handle()
            except Exception:
                pass

        thread = getattr(transport, 'thread', None)
        if thread is not None and getattr(thread, 'is_alive', lambda: False)():
            try:
                thread.join(timeout=1)
            except Exception:
                pass
    except Exception:
        pass


def clear_all_still_slots(ip: str, timeout: int = 90) -> None:
    """Clear every available ATEM still slot by uploading a blank still to each slot."""
    switcher = connect_atem(ip, timeout=timeout, wait_for_full_handshake=True, log_level=logging.CRITICAL)
    still_count = getattr(switcher.mediaPlayer, "stillBanks", 0) or 32
    disconnect_atem(switcher)

    for still_slot in range(1, still_count + 1):
        clear_still_slot(ip, still_slot, timeout=timeout)


def get_switcher_connection_summary(switcher: PyATEMMax.ATEMMax) -> dict[str, bool]:
    return {
        "connected": getattr(switcher, "connected", False),
        "alive": getattr(switcher, "switcherAlive", False),
        "handshakeStarted": getattr(switcher, "handshakeStarted", False),
        "initPayloadSent": getattr(switcher, "_initPayloadSent", False),
    }


def start_switcher(ip: str, log_level: int = logging.INFO) -> PyATEMMax.ATEMMax:
    """Start a PyATEMMax connection without waiting for it.

    The returned object has an ``atemcg_init_complete`` event that is set each
    time the switcher finishes sending its initial state (``InCm``), including
    after PyATEMMax reconnects on its own.
    """

    switcher = PyATEMMax.ATEMMax()
    switcher.setLogLevel(log_level)
    switcher.setSocketLogLevel(log_level)

    init_complete = threading.Event()
    incm_handler = getattr(switcher, "_cmdHandlers", {}).get("InCm")
    if incm_handler is not None:
        original_callback = incm_handler["callback"]

        def on_init_complete(command: str) -> None:
            try:
                original_callback(command)
            finally:
                init_complete.set()

        incm_handler["callback"] = on_init_complete

    # PyATEMMax rejects newer video mode codes (an ATEM Mini Pro in 1080p30
    # sends 26), so keep the raw code for the frame rate before it parses.
    switcher.atemcg_video_mode = None
    vidm_handler = getattr(switcher, "_cmdHandlers", {}).get("VidM")
    if vidm_handler is not None:
        original_vidm = vidm_handler["callback"]

        def on_video_mode(command: str) -> None:
            # PyATEMMax loads the record into _inBuf inside its handler, so
            # read the code afterwards (also when the handler rejects it).
            try:
                original_vidm(command)
            finally:
                try:
                    switcher.atemcg_video_mode = switcher._inBuf.getU8(0)
                except Exception:
                    pass

        vidm_handler["callback"] = on_video_mode

    # Which keyers and media players exist: the switcher sends one DskS / MPCE
    # record for each (first byte: zero-based index), while PyATEMMax's own
    # state always has room for the most any model could have.
    switcher.atemcg_dsk_indexes = set()
    switcher.atemcg_player_indexes = set()
    for record, indexes in (("DskS", switcher.atemcg_dsk_indexes), ("MPCE", switcher.atemcg_player_indexes)):
        handler = getattr(switcher, "_cmdHandlers", {}).get(record)
        if handler is None:
            continue

        def on_unit(command: str, original=handler["callback"], indexes=indexes) -> None:
            try:
                original(command)
            finally:
                try:
                    indexes.add(switcher._inBuf.getU8(0))
                except Exception:
                    pass

        handler["callback"] = on_unit

    # The hash of the still in each slot (zero-based), which PyATEMMax drops:
    # it tells when a slot's contents changed. MPfe: u8 type (0 = still), pad,
    # u16 index, u8 used, 16-byte hash.
    switcher.atemcg_still_hashes = {}
    file_handler = getattr(switcher, "_cmdHandlers", {}).get("MPfe")
    if file_handler is not None:
        original_file = file_handler["callback"]

        def on_still_file(command: str) -> None:
            try:
                original_file(command)
            finally:
                try:
                    record = switcher._inBuf
                    if record.getU8(0) == 0:
                        digest = bytes(record.getU8(5 + i) for i in range(16)) if record.getU8(4) & 1 else b""
                        switcher.atemcg_still_hashes[record.getU8(3)] = digest.hex() if any(digest) else None
                except Exception:
                    pass

        file_handler["callback"] = on_still_file
    switcher.atemcg_init_complete = init_complete
    switcher.atemcg_ready_via = None

    # Work for the connection's own thread, see run_on_connection().
    jobs: queue.Queue = queue.Queue()
    switcher.atemcg_jobs = jobs
    original_loop = getattr(switcher, "_runLoop", None)
    if original_loop is not None:
        def run_loop(*args: object) -> bool:
            while True:
                try:
                    future, work = jobs.get_nowait()
                except queue.Empty:
                    return original_loop(*args)
                if not future.set_running_or_notify_cancel():
                    continue  # given up on: must not go on air late
                try:
                    future.set_result(work())
                except Exception as exc:
                    future.set_exception(exc)

        switcher._runLoop = run_loop

    # The switcher answers "fully booked" while too many sessions are open, and
    # closed sessions keep their place for a few seconds (an ATEM Mini Pro
    # refused about every fifth quick reconnect). PyATEMMax retries only after
    # its connection timeout, 5 s by default; retry every second instead.
    # The switcher sends state many times a second, so 1 s without contact
    # still reliably means the connection is lost.
    switcher.connect(ip, connTimeout=1)
    return switcher


def run_on_connection(switcher: PyATEMMax.ATEMMax, work: Callable[[], object], timeout: float = 1.0) -> object:
    """Run ``work`` on the connection's network thread and return its result.

    PyATEMMax builds commands and its automatic replies to the switcher in one
    shared buffer. On a connection that stays open, a command sent from another
    thread could be overwritten half way; between two packets it cannot. Work
    that has not started within ``timeout`` seconds is dropped, never run late.
    """

    future: Future = Future()
    switcher.atemcg_jobs.put((future, work))
    try:
        return future.result(timeout)
    except TimeoutError:
        if future.cancel():
            raise TimeoutError("The connection to the switcher is not responding") from None
        return future.result(timeout)


def connect_atem(
    ip: str,
    timeout: int = 10,
    wait_for_full_handshake: bool = True,
    log_level: int = logging.INFO,
) -> PyATEMMax.ATEMMax:
    """Connect to an ATEM switcher and wait until it has sent its full state.

    The switcher ends its initial state dump with an ``InCm`` (initialization
    complete) command. PyATEMMax receives it but, on current firmware (seen on
    an ATEM Mini Pro, protocol 2.32), never sets ``connected`` afterwards, so
    waiting on ``connected`` alone always ran into the timeout. This watches
    for ``InCm`` directly and returns as soon as it arrives, usually well under
    a tenth of a second.
    """

    switcher = start_switcher(ip, log_level)
    init_complete: threading.Event = switcher.atemcg_init_complete

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not wait_for_full_handshake and getattr(switcher, "switcherAlive", False):
            switcher.atemcg_ready_via = "udp"
            return switcher
        if init_complete.is_set():
            switcher.atemcg_ready_via = "InCm"
            return switcher
        if switcher.connected:
            switcher.atemcg_ready_via = "connected"
            return switcher
        time.sleep(0.01)

    if wait_for_full_handshake and getattr(switcher, "switcherAlive", False):
        switcher.atemcg_ready_via = "partial (timed out)"
        logger.warning(
            "ATEM responded at UDP level, but full handshake did not complete. "
            "Check ATEM firmware compatibility and network settings."
        )
        return switcher

    # Fall back to reporting the switcher if it is at least alive
    if getattr(switcher, "switcherAlive", False):
        logger.warning(
            "ATEM responded but connect() did not finish the full handshake. "
            "Using alive state for inspection."
        )
        return switcher

    try:
        switcher.disconnect()
    except Exception:
        pass
    raise RuntimeError(f"Could not connect to ATEM at {ip}")


def disconnect_atem(switcher: PyATEMMax.ATEMMax) -> None:
    if switcher and (getattr(switcher, "connected", False) or getattr(switcher, "switcherAlive", False)):
        switcher.disconnect()
        logger.info("Disconnected from ATEM %s", getattr(switcher, "ip", "unknown"))


def describe_switcher(switcher: PyATEMMax.ATEMMax) -> dict[str, object]:
    """Return a simple status dictionary for the connected switcher."""

    status: dict[str, object] = {
        "model": getattr(switcher, "atemModel", "unknown"),
        "connected": getattr(switcher, "connected", False),
        "ip": getattr(switcher, "ip", "unknown"),
        "stillBanks": getattr(switcher.mediaPlayer, "stillBanks", 0),
        "mediaPlayers": [],
        "stillFiles": [],
    }

    for index in range(1, 5):
        try:
            source = switcher.mediaPlayer.source[f"mediaPlayer{index}"]
            status["mediaPlayers"].append(
                {
                    "name": f"mediaPlayer{index}",
                    "type": getattr(source.type, "name", str(source.type)),
                    "stillIndex": source.stillIndex,
                    "clipIndex": source.clipIndex,
                }
            )
        except Exception:
            continue

    still_count = status["stillBanks"] or 32
    for still_index in range(still_count):
        try:
            still = switcher.mediaPlayer.stillFile[still_index]
            status["stillFiles"].append(
                {
                    "index": still_index + 1,
                    "isUsed": still.isUsed,
                    "fileName": still.fileName,
                }
            )
        except Exception:
            break

    return status


def _constant_name(value: object) -> str:
    """Name of a PyATEMMax enum value such as 'mediaPlayer1' or 'still'."""

    name = getattr(value, "name", None)
    return str(name if name else value)


def read_program_state(
    switcher: PyATEMMax.ATEMMax, dsk_count: int = 4, player_count: int = 4
) -> dict[str, object]:
    """What each downstream keyer and media player is showing, with still names.

    Returns {'stills': [{slot, used, name, hash}], 'mediaPlayers': [{index, type,
    slot, name}], 'dsks': [{index, onAir, fill, mediaPlayer, slot, name}]}.
    Slots and indexes are one-based. ``name`` is None for an empty slot:
    PyATEMMax keeps a cleared slot's old name and only drops its used flag.
    """

    still_count = getattr(switcher.mediaPlayer, "stillBanks", 0) or 0
    hashes = getattr(switcher, "atemcg_still_hashes", {})
    stills: list[dict[str, object]] = []
    for index in range(still_count):
        try:
            still = switcher.mediaPlayer.stillFile[index]
            used = bool(still.isUsed)
            stills.append({
                "slot": index + 1, "used": used, "name": still.fileName if used else None,
                "hash": hashes.get(index) if used else None,
            })
        except Exception:
            break

    def still_name(slot: int) -> object:
        return stills[slot - 1]["name"] if 0 < slot <= len(stills) else None

    players: list[dict[str, object]] = []
    for number in range(1, player_count + 1):
        entry: dict[str, object] = {"index": number, "type": None, "slot": None, "name": None}
        try:
            source = switcher.mediaPlayer.source[f"mediaPlayer{number}"]
            entry["type"] = _constant_name(source.type)
            if entry["type"] == "still":
                entry["slot"] = source.stillIndex + 1
                entry["name"] = still_name(source.stillIndex + 1)
            elif entry["type"] == "clip":
                entry["slot"] = source.clipIndex + 1
        except Exception:
            pass
        players.append(entry)

    keyers: list[dict[str, object]] = []
    for number in range(1, dsk_count + 1):
        entry = {"index": number, "onAir": False, "inTransition": False, "fill": None, "mediaPlayer": None, "slot": None, "name": None}
        try:
            keyer = switcher.downstreamKeyer[number - 1]
            entry["onAir"] = bool(keyer.onAir)
            entry["inTransition"] = bool(getattr(keyer, "inTransition", False))
            entry["fill"] = _constant_name(keyer.fillSource)
            fill = str(entry["fill"])
            if fill.startswith("mediaPlayer") and fill[11:].isdigit():
                player = int(fill[11:])
                entry["mediaPlayer"] = player
                if 0 < player <= len(players) and players[player - 1]["type"] == "still":
                    entry["slot"] = players[player - 1]["slot"]
                    entry["name"] = players[player - 1]["name"]
        except Exception:
            pass
        keyers.append(entry)

    return {"stills": stills, "mediaPlayers": players, "dsks": keyers}
