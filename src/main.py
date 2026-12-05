from __future__ import annotations

import argparse
import logging
from pathlib import Path

from atem_graphics import (
    connect_atem,
    describe_switcher,
    download_still,
    disconnect_atem,
    flatten_psd_to_png,
    get_switcher_connection_summary,
    put_media_player_on_dsk,
    select_still_for_media_player,
    take_dsk_off_air,
    upload_still,
)

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="ATEM graphics loader: flatten PSDs and connect to Blackmagic ATEM switchers."
    )

    parser.add_argument("--ip", required=True, help="ATEM switcher IP address")
    parser.add_argument("--psd", type=Path, help="Path to a PSD file to flatten")
    parser.add_argument("--out", type=Path, help="Output PNG path (defaults to PSD filename with .png)")
    parser.add_argument("--timeout", type=int, default=10, help="Connection timeout in seconds")
    parser.add_argument("--no-alpha", dest="keep_alpha", action="store_false", help="Do not preserve alpha channel")
    parser.add_argument("--debug", action="store_true", help="Enable debug logging")
    parser.add_argument("--still-slot", type=int, help="Existing ATEM still slot to load (1-based)")
    parser.add_argument("--media-player", type=int, default=1, help="Media player for --still-slot (default: 1)")
    parser.add_argument("--dsk", type=int, default=1, help="Downstream keyer to use (default: 1)")
    parser.add_argument("--off-air", action="store_true", help="Take the selected DSK off air")
    parser.add_argument("--upload", action="store_true", help="Upload --psd to --still-slot")
    parser.add_argument("--download-slot", type=int, help="Download this still slot to --out")
    parser.add_argument(
        "--diagnose", action="store_true",
        help="Write a read-only diagnostics report for the switcher (to --out, or the current folder)",
    )

    args = parser.parse_args()

    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
        for noisy_logger in ("pyatem", "UdpTransport", "AtemProtocol"):
            logging.getLogger(noisy_logger).setLevel(logging.INFO)

    if args.diagnose:
        import time

        from atem_diagnostics import run_diagnostics
        from ui import UI_BUILD

        logging.getLogger().setLevel(logging.WARNING)
        report, summary = run_diagnostics(args.ip, UI_BUILD)
        print(report)
        target = args.out or Path(f"atem-diagnostics-{time.strftime('%Y%m%d-%H%M%S')}.txt")
        target.write_text(report, encoding="utf-8")
        print(f"Report saved to {target}")
        return

    if not args.psd and not args.off_air and args.still_slot is None and args.download_slot is None:
        parser.error("provide --psd, --still-slot, --download-slot, --off-air or --diagnose")
    if args.upload and (not args.psd or args.still_slot is None):
        parser.error("--upload requires --psd and --still-slot")
    if args.download_slot is not None and not args.out:
        parser.error("--download-slot requires --out")

    png_path = None
    if args.psd:
        output_path = args.out or args.psd.with_suffix(".png")
        print(f"Flattening PSD {args.psd} -> {output_path}")
        png_path = flatten_psd_to_png(args.psd, output_path=output_path, keep_alpha=args.keep_alpha)
        print(f"Saved PNG: {png_path}")

    if args.upload:
        upload_still(args.ip, png_path, args.still_slot)
        print(f"Uploaded {png_path.name} to ATEM still slot {args.still_slot}.")
        return
    if args.download_slot is not None:
        downloaded_path = download_still(args.ip, args.download_slot, args.out)
        print(f"Downloaded ATEM still slot {args.download_slot} to {downloaded_path}.")
        return

    print(f"Connecting to ATEM at {args.ip}")
    try:
        switcher = connect_atem(
            args.ip,
            timeout=args.timeout,
            wait_for_full_handshake=True,
            log_level=logging.DEBUG if args.debug else logging.ERROR,
        )
    except RuntimeError as exc:
        print(f"ERROR: {exc}")
        print("The PSD conversion succeeded, but the ATEM connection failed.")
        return

    try:
        connection_summary = get_switcher_connection_summary(switcher)
        print("ATEM connection summary:")
        print(f"  Alive: {connection_summary['alive']}")
        print(f"  Connected: {connection_summary['connected']}")
        print(f"  Handshake started: {connection_summary['handshakeStarted']}")
        print(f"  Init payload received: {connection_summary['initPayloadSent']}")

        state = describe_switcher(switcher)
        print("Switch state:")
        print(f"  Model: {state['model']}")
        print(f"  IP: {state['ip']}")
        print(f"  Still Banks: {state['stillBanks']}")
        print(f"  Media Players: {len(state['mediaPlayers'])}")
        if args.still_slot is not None:
            select_still_for_media_player(switcher, args.media_player, args.still_slot)
            put_media_player_on_dsk(switcher, args.media_player, args.dsk, on_air=True)
            print(f"Loaded still {args.still_slot} on media player {args.media_player}, DSK {args.dsk} on air.")
        if args.off_air:
            take_dsk_off_air(switcher, args.dsk)
            print(f"DSK {args.dsk} taken off air.")
    finally:
        disconnect_atem(switcher)

    if png_path:
        print(f"PNG output available at: {png_path}")


if __name__ == "__main__":
    main()
