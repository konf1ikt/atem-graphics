"""Entry point for the packaged Linux app (and usable from a checkout).

Opens the UI in its own window. If no desktop window can be created (no Qt
WebEngine, no display), it falls back to the browser UI so the app still works.

    atem-graphics            desktop window, browser as fallback
    atem-graphics --web      browser UI only
    atem-graphics --cli ...  command-line tool (same options as src/main.py)
"""

from __future__ import annotations

import argparse
import logging
import os
import sys


def main(argv: list[str] | None = None) -> None:
    argv = list(sys.argv[1:] if argv is None else argv)
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(name)s: %(message)s')

    if argv and argv[0] == '--cli':
        import main as cli

        sys.argv = [sys.argv[0], *argv[1:]]
        cli.main()
        return

    parser = argparse.ArgumentParser(prog='atem-graphics', description='ATEM Graphics')
    parser.add_argument('--web', action='store_true', help='open the UI in your web browser instead of a window')
    parser.add_argument('--port', type=int, default=8000, help='first port to try for the local UI server')
    parser.add_argument('--no-browser', action='store_true', help='with --web: do not open a browser tab')

    import ui

    ui.add_remote_arguments(parser)
    args = parser.parse_args(argv)
    ui.check_remote_arguments(args)

    if sys.platform.startswith('linux'):
        # The Linux build bundles Qt WebEngine; without this pywebview tries
        # GTK first and logs a traceback when it is missing.
        os.environ.setdefault('PYWEBVIEW_GUI', 'qt')

    remote = {'remote': args.remote, 'remote_port': args.remote_port}
    if not args.web:
        try:
            ui.run_desktop_ui(port=args.port, **remote)
            return
        except RuntimeError as exc:
            cause = f' ({exc.__cause__})' if exc.__cause__ else ''
            logging.getLogger('atem-graphics').warning('%s%s Opening the browser UI instead.', exc, cause)

    ui.run_ui(port=args.port, open_browser=not args.no_browser, **remote)


if __name__ == '__main__':
    main()
