"""The single-page UI served by ui.py.

Placeholders (__UI_BUILD__, __API_HEADER_NAME__, __API_HEADER_VALUE__,
__REMOTE__) are filled in by the server. Everything is inline so the app works
offline. LOGIN_PAGE is what a remote device sees until it logs in.
"""

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>ATEM Graphics</title>
  <link rel="icon" type="image/png" href="/favicon.png" />
  <script>
    try {
      const savedTheme = localStorage.getItem('atem-cg-theme');
      const asked = new URLSearchParams(location.search).get('theme');
      const theme = ['light', 'dark', 'control'].includes(asked) ? asked : savedTheme;
      if (['light', 'dark', 'control'].includes(theme)) document.documentElement.dataset.theme = theme;
    } catch {}
  </script>
  <style>
    :root {
      color-scheme: dark;
      --bg: #0d1015;
      --bg-glow: rgba(79, 124, 255, 0.10);
      --surface: #151a21;
      --surface-2: #1b212a;
      --surface-3: #232b36;
      --border: #262f3b;
      --border-strong: #354152;
      --text: #e8edf3;
      --muted: #8b97a7;
      --faint: #5d6878;
      --accent: #5b8cff;
      --accent-strong: #7aa2ff;
      --accent-soft: rgba(91, 140, 255, 0.14);
      --on-accent: #ffffff;
      --live: #ff4d4f;
      --live-soft: rgba(255, 77, 79, 0.14);
      --ok: #3ccf8e;
      --ok-soft: rgba(60, 207, 142, 0.14);
      --warn: #f5b544;
      --warn-soft: rgba(245, 181, 68, 0.14);
      --err: #ff6b6b;
      --err-soft: rgba(255, 107, 107, 0.13);
      --checker-a: #1e252f;
      --checker-b: #262e3a;
      --shadow: 0 18px 48px rgba(0, 0, 0, 0.45);
      --radius: 14px;
      --radius-sm: 9px;
    }
    :root[data-theme="light"] {
      color-scheme: light;
      --bg: #f3f5f9;
      --bg-glow: rgba(79, 124, 255, 0.10);
      --surface: #ffffff;
      --surface-2: #f6f8fb;
      --surface-3: #edf1f6;
      --border: #e1e6ee;
      --border-strong: #cbd3de;
      --text: #18202b;
      --muted: #5f6b7b;
      --faint: #98a2b1;
      --accent: #3d6df2;
      --accent-strong: #2f5ad6;
      --accent-soft: rgba(61, 109, 242, 0.10);
      --live: #e5383b;
      --live-soft: rgba(229, 56, 59, 0.10);
      --ok: #16a06a;
      --ok-soft: rgba(22, 160, 106, 0.10);
      --warn: #c7831a;
      --warn-soft: rgba(199, 131, 26, 0.12);
      --err: #d93b3b;
      --err-soft: rgba(217, 59, 59, 0.09);
      --checker-a: #eef1f5;
      --checker-b: #e2e7ee;
      --shadow: 0 18px 48px rgba(24, 32, 43, 0.14);
    }
    * { box-sizing: border-box; }
    [hidden] { display: none !important; }
    html, body { height: 100%; }
    body {
      margin: 0;
      font: 14px/1.45 system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
      color: var(--text);
      background: radial-gradient(1200px 600px at 10% -10%, var(--bg-glow), transparent 60%), var(--bg);
      background-attachment: fixed;
      -webkit-font-smoothing: antialiased;
    }
    button, input, select { font: inherit; color: inherit; }
    .icon { width: 18px; height: 18px; flex: none; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
    .icon.sm { width: 15px; height: 15px; }
    .icon.lg { width: 28px; height: 28px; }
    .tabnum { font-variant-numeric: tabular-nums; }
    .muted { color: var(--muted); }
    .sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }

    /* ---------- Buttons & fields ---------- */
    .btn {
      display: inline-flex; align-items: center; justify-content: center; gap: 8px;
      height: 38px; padding: 0 14px; border-radius: var(--radius-sm);
      border: 1px solid var(--border-strong); background: var(--surface-2);
      cursor: pointer; font-weight: 550; white-space: nowrap;
      transition: background .15s, border-color .15s, transform .05s, opacity .15s;
    }
    .btn:hover { background: var(--surface-3); }
    .btn:active { transform: translateY(1px); }
    .btn:disabled { opacity: .45; cursor: not-allowed; transform: none; }
    .btn.primary { background: var(--accent); border-color: transparent; color: var(--on-accent); }
    .btn.primary:hover:not(:disabled) { background: var(--accent-strong); }
    .btn.live { background: var(--live); border-color: transparent; color: #fff; }
    .btn.live:hover:not(:disabled) { filter: brightness(1.08); }
    .btn.ghost { background: transparent; border-color: transparent; color: var(--muted); }
    .btn.ghost:hover:not(:disabled) { background: var(--surface-3); color: var(--text); }
    .btn.danger-armed { background: var(--err); border-color: transparent; color: #fff; }
    .btn.sm { height: 30px; padding: 0 10px; font-size: 13px; border-radius: 8px; }
    .btn.block { width: 100%; }
    .icon-btn {
      display: inline-grid; place-items: center; width: 34px; height: 34px; border-radius: 9px;
      border: 1px solid transparent; background: transparent; color: var(--muted); cursor: pointer;
      transition: background .15s, color .15s;
    }
    .icon-btn:hover:not(:disabled) { background: var(--surface-3); color: var(--text); }
    .icon-btn:disabled { opacity: .4; cursor: not-allowed; }
    .icon-btn.sm { width: 28px; height: 28px; border-radius: 7px; }
    .icon-btn.live { color: var(--live); }
    .icon-btn.live:hover:not(:disabled) { background: var(--live-soft); color: var(--live); }
    :focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
    .field {
      height: 38px; width: 100%; padding: 0 12px; border-radius: var(--radius-sm);
      border: 1px solid var(--border-strong); background: var(--surface-2);
      transition: border-color .15s, box-shadow .15s;
    }
    .field:focus { outline: none; border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
    .field::placeholder { color: var(--faint); }
    .label { display: block; font-size: 12px; font-weight: 600; color: var(--muted); margin-bottom: 6px; letter-spacing: .02em; }
    .stepper { display: flex; align-items: stretch; height: 38px; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); background: var(--surface-2); overflow: hidden; }
    .stepper:focus-within { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
    .stepper button { width: 34px; border: 0; background: transparent; color: var(--muted); cursor: pointer; font-size: 17px; }
    .stepper button:hover { background: var(--surface-3); color: var(--text); }
    .stepper input { width: 100%; min-width: 0; border: 0; background: transparent; text-align: center; font-weight: 650; font-variant-numeric: tabular-nums; }
    .stepper input:focus { outline: none; }
    .segmented { display: grid; grid-auto-flow: column; grid-auto-columns: 1fr; gap: 3px; padding: 3px; border-radius: 10px; background: var(--surface-3); }
    .segmented button { height: 30px; border: 0; border-radius: 7px; background: transparent; color: var(--muted); cursor: pointer; font-weight: 650; font-variant-numeric: tabular-nums; }
    .segmented button:hover { color: var(--text); }
    .segmented button[aria-pressed="true"] { background: var(--surface); color: var(--text); box-shadow: 0 1px 3px rgba(0,0,0,.25); }
    .switch { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 10px 0; cursor: pointer; }
    .switch input { appearance: none; width: 38px; height: 22px; border-radius: 99px; background: var(--border-strong); position: relative; cursor: pointer; transition: background .15s; flex: none; margin: 0; }
    .switch input::after { content: ""; position: absolute; top: 3px; left: 3px; width: 16px; height: 16px; border-radius: 50%; background: #fff; transition: transform .15s; }
    .switch input:checked { background: var(--accent); }
    .switch input:checked::after { transform: translateX(16px); }
    .switch small { display: block; color: var(--muted); font-size: 12px; }

    /* ---------- Top bar ---------- */
    .topbar {
      position: sticky; top: 0; z-index: 20;
      display: flex; align-items: center; gap: 12px; padding: 12px 24px;
      background: color-mix(in srgb, var(--bg) 82%, transparent);
      backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border);
    }
    .brand { display: flex; align-items: center; gap: 10px; font-weight: 700; font-size: 15px; letter-spacing: -.01em; margin-right: auto; }
    .brand img { width: 26px; height: 26px; border-radius: 7px; }
    .brand small { font-weight: 500; color: var(--faint); font-size: 11px; }
    .switcher-chip {
      display: flex; align-items: center; gap: 10px; height: 40px; padding: 0 10px 0 12px; max-width: 360px;
      border-radius: 11px; border: 1px solid var(--border-strong); background: var(--surface); cursor: pointer;
      transition: border-color .15s, background .15s;
    }
    .switcher-chip:hover { border-color: var(--accent); }
    .switcher-chip .chip-text { display: flex; flex-direction: column; align-items: flex-start; min-width: 0; line-height: 1.15; }
    .switcher-chip strong { font-size: 13px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 260px; }
    .switcher-chip span { font-size: 11px; color: var(--muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 260px; }
    .switcher-chip.empty { border-style: dashed; animation: nudge 2.4s ease-in-out infinite; }
    @keyframes nudge { 0%, 100% { box-shadow: 0 0 0 0 var(--accent-soft); } 50% { box-shadow: 0 0 0 6px var(--accent-soft); } }
    .dot { width: 9px; height: 9px; border-radius: 50%; background: var(--faint); flex: none; }
    .dot.online { background: var(--ok); box-shadow: 0 0 0 3px var(--ok-soft); }
    .dot.offline { background: var(--err); box-shadow: 0 0 0 3px var(--err-soft); }
    .dot.checking { background: var(--warn); animation: pulse 1s ease-in-out infinite; }
    @keyframes pulse { 50% { opacity: .35; } }

    /* ---------- Layout ---------- */
    main { max-width: 1240px; margin: 0 auto; padding: 22px 24px 120px; display: grid; grid-template-columns: minmax(0, 1fr) 340px; gap: 20px; align-items: start; }
    @media (max-width: 900px) { main { grid-template-columns: minmax(0, 1fr); } .air-card { position: static !important; } }
    @media (max-width: 560px) { .topbar { padding: 10px 14px; } main { padding: 16px 14px 120px; } .brand span, .brand small { display: none; } }
    .card { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); }
    .left-col { display: grid; gap: 20px; min-width: 0; }

    /* ---------- Service (Planning Center) ---------- */
    .svc-head-controls { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    .svc-head-controls .field { height: 32px; width: 150px; padding: 0 8px; }
    .svc-head-controls select.field { width: auto; max-width: 220px; }
    .svc-new { display: grid; gap: 10px; padding: 12px; margin-bottom: 12px; border: 1px solid var(--border); border-radius: 12px; background: var(--surface-2); }
    .svc-new[hidden] { display: none; }
    .svc-new-actions { display: flex; gap: 8px; justify-content: flex-end; flex-wrap: wrap; }
    .svc-plan { font-size: 12px; color: var(--muted); }
    /* Phones: title and plan on one line, the controls on their own lines below. */
    @media (max-width: 560px) {
      #serviceCard .card-head { flex-wrap: wrap; }
      #serviceCard .card-head .spacer { display: none; }
      #serviceCard .svc-plan { flex: 1; min-width: 0; }
      #serviceCard .svc-head-controls { width: 100%; }
      #serviceCard .svc-head-controls .field { flex: 1 1 140px; width: auto; max-width: none; }
    }
    .svc-note { color: var(--muted); font-size: 13px; padding: 4px 0; }
    .svc-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 8px; }
    .svc-row { border: 1px solid var(--border); border-radius: 12px; background: var(--surface-2); }
    .svc-row.skipped { opacity: .55; }
    .svc-line { display: grid; grid-template-columns: 22px 64px minmax(0, 1fr) auto; gap: 10px; align-items: center; padding: 8px; }
    .svc-line input[type=checkbox] { width: 16px; height: 16px; accent-color: var(--accent); }
    .svc-leader { font-weight: 650; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
    .svc-items, .svc-file { font-size: 12px; color: var(--muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .svc-file b { color: var(--text); font-weight: 600; }
    .svc-actions { display: flex; gap: 4px; flex-wrap: wrap; justify-content: flex-end; }
    .badge.warn { background: var(--warn-soft); color: var(--warn); }
    .badge.muted { background: var(--surface-3); color: var(--muted); }
    .svc-panel { border-top: 1px solid var(--border); padding: 10px 10px 12px; display: grid; gap: 10px; }
    .svc-choices { display: flex; flex-wrap: wrap; gap: 8px; }
    .svc-choice { display: flex; align-items: center; gap: 8px; padding: 4px 10px 4px 4px; border-radius: 10px; border: 1px solid var(--border-strong); background: var(--surface); cursor: pointer; text-align: left; max-width: 100%; }
    .svc-choice:hover { border-color: var(--accent); }
    .svc-choice .thumb { width: 48px; height: 27px; }
    .svc-choice span { font-size: 13px; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .svc-choice small { display: block; font-size: 11px; color: var(--muted); font-weight: 400; }
    .svc-create { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
    .svc-preview { min-height: 40px; border-radius: 8px; overflow: hidden; background-color: var(--checker-a);
      background-image: linear-gradient(45deg, var(--checker-b) 25%, transparent 25%, transparent 75%, var(--checker-b) 75%), linear-gradient(45deg, var(--checker-b) 25%, transparent 25%, transparent 75%, var(--checker-b) 75%);
      background-size: 10px 10px; background-position: 0 0, 5px 5px; }
    .svc-preview img { display: block; width: 100%; }
    .svc-foot { display: flex; align-items: center; gap: 12px; margin-top: 14px; padding-top: 14px; border-top: 1px solid var(--border); flex-wrap: wrap; }
    .svc-foot .grow { flex: 1; font-size: 12px; color: var(--muted); }
    @media (max-width: 560px) { .svc-line { grid-template-columns: 22px 48px minmax(0, 1fr); } .svc-actions { grid-column: 1 / -1; justify-content: flex-start; } .svc-create { grid-template-columns: 1fr; } }
    .card-head { display: flex; align-items: center; gap: 10px; padding: 16px 18px 0; }
    .card-head h2 { margin: 0; font-size: 15px; letter-spacing: -.01em; }
    .card-head .count { font-size: 12px; color: var(--muted); background: var(--surface-3); padding: 1px 8px; border-radius: 99px; }
    .card-head .spacer { flex: 1; }
    .card-body { padding: 16px 18px 18px; }

    /* ---------- Drop zone & queue ---------- */
    .dropzone {
      display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 10px; text-align: center;
      padding: 28px 18px; border: 1.5px dashed var(--border-strong); border-radius: 12px; background: var(--surface-2);
      transition: border-color .15s, background .15s;
    }
    .dropzone.compact { flex-direction: row; justify-content: space-between; padding: 12px 14px; text-align: left; }
    .dropzone.compact .dz-art, .dropzone.compact .dz-sub { display: none; }
    .dropzone .dz-art { width: 54px; height: 54px; border-radius: 14px; display: grid; place-items: center; background: var(--accent-soft); color: var(--accent); }
    .dropzone .dz-title { font-weight: 650; font-size: 15px; }
    .dropzone .dz-sub { color: var(--muted); font-size: 13px; }
    .dropzone .dz-actions { display: flex; gap: 8px; flex-wrap: wrap; justify-content: center; }
    .queue { list-style: none; margin: 14px 0 0; padding: 0; display: flex; flex-direction: column; gap: 8px; }
    .q-item {
      display: grid; grid-template-columns: 64px minmax(0, 1fr) auto auto; align-items: center; gap: 12px;
      padding: 8px 8px 8px 8px; border-radius: 12px; background: var(--surface-2); border: 1px solid var(--border);
      position: relative; overflow: hidden;
    }
    .q-item.fresh { animation: enter .22s ease-out; }
    @keyframes enter { from { opacity: 0; transform: translateY(4px); } }
    .q-item.failed { border-color: color-mix(in srgb, var(--err) 45%, var(--border)); }
    .thumb {
      width: 64px; height: 36px; border-radius: 6px; overflow: hidden; display: grid; place-items: center; color: var(--faint);
      background-color: var(--checker-a);
      background-image: linear-gradient(45deg, var(--checker-b) 25%, transparent 25%, transparent 75%, var(--checker-b) 75%), linear-gradient(45deg, var(--checker-b) 25%, transparent 25%, transparent 75%, var(--checker-b) 75%);
      background-size: 10px 10px; background-position: 0 0, 5px 5px;
    }
    .thumb img { width: 100%; height: 100%; object-fit: contain; }
    .thumb.loading { animation: pulse 1.2s ease-in-out infinite; }
    .q-main { min-width: 0; }
    .q-name { font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .q-meta { font-size: 12px; color: var(--muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .q-err { font-size: 12px; color: var(--err); margin-top: 2px; overflow-wrap: anywhere; }
    .q-side { display: flex; align-items: center; gap: 8px; }
    .slot-pill { font-size: 12px; font-weight: 650; padding: 3px 9px; border-radius: 99px; background: var(--surface-3); color: var(--muted); white-space: nowrap; font-variant-numeric: tabular-nums; }
    .badge { font-size: 11px; font-weight: 700; letter-spacing: .03em; text-transform: uppercase; padding: 3px 8px; border-radius: 99px; white-space: nowrap; }
    .badge.queued { background: var(--surface-3); color: var(--muted); }
    .badge.working { background: var(--accent-soft); color: var(--accent); }
    .badge.done { background: var(--ok-soft); color: var(--ok); }
    .badge.failed { background: var(--err-soft); color: var(--err); }
    .q-actions { display: flex; gap: 2px; }
    /* Phones: the name gets the full width (up to two lines); slot, status and buttons move below it. */
    @media (max-width: 560px) {
      .q-item { grid-template-columns: 64px minmax(0, 1fr) auto; grid-template-areas: "thumb main main" "thumb side actions"; row-gap: 6px; align-items: start; }
      .q-item > .thumb { grid-area: thumb; align-self: center; }
      .q-main { grid-area: main; }
      .q-side { grid-area: side; flex-wrap: wrap; }
      .q-actions { grid-area: actions; align-self: center; }
      .q-name { white-space: normal; overflow-wrap: anywhere; display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; line-clamp: 2; }
    }
    .q-progress { position: absolute; left: 0; bottom: 0; height: 2px; background: var(--accent); transition: width .3s; }
    .queue-foot { display: flex; align-items: flex-end; gap: 12px; margin-top: 16px; padding-top: 16px; border-top: 1px solid var(--border); flex-wrap: wrap; }
    .queue-foot .start { width: 140px; }
    .queue-foot .grow { flex: 1; }
    .queue-hint { font-size: 12px; color: var(--muted); margin-top: 8px; }

    /* ---------- Still slots ---------- */
    .slot-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(132px, 1fr)); gap: 10px; }
    .slot-tile {
      scroll-margin: 90px 0 70px;  /* clear of the top bar and the activity bar */
      position: relative; display: grid; gap: 6px; padding: 6px; min-width: 0; text-align: left; cursor: pointer; color: var(--text);
      border: 1px solid var(--border); border-radius: 10px; background: var(--surface-2); transition: border-color .15s, background .15s;
    }
    .slot-tile:hover { border-color: var(--border-strong); background: var(--surface-3); }
    .slot-tile[aria-pressed="true"] { border-color: var(--accent); background: var(--accent-soft); box-shadow: 0 0 0 1px var(--accent); }
    .slot-tile .thumb { width: 100%; height: auto; aspect-ratio: 16 / 9; }
    .slot-tile.empty .thumb { background: none; border: 1px dashed var(--border-strong); }
    .slot-cap { display: flex; gap: 6px; min-width: 0; font-size: 12px; }
    .slot-cap b { font-variant-numeric: tabular-nums; }
    .slot-cap span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .slot-tile.empty .slot-cap span { color: var(--muted); }
    .slot-live { position: absolute; top: 10px; left: 10px; padding: 2px 6px; border-radius: 5px; background: var(--live); color: #fff; font-size: 10px; font-weight: 700; letter-spacing: .04em; text-transform: uppercase; }

    /* ---------- Air card ---------- */
    .air-card { position: sticky; top: 86px; }
    .air-grid { display: grid; gap: 14px; }
    .now { padding: 12px 14px; border-radius: 12px; background: var(--surface-2); border: 1px solid var(--border); min-width: 0; transition: background .2s, border-color .2s; }
    .now.on { background: var(--live-soft); border-color: color-mix(in srgb, var(--live) 45%, transparent); }
    .now-label { font-size: 11px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: var(--muted); }
    .now.on .now-label { color: var(--live); }
    .now-name { margin-top: 2px; font-size: 16px; font-weight: 700; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .now-name.quiet { font-weight: 600; color: var(--muted); }
    .now-meta { font-size: 12px; color: var(--muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .now-others { margin-top: 6px; font-size: 12px; font-weight: 600; color: var(--live); overflow-wrap: anywhere; }
    .field-hint { margin-top: 6px; font-size: 12px; color: var(--muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; min-height: 17px; }
    .tally { display: flex; align-items: center; gap: 8px; font-size: 12px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: var(--muted); }
    .tally .dot.live { background: var(--live); box-shadow: 0 0 0 3px var(--live-soft); animation: pulse 1.4s ease-in-out infinite; }
    .tally.is-live { color: var(--live); }
    .air-buttons { display: grid; gap: 8px; }
    .air-buttons kbd { margin-left: 4px; padding: 1px 6px; border-radius: 5px; background: rgba(0, 0, 0, .22); font: 600 11px/1.5 inherit; font-family: inherit; }
    .hotkey-row { display: flex; gap: 8px; }
    .hotkey-row #hotkeySet { flex: 1; }
    .hotkey-row #hotkeySet.recording { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
    .transition-row { display: grid; grid-template-columns: minmax(0, 1fr) 104px; gap: 8px; align-items: center; }
    .fade-time { display: flex; align-items: center; height: 36px; padding: 0 10px; border: 1px solid var(--border-strong); border-radius: var(--radius-sm); background: var(--surface-2); transition: opacity .15s; }
    .fade-time:focus-within { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
    .fade-time input { width: 100%; min-width: 0; border: 0; background: transparent; text-align: right; font-weight: 650; font-variant-numeric: tabular-nums; }
    .fade-time input:focus { outline: none; }
    .fade-time span { color: var(--muted); margin-left: 4px; font-size: 13px; }
    .fade-time.off { opacity: .4; }
    .air-buttons .btn { height: 46px; font-size: 14px; }
    .slot-tools { display: flex; gap: 8px; }
    .slot-tools .btn { flex: 1; }
    .divider { height: 1px; background: var(--border); margin: 2px 0; }

    /* ---------- Popovers ---------- */
    .popover {
      position: fixed; z-index: 40; width: min(420px, calc(100vw - 24px)); max-height: min(640px, calc(100vh - 90px)); overflow: auto;
      background: var(--surface); border: 1px solid var(--border-strong); border-radius: var(--radius); box-shadow: var(--shadow);
      animation: pop .14s ease-out;
    }
    .popover[hidden] { display: none; }
    .popover.menu { width: 190px; padding: 6px; }
    .menu-item {
      display: flex; align-items: center; gap: 10px; width: 100%; height: 38px; padding: 0 10px; border: 0; border-radius: 8px;
      background: transparent; color: var(--text); text-align: left; cursor: pointer;
    }
    .menu-item:hover, .menu-item:focus-visible { background: var(--surface-3); }
    .menu-item span { flex: 1; }
    .menu-item .check { visibility: hidden; color: var(--accent); }
    .menu-item[aria-checked="true"] .check { visibility: visible; }
    @keyframes pop { from { opacity: 0; transform: translateY(-4px) scale(.98); } }
    .pop-section { padding: 14px 16px; }
    .pop-section + .pop-section { border-top: 1px solid var(--border); }
    .pop-title { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin: 0 0 10px; font-size: 12px; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: .06em; }
    .sw-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 4px; }
    .sw-row { display: flex; align-items: center; gap: 10px; padding: 8px 8px 8px 10px; border-radius: 10px; cursor: pointer; border: 1px solid transparent; }
    .sw-row:hover { background: var(--surface-2); }
    .sw-row.selected { background: var(--accent-soft); border-color: color-mix(in srgb, var(--accent) 35%, transparent); }
    .sw-row .sw-text { flex: 1; min-width: 0; line-height: 1.25; }
    .sw-row .sw-text strong { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .sw-row .sw-text span { font-size: 12px; color: var(--muted); }
    .sw-row input.field { height: 30px; }
    .empty-note { color: var(--muted); font-size: 13px; padding: 6px 2px; }
    .inline-form { display: grid; grid-template-columns: 1fr 1fr auto; gap: 8px; }
    .scan-row { display: flex; gap: 8px; }
    .scan-row .field { flex: 1; }
    .spin { animation: spin .9s linear infinite; }
    @keyframes spin { to { transform: rotate(360deg); } }
    .settings-path { display: flex; gap: 8px; }
    .settings-path .field { flex: 1; }
    .fine { font-size: 12px; color: var(--faint); overflow-wrap: anywhere; }
    .remote-urls { display: flex; flex-direction: column; gap: 4px; margin: 10px 0 0; }
    .remote-urls a { color: var(--accent); font-weight: 600; font-size: 13px; word-break: break-all; }
    /* Stays visible on phones, where the rest of the brand text is hidden. */
    .brand .remote-tag:not([hidden]) { display: inline-block; }
    .brand .remote-tag { font-size: 10px; font-weight: 700; letter-spacing: .05em; text-transform: uppercase; color: var(--accent); background: var(--accent-soft); padding: 2px 7px; border-radius: 99px; }

    /* ---------- File browser for paths on the app's computer (remote devices) ---------- */
    .path-dialog { width: min(560px, calc(100vw - 24px)); max-height: min(640px, calc(100vh - 40px)); padding: 0; color: var(--text);
      background: var(--surface); border: 1px solid var(--border-strong); border-radius: var(--radius); box-shadow: var(--shadow); }
    .path-dialog[open] { display: flex; flex-direction: column; }
    .path-dialog::backdrop { background: rgba(0, 0, 0, .5); }
    .path-dialog .pop-section { display: flex; flex-direction: column; gap: 10px; min-height: 0; }
    .path-roots { display: flex; flex-wrap: wrap; gap: 6px; }
    .path-current { display: flex; gap: 8px; }
    .path-current .field { flex: 1; }
    .path-list { list-style: none; margin: 0; padding: 0; overflow: auto; flex: 1; min-height: 160px; max-height: 360px; border: 1px solid var(--border); border-radius: 10px; }
    .path-list li { display: flex; align-items: center; gap: 8px; padding: 8px 10px; cursor: pointer; border-bottom: 1px solid var(--border); font-size: 14px; }
    .path-list li:last-child { border-bottom: 0; }
    .path-list li:hover, .path-list li:focus { background: var(--surface-2); outline: none; }
    .path-list li.picked { background: var(--accent-soft); }
    .path-list li span { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .path-actions { display: flex; justify-content: flex-end; gap: 8px; }

    /* ---------- Activity drawer ---------- */
    .activity { position: fixed; left: 0; right: 0; bottom: 0; z-index: 15; background: var(--surface); border-top: 1px solid var(--border); box-shadow: 0 -10px 30px rgba(0,0,0,.18); }
    .activity-bar { display: flex; align-items: center; gap: 10px; height: 44px; padding: 0 16px 0 24px; cursor: pointer; user-select: none; }
    .activity-bar .last { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--muted); font-size: 13px; }
    .activity-bar .last.error { color: var(--err); }
    .activity-bar .last.ok { color: var(--text); }
    .activity-bar .chev { transition: transform .2s; color: var(--muted); }
    .activity.open .activity-bar .chev { transform: rotate(180deg); }
    .activity-body { display: none; max-height: 40vh; overflow: auto; padding: 0 24px 16px; border-top: 1px solid var(--border); }
    .activity.open .activity-body { display: block; }
    .log-list { list-style: none; margin: 0; padding: 0; }
    .log-item { display: grid; grid-template-columns: 84px 18px minmax(0, 1fr); gap: 10px; padding: 9px 0; border-bottom: 1px solid var(--border); align-items: start; }
    .log-item time { white-space: nowrap; font-size: 12px; color: var(--faint); font-variant-numeric: tabular-nums; padding-top: 1px; }
    .log-item .icon { margin-top: 1px; }
    .log-item.ok .icon { color: var(--ok); }
    .log-item.error .icon { color: var(--err); }
    .log-item.info .icon { color: var(--accent); }
    .log-link { display: inline-flex; align-items: center; gap: 4px; margin-left: 6px; color: var(--accent); font-weight: 600; text-decoration: none; white-space: nowrap; }
    .log-link:hover { text-decoration: underline; }
    a.icon-btn { text-decoration: none; }
    .log-item details summary { cursor: pointer; color: var(--muted); font-size: 12px; margin-top: 2px; }
    .log-item pre { margin: 6px 0 0; padding: 10px; background: var(--surface-2); border: 1px solid var(--border); border-radius: 8px; font-size: 12px; white-space: pre-wrap; overflow-wrap: anywhere; max-height: 260px; overflow: auto; }
    .busy-bar { position: fixed; top: 0; left: 0; right: 0; height: 2px; z-index: 60; overflow: hidden; pointer-events: none; opacity: 0; transition: opacity .2s; }
    .busy-bar.on { opacity: 1; }
    .busy-bar::after { content: ""; position: absolute; inset: 0; width: 35%; background: var(--accent); animation: slide 1.1s ease-in-out infinite; }
    @keyframes slide { from { transform: translateX(-100%); } to { transform: translateX(300%); } }

    /* ---------- Drag overlay & toasts ---------- */
    .drop-overlay {
      position: fixed; inset: 12px; z-index: 80; border-radius: 20px; border: 2px dashed var(--accent);
      background: color-mix(in srgb, var(--bg) 78%, transparent); backdrop-filter: blur(6px); -webkit-backdrop-filter: blur(6px);
      display: none; align-items: center; justify-content: center; flex-direction: column; gap: 14px; pointer-events: none;
    }
    .drop-overlay.on { display: flex; }
    .drop-overlay .dz-art { width: 84px; height: 84px; border-radius: 22px; display: grid; place-items: center; background: var(--accent); color: #fff; animation: bob 1.2s ease-in-out infinite; }
    @keyframes bob { 50% { transform: translateY(-6px); } }
    .drop-overlay strong { font-size: 20px; }
    .toasts { position: fixed; right: 18px; top: 74px; z-index: 90; display: flex; flex-direction: column; gap: 8px; pointer-events: none; }
    .toast { pointer-events: auto; display: flex; align-items: flex-start; gap: 10px; max-width: 380px; padding: 11px 14px; border-radius: 12px; background: var(--surface); border: 1px solid var(--border-strong); box-shadow: var(--shadow); animation: pop .16s ease-out; font-size: 13px; }
    .toast.ok .icon { color: var(--ok); }
    .toast.error .icon { color: var(--err); }
    .toast.info .icon { color: var(--accent); }

    /* ---------- Control-room theme: high contrast, monospace, square ---------- */
    :root[data-theme="control"] {
      color-scheme: dark;
      --bg: #000000; --bg-glow: rgba(0, 255, 160, 0.06);
      --surface: #05080a; --surface-2: #0a1013; --surface-3: #101a1e;
      --border: #1f3a36; --border-strong: #2fe6b5;
      --text: #e6fff6; --muted: #8fb8ab; --faint: #5c8478;
      --accent: #2fe6b5; --accent-strong: #7dffd8; --accent-soft: rgba(47, 230, 181, 0.14); --on-accent: #00110c;
      --live: #ff2d2d; --live-soft: rgba(255, 45, 45, 0.22);
      --ok: #39ff88; --ok-soft: rgba(57, 255, 136, 0.16);
      --warn: #ffc400; --warn-soft: rgba(255, 196, 0, 0.16);
      --err: #ff4d4d; --err-soft: rgba(255, 77, 77, 0.16);
      --checker-a: #0a1013; --checker-b: #121d21;
      --shadow: 0 0 0 1px #2fe6b5, 0 18px 48px rgba(0, 0, 0, 0.8);
      --radius: 2px; --radius-sm: 2px;
    }
    :root[data-theme="control"] body {
      font-family: ui-monospace, "Cascadia Mono", "SF Mono", Consolas, "Liberation Mono", Menlo, monospace;
      font-size: 13px; letter-spacing: 0.01em;
      background:
        repeating-linear-gradient(0deg, rgba(47, 230, 181, 0.035) 0 1px, transparent 1px 3px),
        radial-gradient(1200px 600px at 10% -10%, var(--bg-glow), transparent 60%), var(--bg);
      background-attachment: fixed;
    }
    :root[data-theme="control"] .btn, :root[data-theme="control"] .badge, :root[data-theme="control"] .slot-pill,
    :root[data-theme="control"] h1, :root[data-theme="control"] h2, :root[data-theme="control"] h3,
    :root[data-theme="control"] label { text-transform: uppercase; letter-spacing: 0.08em; }
    :root[data-theme="control"] .card, :root[data-theme="control"] .q-item,
    :root[data-theme="control"] .btn, :root[data-theme="control"] input,
    :root[data-theme="control"] select, :root[data-theme="control"] .icon-btn { border-color: var(--border-strong); }
    :root[data-theme="control"] .dot, :root[data-theme="control"] .card-head .count { border-radius: 0; }
    :root[data-theme="control"] :focus-visible { outline: 2px solid var(--warn); outline-offset: 2px; }
    :root[data-theme="control"] .tally .dot.live { box-shadow: 0 0 12px var(--live); }
    @media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation: none !important; transition: none !important; } }
  </style>
</head>
<body>
  <svg width="0" height="0" style="position:absolute" aria-hidden="true">
    <symbol id="i-upload" viewBox="0 0 24 24"><path d="M12 15V3"/><path d="m7 8 5-5 5 5"/><path d="M5 21h14"/></symbol>
    <symbol id="i-download" viewBox="0 0 24 24"><path d="M12 3v12"/><path d="m7 10 5 5 5-5"/><path d="M5 21h14"/></symbol>
    <symbol id="i-trash" viewBox="0 0 24 24"><path d="M3 6h18"/><path d="M8 6V4h8v2"/><path d="M6 6l1 14h10l1-14"/></symbol>
    <symbol id="i-x" viewBox="0 0 24 24"><path d="M18 6 6 18M6 6l12 12"/></symbol>
    <symbol id="i-folder" viewBox="0 0 24 24"><path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></symbol>
    <symbol id="i-file" viewBox="0 0 24 24"><path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6"/></symbol>
    <symbol id="i-scan" viewBox="0 0 24 24"><circle cx="12" cy="12" r="2"/><path d="M16.2 7.8a6 6 0 0 1 0 8.4M7.8 16.2a6 6 0 0 1 0-8.4M19.1 4.9a10 10 0 0 1 0 14.2M4.9 19.1a10 10 0 0 1 0-14.2"/></symbol>
    <symbol id="i-plus" viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></symbol>
    <symbol id="i-pencil" viewBox="0 0 24 24"><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/></symbol>
    <symbol id="i-check" viewBox="0 0 24 24"><path d="m5 12 5 5 9-10"/></symbol>
    <symbol id="i-gear" viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></symbol>
    <symbol id="i-sun" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></symbol>
    <symbol id="i-moon" viewBox="0 0 24 24"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></symbol>
    <symbol id="i-terminal" viewBox="0 0 24 24"><path d="M4 17l6-6-6-6M12 19h8"/></symbol>
    <symbol id="i-chevron" viewBox="0 0 24 24"><path d="m6 9 6 6 6-6"/></symbol>
    <symbol id="i-chevron-up" viewBox="0 0 24 24"><path d="m6 15 6-6 6 6"/></symbol>
    <symbol id="i-air" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="m10 8 6 4-6 4z"/></symbol>
    <symbol id="i-stop" viewBox="0 0 24 24"><rect x="6" y="6" width="12" height="12" rx="2"/></symbol>
    <symbol id="i-ban" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="m5.6 5.6 12.8 12.8"/></symbol>
    <symbol id="i-pulse" viewBox="0 0 24 24"><path d="M3 12h4l3 8 4-16 3 8h4"/></symbol>
    <symbol id="i-image" viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-5-5L5 21"/></symbol>
    <symbol id="i-refresh" viewBox="0 0 24 24"><path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/></symbol>
    <symbol id="i-info" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/></symbol>
    <symbol id="i-alert" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v6M12 16h.01"/></symbol>
    <symbol id="i-switcher" viewBox="0 0 24 24"><rect x="2" y="6" width="20" height="12" rx="2"/><path d="M6 10h.01M10 10h.01M14 10h.01M6 14h12"/></symbol>
  </svg>

  <div class="busy-bar" id="busyBar"></div>

  <header class="topbar">
    <div class="brand"><img src="/favicon.png" alt="" /><span>ATEM Graphics</span><small title="Build: date and commit. A + means changes that were not committed.">__UI_BUILD__</small><span class="remote-tag" id="remoteTag" title="Controlling the app over the network" hidden>Remote</span></div>
    <button type="button" class="switcher-chip" id="switcherChip" aria-haspopup="dialog" aria-expanded="false">
      <span class="dot" id="chipDot"></span>
      <span class="chip-text"><strong id="chipName">Choose a switcher</strong><span id="chipSub">Scan or add one</span></span>
      <svg class="icon sm"><use href="#i-chevron"/></svg>
    </button>
    <button type="button" class="icon-btn" id="settingsButton" title="Settings" aria-haspopup="dialog" aria-expanded="false"><svg class="icon"><use href="#i-gear"/></svg></button>
    <button type="button" class="icon-btn" id="themeButton" title="Theme" aria-label="Theme" aria-haspopup="menu" aria-expanded="false"><svg class="icon"><use id="themeIcon" href="#i-moon"/></svg></button>
  </header>

  <main>
    <div class="left-col">
    <section class="card" aria-labelledby="serviceTitle" id="serviceCard">
      <div class="card-head">
        <h2 id="serviceTitle">Service</h2>
        <span class="svc-plan" id="servicePlan"></span>
        <span class="spacer"></span>
        <div class="svc-head-controls">
          <select class="field" id="serviceType" title="Planning Center service type" aria-label="Service type" hidden></select>
          <input type="date" class="field" id="serviceDate" title="Service date (empty: the next plan)" aria-label="Service date" />
          <button type="button" class="btn sm primary" id="serviceLoad"><svg class="icon sm"><use href="#i-refresh"/></svg>Load plan</button>
          <button type="button" class="btn sm" id="serviceCreate" title="Make a new lower third for the library" aria-expanded="false"><svg class="icon sm"><use href="#i-plus"/></svg>Create</button>
        </div>
      </div>
      <div class="card-body">
        <div class="svc-new" id="newL3" hidden>
          <div class="svc-create">
            <input class="field" id="newL3Line1" placeholder="Name, for example PASTOR DANA REYES" aria-label="Name line" spellcheck="false" />
            <input class="field" id="newL3Line2" placeholder="Second line (optional)" aria-label="Second line" />
          </div>
          <div class="svc-preview" id="newL3Preview"></div>
          <div class="svc-new-actions">
            <button type="button" class="btn sm ghost" id="newL3Cancel">Cancel</button>
            <button type="button" class="btn sm" id="newL3Save"><svg class="icon sm"><use href="#i-check"/></svg>Save to library</button>
            <button type="button" class="btn sm primary" id="newL3SaveAdd">Save and add to Graphics</button>
          </div>
        </div>
        <div id="serviceBody"><div class="svc-note">Load a plan from Planning Center to see who leads this week and which lower thirds are ready.</div></div>
        <div class="svc-foot" id="serviceFoot" hidden>
          <span class="grow" id="serviceSummary"></span>
          <button type="button" class="btn primary" id="serviceAdd"><svg class="icon sm"><use href="#i-plus"/></svg><span id="serviceAddLabel">Add to Graphics</span></button>
        </div>
      </div>
    </section>
    <section class="card" aria-labelledby="graphicsTitle">
      <div class="card-head">
        <h2 id="graphicsTitle">Graphics</h2>
        <span class="count tabnum" id="queueCount" hidden></span>
        <span class="spacer"></span>
        <button type="button" class="btn ghost sm" id="clearQueue" hidden><svg class="icon sm"><use href="#i-x"/></svg>Clear list</button>
      </div>
      <div class="card-body">
        <div class="dropzone" id="dropzone">
          <div class="dz-art"><svg class="icon lg"><use href="#i-upload"/></svg></div>
          <div>
            <div class="dz-title">Drop PSDs, images or folders</div>
            <div class="dz-sub">Anywhere in the window. PSD, PSB, PNG, JPG and TIFF are supported.</div>
          </div>
          <div class="dz-actions">
            <button type="button" class="btn sm" id="addFiles"><svg class="icon sm"><use href="#i-file"/></svg>Add files</button>
            <button type="button" class="btn sm" id="addFolder"><svg class="icon sm"><use href="#i-folder"/></svg>Add folder</button>
          </div>
        </div>

        <ul class="queue" id="queue" aria-live="polite"></ul>

        <div class="queue-foot" id="queueFoot" hidden>
          <div class="start">
            <label class="label" for="startSlot">First still slot</label>
            <div class="stepper">
              <button type="button" data-step="-1" data-target="startSlot" aria-label="Decrease">&minus;</button>
              <input id="startSlot" inputmode="numeric" value="1" />
              <button type="button" data-step="1" data-target="startSlot" aria-label="Increase">+</button>
            </div>
          </div>
          <div class="grow"></div>
          <button type="button" class="btn" id="exportButton" title="Save flattened PNGs without uploading"><svg class="icon sm"><use href="#i-image"/></svg>Export PNG</button>
          <button type="button" class="btn primary" id="uploadButton"><svg class="icon sm"><use href="#i-upload"/></svg><span id="uploadLabel">Upload</span></button>
        </div>
        <div class="queue-hint" id="queueHint" hidden></div>
      </div>
    </section>
    <section class="card" aria-labelledby="slotsTitle">
      <div class="card-head">
        <h2 id="slotsTitle">Still slots</h2>
        <span class="count tabnum" id="slotsCount" hidden></span>
      </div>
      <div class="card-body">
        <div class="svc-note" id="slotsNote"></div>
        <div class="slot-grid" id="slotGrid" role="group" aria-label="Still slots"></div>
        <div class="queue-hint" id="slotsHint" hidden></div>
      </div>
    </section>
    </div>

    <aside class="card air-card" aria-labelledby="airTitle">
      <div class="card-head">
        <h2 id="airTitle">Program</h2>
        <span class="spacer"></span>
        <span class="tally" id="tally"><span class="dot" id="tallyDot"></span><span id="tallyText">Off air</span></span>
      </div>
      <div class="card-body air-grid">
        <div class="now" id="nowBlock" aria-live="polite">
          <div class="now-label" id="nowLabel">On air</div>
          <div class="now-name quiet" id="nowName">No switcher selected</div>
          <div class="now-meta" id="nowMeta"></div>
          <div class="now-others" id="nowOthers" hidden></div>
        </div>
        <div>
          <label class="label" for="stillSlot">Still slot</label>
          <div class="stepper">
            <button type="button" data-step="-1" data-target="stillSlot" aria-label="Decrease">&minus;</button>
            <input id="stillSlot" inputmode="numeric" value="1" />
            <button type="button" data-step="1" data-target="stillSlot" aria-label="Increase">+</button>
          </div>
          <div class="field-hint" id="slotHint"></div>
        </div>
        <div>
          <span class="label">Media player</span>
          <div class="segmented" id="mediaPlayerSeg" role="group" aria-label="Media player"></div>
        </div>
        <div>
          <span class="label">Downstream keyer</span>
          <div class="segmented" id="dskSeg" role="group" aria-label="Downstream keyer"></div>
        </div>
        <div>
          <span class="label">Transition</span>
          <div class="transition-row">
            <div class="segmented" id="transitionSeg" role="group" aria-label="Transition">
              <button type="button" data-transition="cut" aria-pressed="true">Cut</button>
              <button type="button" data-transition="fade" aria-pressed="false">Fade</button>
            </div>
            <label class="fade-time off" id="fadeTime" title="Fade length in seconds (converted to frames for the switcher)">
              <input id="fadeSeconds" inputmode="decimal" value="1.0" aria-label="Fade length in seconds" disabled />
              <span>s</span>
            </label>
          </div>
        </div>
        <div class="air-buttons">
          <button type="button" class="btn primary" id="airButton"><svg class="icon sm"><use id="airIcon" href="#i-air"/></svg><span id="airLabel">Take to air</span><kbd id="airKey" hidden></kbd></button>
          <button type="button" class="btn" id="switchButton" disabled title="Replace the graphic that is on air with the selected slot"><svg class="icon sm"><use href="#i-refresh"/></svg><span id="switchLabel">Switch slot</span></button>
        </div>
        <div class="divider"></div>
        <div>
          <span class="label">Slot tools</span>
          <div class="slot-tools">
            <button type="button" class="btn sm" id="downloadButton" title="Save this still as a PNG"><svg class="icon sm"><use href="#i-download"/></svg>Download</button>
            <button type="button" class="btn sm" id="clearSlotButton" title="Empty this slot in the media pool, like Clear in ATEM Software Control"><svg class="icon sm"><use href="#i-ban"/></svg>Clear slot</button>
          </div>
        </div>
      </div>
    </aside>
  </main>

  <!-- Switcher popover -->
  <div class="popover" id="switcherMenu" role="dialog" aria-label="Switchers" hidden>
    <div class="pop-section">
      <div class="pop-title"><span>Saved switchers</span></div>
      <ul class="sw-list" id="savedList"></ul>
    </div>
    <div class="pop-section">
      <div class="pop-title"><span>Find on network</span></div>
      <div class="scan-row">
        <input class="field" id="scanSubnet" placeholder="Local network (auto)" title="Optional: subnets to scan, e.g. 192.168.10.0/24" />
        <button type="button" class="btn primary" id="scanButton"><svg class="icon sm" id="scanIcon"><use href="#i-scan"/></svg>Scan</button>
      </div>
      <ul class="sw-list" id="scanList" style="margin-top:10px"></ul>
    </div>
    <div class="pop-section">
      <div class="pop-title"><span>Add by address</span></div>
      <form class="inline-form" id="addForm" autocomplete="off">
        <input class="field" id="addName" placeholder="Name (optional)" maxlength="64" />
        <input class="field" id="addIp" placeholder="192.168.1.240" required />
        <button type="submit" class="btn"><svg class="icon sm"><use href="#i-plus"/></svg>Add</button>
      </form>
    </div>
  </div>

  <!-- Theme menu -->
  <div class="popover menu" id="themeMenu" role="menu" aria-label="Theme" hidden>
    <button type="button" class="menu-item" role="menuitemradio" data-theme-choice="dark"><svg class="icon sm"><use href="#i-moon"/></svg><span>Dark</span><svg class="icon sm check"><use href="#i-check"/></svg></button>
    <button type="button" class="menu-item" role="menuitemradio" data-theme-choice="light"><svg class="icon sm"><use href="#i-sun"/></svg><span>Light</span><svg class="icon sm check"><use href="#i-check"/></svg></button>
    <button type="button" class="menu-item" role="menuitemradio" data-theme-choice="control"><svg class="icon sm"><use href="#i-terminal"/></svg><span>Control room</span><svg class="icon sm check"><use href="#i-check"/></svg></button>
  </div>

  <!-- Settings popover -->
  <div class="popover" id="settingsMenu" role="dialog" aria-label="Settings" hidden>
    <div class="pop-section">
      <div class="pop-title"><span>Settings</span></div>
      <label class="switch"><span>Keep transparency<small>Upload graphics with their alpha channel as the key.</small></span><input type="checkbox" id="keepAlpha" checked /></label>
      <label class="switch"><span>Detailed logs<small>Include debug output in the activity log.</small></span><input type="checkbox" id="debugLogs" /></label>
    </div>
    <div class="pop-section">
      <span class="label">On/off air key</span>
      <div class="hotkey-row">
        <button type="button" class="btn" id="hotkeySet">Set a key</button>
        <button type="button" class="btn ghost" id="hotkeyClear" hidden>Clear</button>
      </div>
      <p class="fine" style="margin:8px 0 0">Does the same as the Take to air button while this window is in front. Ignored while you type in a field, unless it is a function key such as F9.</p>
    </div>
    <div class="pop-section">
      <label class="label" for="outputDir">Save PNGs to</label>
      <div class="settings-path">
        <input class="field" id="outputDir" placeholder="Next to each PSD" />
        <button type="button" class="btn" id="outputBrowse"><svg class="icon sm"><use href="#i-folder"/></svg></button>
      </div>
      <p class="fine" style="margin:8px 0 0">Used for exported and downloaded PNGs. Dropped files are exported to your Downloads folder when this is empty.</p>
      <p class="fine" style="margin:8px 0 0" id="configPath"></p>
    </div>
    <div class="pop-section">
      <div class="pop-title"><span>Lower thirds</span></div>
      <label class="label" for="libraryDir">Library folder</label>
      <div class="settings-path">
        <input class="field" id="libraryDir" placeholder="Folder of lower-third PSDs" />
        <button type="button" class="btn" id="libraryBrowse" title="Choose folder"><svg class="icon sm"><use href="#i-folder"/></svg></button>
      </div>
      <label class="label" for="fontPath" style="margin-top:10px">Font for new lower thirds</label>
      <div class="settings-path">
        <input class="field" id="fontPath" placeholder="AvenirLTStd-Book.otf" />
        <button type="button" class="btn" id="fontBrowse" title="Choose font file"><svg class="icon sm"><use href="#i-file"/></svg></button>
      </div>
      <label class="label" for="templatePath" style="margin-top:10px">Template</label>
      <div class="settings-path">
        <input class="field" id="templatePath" placeholder="A name lower third from the library (automatic)" />
        <button type="button" class="btn" id="templateBrowse" title="Choose template PSD"><svg class="icon sm"><use href="#i-file"/></svg></button>
      </div>
      <p class="fine" style="margin:8px 0 0">New lower thirds copy the template's bar, line, logo and text style, and are saved as PNGs in the library's "generated" folder. Add files opens the library.</p>
    </div>
    <div class="pop-section">
      <div class="pop-title"><span>Planning Center</span><span id="pcoStatus" class="badge muted">Not set up</span></div>
      <div id="pcoCredentials">
        <label class="label" for="pcoAppId">Application ID</label>
        <input class="field" id="pcoAppId" autocomplete="off" spellcheck="false" />
        <label class="label" for="pcoSecret" style="margin-top:10px">Secret</label>
        <input class="field" id="pcoSecret" type="password" autocomplete="off" spellcheck="false" />
        <button type="button" class="btn block" id="pcoSave" style="margin-top:10px">Save and test</button>
        <p class="fine" style="margin:8px 0 0">From a Personal Access Token at api.planningcenteronline.com. Stored only on this computer, readable by your user account alone.</p>
      </div>
      <div id="pcoConnected" hidden>
        <p class="fine" style="margin:0">Choose the service type next to <b>Load plan</b>.</p>
        <button type="button" class="btn ghost sm" id="pcoForget" style="margin-top:8px">Forget the ID and secret</button>
      </div>
      <label class="label" for="pcoLeaderColumn" style="margin-top:10px">Leader column</label>
      <input class="field" id="pcoLeaderColumn" placeholder="Leader" />
      <label class="label" for="pcoGroups" style="margin-top:10px">Groups to leave out</label>
      <input class="field" id="pcoGroups" placeholder="Choir, Praise Team" />
    </div>
    <div class="pop-section">
      <div class="pop-title"><span>Remote control</span><span id="remoteStatus" class="badge muted">Off</span></div>
      <div id="remoteLocal">
        <label class="switch"><span>Allow remote control<small>Phones, tablets and other computers on this network can open the app after logging in with the password.</small></span><input type="checkbox" id="remoteEnabled" /></label>
        <label class="label" for="remotePassword">Password</label>
        <div class="settings-path">
          <input class="field" id="remotePassword" type="password" autocomplete="new-password" placeholder="At least 8 characters" />
          <button type="button" class="btn" id="remotePasswordSave">Set</button>
        </div>
        <label class="label" for="remotePort" style="margin-top:10px">Port</label>
        <input class="field" id="remotePort" type="number" min="1024" max="65535" placeholder="8080" />
        <div class="remote-urls" id="remoteUrls"></div>
        <button type="button" class="btn ghost sm" id="remoteLogoutAll" style="margin-top:8px">Log out all remote devices</button>
        <p class="fine" style="margin:8px 0 0">Open one of the addresses above on the other device. Use this only on a network you trust: the connection is not encrypted. Setting a new password logs every device out.</p>
      </div>
      <div id="remoteClient" hidden>
        <p class="fine" style="margin:0 0 10px">You are controlling ATEM Graphics over the network. Folders and files in Settings are on the computer running the app; files you add from this device are copied to it.</p>
        <button type="button" class="btn block" id="remoteLogout">Log out</button>
      </div>
    </div>
    <div class="pop-section">
      <div class="pop-title"><span>Diagnostics</span></div>
      <p class="fine" style="margin:0 0 10px">Tests the selected switcher without changing anything on it, and saves a text report to the PNG folder (or Downloads). Attach it when reporting a problem with a switcher model.</p>
      <button type="button" class="btn block" id="diagnoseButton"><svg class="icon sm"><use href="#i-pulse"/></svg>Run diagnostics</button>
    </div>
  </div>

  <section class="activity" id="activity" aria-label="Activity">
    <div class="activity-bar" id="activityBar" role="button" tabindex="0" aria-expanded="false">
      <svg class="icon sm muted"><use href="#i-pulse"/></svg>
      <span class="last" id="activityLast">Ready.</span>
      <button type="button" class="btn ghost sm" id="clearLog" title="Clear activity">Clear</button>
      <svg class="icon sm chev"><use href="#i-chevron-up"/></svg>
    </div>
    <div class="activity-body"><ul class="log-list" id="logList"></ul></div>
  </section>

  <div class="drop-overlay" id="dropOverlay"><div class="dz-art"><svg class="icon lg"><use href="#i-download"/></svg></div><strong>Drop to add graphics</strong><span class="muted">Files and folders</span></div>
  <div class="toasts" id="toasts" aria-live="polite"></div>

  <dialog class="path-dialog" id="pathDialog" aria-labelledby="pathTitle">
    <div class="pop-section">
      <div class="pop-title"><span id="pathTitle">Choose a folder</span><span class="badge muted">On the app's computer</span></div>
      <div class="path-roots" id="pathRoots"></div>
      <div class="path-current">
        <button type="button" class="btn sm" id="pathUp" title="Parent folder"><svg class="icon sm"><use href="#i-chevron-up"/></svg></button>
        <input class="field" id="pathInput" spellcheck="false" aria-label="Folder" />
      </div>
      <ul class="path-list" id="pathList"></ul>
      <div class="path-actions">
        <button type="button" class="btn" id="pathCancel">Cancel</button>
        <button type="button" class="btn primary" id="pathChoose">Use this folder</button>
      </div>
    </div>
  </dialog>

  <input type="file" id="filePicker" multiple accept=".psd,.psb,.png,.jpg,.jpeg,.tif,.tiff,.bmp,.webp" hidden />
  <input type="file" id="folderPicker" webkitdirectory directory multiple hidden />

  <script>
    const API_HEADERS = { '__API_HEADER_NAME__': '__API_HEADER_VALUE__' };
    // True when this page was opened from another device through remote control.
    const REMOTE = __REMOTE__;
    const IMAGE_EXTENSIONS = ['psd', 'psb', 'png', 'jpg', 'jpeg', 'tif', 'tiff', 'bmp', 'webp'];
    const $ = id => document.getElementById(id);

    const state = {
      switchers: [],
      settings: {},
      ip: '',
      probe: {},          // ip -> 'checking' | 'online' | 'offline'
      models: {},         // ip -> model name from the last probe
      caps: {},           // ip -> { mediaPlayers, dsks } the switcher reported
      queue: [],
      scan: null,         // null | 'running' | { switchers, networks }
      busy: false,
      program: null,      // live Program state for state.ip, from /api/program-state
      log: [],
    };
    let nextId = 1;

    // ------------------------------------------------------------------ API
    // Every request goes through this one helper, so every request carries the app header.
    async function api(path, body, extraHeaders) {
      const isBinary = body instanceof Blob;
      const response = await fetch(path, {
        method: 'POST',
        headers: { ...API_HEADERS, ...(isBinary ? {} : { 'Content-Type': 'application/json' }), ...(extraHeaders || {}) },
        body: isBinary ? body : JSON.stringify(body || {}),
      });
      let data = {};
      try { data = await response.json(); } catch {}
      if (response.status === 401 && data.login) {
        // The session ended (app restarted, password changed, logged out): show the login page.
        location.reload();
      }
      if (!response.ok) {
        const error = new Error(data.error || `Request failed (${response.status})`);
        error.data = data;
        error.status = response.status;
        throw error;
      }
      return data;
    }

    // ------------------------------------------------------------- helpers
    function esc(text) {
      return String(text ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    }
    function icon(name, cls = 'sm') { return `<svg class="icon ${cls}"><use href="#i-${name}"/></svg>`; }
    function ext(name) { const m = /\.([^.\/\\]+)$/.exec(name || ''); return m ? m[1].toLowerCase() : ''; }
    function baseName(path) { return String(path || '').split(/[\/\\]/).pop(); }
    function parentName(path) { const parts = String(path || '').split(/[\/\\]/); return parts.length > 1 ? parts[parts.length - 2] : ''; }
    function fmtSize(bytes) {
      if (!bytes && bytes !== 0) return '';
      const units = ['B', 'KB', 'MB', 'GB'];
      let i = 0, n = bytes;
      while (n >= 1024 && i < units.length - 1) { n /= 1024; i++; }
      return `${n >= 10 || i === 0 ? Math.round(n) : n.toFixed(1)} ${units[i]}`;
    }
    function intValue(id, min = 1, max = (state.caps[state.ip] || {}).stillSlots || 9999) {
      const n = parseInt($(id).value, 10);
      return Number.isFinite(n) ? Math.min(Math.max(n, min), max) : min;
    }
    function currentSwitcher() { return state.switchers.find(s => s.ip === state.ip) || null; }

    function toast(text, kind = 'info') {
      const el = document.createElement('div');
      el.className = `toast ${kind}`;
      el.innerHTML = `${icon(kind === 'ok' ? 'check' : kind === 'error' ? 'alert' : 'info')}<div>${esc(text)}</div>`;
      $('toasts').appendChild(el);
      setTimeout(() => { el.style.opacity = '0'; el.style.transition = 'opacity .3s'; }, kind === 'error' ? 6000 : 3200);
      setTimeout(() => el.remove(), kind === 'error' ? 6400 : 3600);
    }

    function addLog(kind, text, logs, link) {
      state.log.unshift({ time: new Date(), kind, text, logs: logs && logs.length ? logs : null, link: link || null });
      state.log = state.log.slice(0, 200);
      renderLog();
    }

    function setBusy(on) {
      state.busy = on;
      $('busyBar').classList.toggle('on', on);
      renderControls();
    }

    // ------------------------------------------------------------ settings
    let saveTimer = null;
    let pendingSettings = {};
    function saveSettings(patch) {
      // Send only what changed: the server also stores settings of its own
      // (such as the last file-picker folder) that this copy may not have.
      Object.assign(state.settings, patch);
      Object.assign(pendingSettings, patch);
      clearTimeout(saveTimer);
      saveTimer = setTimeout(() => {
        const settings = pendingSettings;
        pendingSettings = {};
        api('/api/config', { update: { settings } }).catch(err => addLog('error', `Could not save settings: ${err.message}`));
      }, 400);
    }
    async function saveSwitchers() {
      try {
        const data = await api('/api/config', { update: { switchers: state.switchers } });
        state.switchers = data.switchers;
      } catch (err) {
        toast(`Could not save switchers: ${err.message}`, 'error');
      }
      renderSwitchers();
    }

    // ----------------------------------------------------------- switchers
    function selectSwitcher(ip, { probe = true } = {}) {
      if (ip !== state.ip) state.program = null;
      state.ip = ip;
      saveSettings({ lastIp: ip });
      renderProgram();
      pollProgram();
      renderSwitchers();
      renderControls();
      renderSegments();
      if (probe && ip) probeSwitcher(ip);
    }

    function rememberCaps(info) {
      if (!info || (!info.mediaPlayers && !info.dsks && !info.stillSlots)) return;
      state.caps[info.ip] = { mediaPlayers: info.mediaPlayers || null, dsks: info.dsks || null, stillSlots: info.stillSlots || null };
      if (info.ip === state.ip) renderSegments();
    }

    async function probeSwitcher(ip) {
      if (state.busy) return;
      state.probe[ip] = 'checking';
      renderSwitchers();
      try {
        const data = await api('/api/probe', { ip });
        state.probe[ip] = data.online ? 'online' : 'offline';
        rememberCaps({ ...data, ip });
        if (data.model) {
          state.models[ip] = data.model;
          const saved = state.switchers.find(s => s.ip === ip);
          if (saved && saved.model !== data.model) { saved.model = data.model; saveSwitchers(); }
        }
      } catch (err) {
        state.probe[ip] = 'offline';
      }
      renderSwitchers();
    }

    function saveSwitcher(ip, name, model) {
      const existing = state.switchers.find(s => s.ip === ip);
      if (existing) {
        if (name) existing.name = name;
        if (model) existing.model = model;
      } else {
        state.switchers.push({ ip, name: name || model || ip, model: model || state.models[ip] || '' });
      }
      saveSwitchers();
    }

    function removeSwitcher(ip) {
      state.switchers = state.switchers.filter(s => s.ip !== ip);
      saveSwitchers();
    }

    async function scanNetwork() {
      state.scan = 'running';
      renderScan();
      const subnets = $('scanSubnet').value.trim();
      try {
        const data = await api('/api/scan', { subnets });
        state.scan = data;
        for (const found of data.switchers) {
          state.probe[found.ip] = 'online';
          if (found.model) state.models[found.ip] = found.model;
          rememberCaps(found);
        }
        if (!subnets && data.networks.length) $('scanSubnet').placeholder = data.networks.join(', ');
        addLog(data.switchers.length ? 'ok' : 'info', `Scan of ${data.networks.join(', ')} found ${data.switchers.length} switcher${data.switchers.length === 1 ? '' : 's'}.`);
      } catch (err) {
        state.scan = { switchers: [], networks: [], error: err.message };
        addLog('error', `Scan failed: ${err.message}`);
      }
      renderScan();
      renderSwitchers();
    }

    // ------------------------------------------------------------- queue
    function addToQueue(entries) {
      const known = new Set(state.queue.map(q => q.path));
      let added = 0, skipped = 0;
      for (const entry of entries) {
        if (!IMAGE_EXTENSIONS.includes(ext(entry.name))) { skipped++; continue; }
        if (known.has(entry.path)) continue;
        known.add(entry.path);
        state.queue.push({ id: nextId++, status: 'queued', thumb: null, ...entry });
        added++;
      }
      if (added) {
        state.queue.forEach(q => { if (q.status !== 'working') { q.status = 'queued'; q.error = null; q.progress = 0; } });
        loadThumbnails();
      }
      if (skipped) toast(`Skipped ${skipped} unsupported file${skipped === 1 ? '' : 's'}.`, 'info');
      renderQueue();
      return added;
    }

    let thumbsRunning = false;
    async function loadThumbnails() {
      if (thumbsRunning) return;
      thumbsRunning = true;
      try {
        for (;;) {
          const item = state.queue.find(q => q.thumb === null);
          if (!item) break;
          item.thumb = 'loading';
          renderQueue();
          try {
            const data = await api('/api/thumbnail', { path: item.path });
            item.thumb = data.dataUrl;
            item.dims = data.width && data.height ? `${data.width}×${data.height}` : '';
          } catch {
            item.thumb = 'none';
          }
          renderQueue();
        }
      } finally {
        thumbsRunning = false;
      }
    }

    async function stageFiles(files, folderLabel) {
      const staged = [];
      const supported = files.filter(f => IMAGE_EXTENSIONS.includes(ext(f.name)));
      if (supported.length < files.length) toast(`Skipped ${files.length - supported.length} unsupported file${files.length - supported.length === 1 ? '' : 's'}.`);
      if (!supported.length) return staged;
      setBusy(true);
      try {
        for (const [i, file] of supported.entries()) {
          $('activityLast').textContent = `Reading ${file.name} (${i + 1}/${supported.length})…`;
          if (file.pywebviewFullPath) {
            staged.push({ path: file.pywebviewFullPath, name: file.name, size: file.size, folder: parentName(file.pywebviewFullPath) });
            continue;
          }
          try {
            const data = await api('/api/stage', file, { 'X-Filename': encodeURIComponent(file.name) });
            staged.push({ path: data.path, name: file.name, size: file.size, folder: folderLabel || '', staged: true });
          } catch (err) {
            addLog('error', `Could not read ${file.name}: ${err.message}`);
          }
        }
      } finally {
        setBusy(false);
        $('activityLast').textContent = state.log[0]?.text || 'Ready.';
      }
      return staged;
    }

    async function addFolderByPath(path) {
      try {
        const data = await api('/api/list-folder', { path });
        if (!data.files.length) { toast(`No supported images in ${baseName(path)}.`, 'info'); return; }
        const added = addToQueue(data.files.map(f => ({ ...f, folder: baseName(data.folder) })));
        addLog('info', `Added ${added} file${added === 1 ? '' : 's'} from ${data.folder}.`);
      } catch (err) {
        toast(err.message, 'error');
      }
    }

    function sortByName(list) { return list.sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true, sensitivity: 'base' })); }

    function readEntries(reader) {
      return new Promise((resolve, reject) => {
        const all = [];
        const next = () => reader.readEntries(batch => { if (!batch.length) resolve(all); else { all.push(...batch); next(); } }, reject);
        next();
      });
    }
    function entryFile(entry) { return new Promise((resolve, reject) => entry.file(resolve, reject)); }

    async function handleDrop(dataTransfer) {
      // Capture everything synchronously: DataTransfer is emptied once the event returns.
      const plainFiles = [...(dataTransfer.files || [])];
      const entries = [...(dataTransfer.items || [])].filter(i => i.kind === 'file').map(i => i.webkitGetAsEntry ? i.webkitGetAsEntry() : null);

      if (!entries.length || entries.some(e => !e)) {
        addToQueue(sortByName(await stageFiles(plainFiles)));
        return;
      }
      for (const [index, entry] of entries.entries()) {
        const nativePath = plainFiles[index]?.pywebviewFullPath;
        if (entry.isDirectory) {
          if (nativePath) { await addFolderByPath(nativePath); continue; }
          const children = (await readEntries(entry.createReader())).filter(c => c.isFile);
          const files = sortByName(await Promise.all(children.map(entryFile)));
          const staged = await stageFiles(files, entry.name);
          const added = addToQueue(staged);
          if (added) addLog('info', `Added ${added} file${added === 1 ? '' : 's'} from dropped folder ${entry.name}.`);
        } else if (entry.isFile) {
          const file = plainFiles[index] || await entryFile(entry);
          addToQueue(await stageFiles([file]));
        }
      }
    }

    async function pickFiles() {
      // On a remote device the files come from that device, through the browser.
      if (REMOTE) { $('filePicker').click(); return; }
      try {
        const data = await api('/api/browse-file', { kind: 'files' });
        if (data.paths && data.paths.length) {
          addToQueue(data.paths.map(p => ({ path: p, name: baseName(p), folder: parentName(p) })));
          return;
        }
        if (data.cancelled) return;
      } catch {}
      $('filePicker').click();
    }
    async function pickFolder() {
      if (REMOTE) { $('folderPicker').click(); return; }
      try {
        const data = await api('/api/browse-file', { kind: 'directory' });
        if (data.path) { await addFolderByPath(data.path); return; }
        if (data.cancelled) return;
      } catch {}
      $('folderPicker').click();
    }

    // ------------------------------------------------------------- actions
    function baseRequest(action) {
      return {
        action,
        ip: state.ip,
        keepAlpha: $('keepAlpha').checked,
        debug: $('debugLogs').checked,
        outputDir: $('outputDir').value.trim(),
        stillSlot: intValue('stillSlot'),
        mediaPlayer: state.settings.mediaPlayer || 1,
        dsk: state.settings.dsk || 1,
        transition: state.settings.transition === 'fade' ? 'fade' : 'cut',
        fadeMs: fadeMs(),
      };
    }

    // ----------------------------------------------------------- transition
    function fadeMs() {
      const seconds = parseFloat(String($('fadeSeconds').value).replace(',', '.'));
      return Math.round(Math.min(Math.max(Number.isFinite(seconds) ? seconds : 1, 0.1), 10) * 1000);
    }

    function renderTransition() {
      const fade = state.settings.transition === 'fade';
      $('transitionSeg').querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String((b.dataset.transition === 'fade') === fade)));
      $('fadeTime').classList.toggle('off', !fade);
      $('fadeSeconds').disabled = !fade;
      renderAir();
    }
    // One button for on and off, like the DSK's own on the switcher. The
    // server decides which by asking the switcher, so a label that is a moment
    // behind never makes it do the wrong thing twice.
    function renderAir() {
      const keyer = selectedKeyer(), on = !!(keyer && keyer.onAir);
      const fade = state.settings.transition === 'fade';
      const slot = intValue('stillSlot');
      $('airButton').classList.toggle('live', on);
      $('airButton').classList.toggle('primary', !on);
      $('airIcon').setAttribute('href', on ? '#i-stop' : '#i-air');
      $('airLabel').textContent = keyer && keyer.inTransition ? 'Fading…' : on ? (fade ? 'Fade off air' : 'Take off air') : (fade ? 'Fade to air' : 'Take to air');
      const canSwitch = on && !keyer.inTransition && !(keyer.slot === slot && keyer.mediaPlayer === (state.settings.mediaPlayer || 1));
      $('switchButton').disabled = !canSwitch;
      $('switchLabel').textContent = canSwitch ? `Switch to slot ${slot}` : 'Switch slot';
      const key = hotkeyLabel(state.settings.airHotkey);
      $('airKey').hidden = !key;
      $('airKey').textContent = key;
    }

    function requireSwitcher() {
      if (state.ip) return true;
      toast('Choose a switcher first.', 'error');
      openPopover('switcherMenu', $('switcherChip'));
      return false;
    }

    async function run(action, extra = {}, { quiet = false } = {}) {
      if (state.busy) return null;
      setBusy(true);
      try {
        const data = await api('/api/run', { ...baseRequest(action), ...extra });
        const message = data.result?.message || `Finished ${action}.`;
        const url = data.result?.downloadUrl;
        // On a remote device the files are saved on the app's computer; fetch them to this one too.
        const link = REMOTE && url ? { url, label: downloadLabel(data.result) } : null;
        addLog('ok', message, data.logs, link);
        if (!quiet) toast(message, 'ok');
        if (link) startDownload(url);
        return data;
      } catch (err) {
        addLog('error', err.message, err.data?.logs);
        toast(err.message, 'error');
        if (err.data?.result) return { ...err.data, failed: true };
        return null;
      } finally {
        setBusy(false);
      }
    }

    function downloadLabel(result) {
      const count = (result.items || []).filter(item => item.downloadUrl).length;
      if (result.reportPath) return 'Download report';
      return count > 1 ? `Download all ${count} (zip)` : 'Download PNG';
    }
    function startDownload(url) {
      const a = document.createElement('a');
      a.href = url;
      a.download = '';
      a.hidden = true;
      document.body.appendChild(a);
      a.click();
      a.remove();
    }

    async function runQueue(action) {
      if (!state.queue.length) return;
      if (action === 'upload' && !requireSwitcher()) return;
      const start = intValue('startSlot');
      const items = state.queue.map((q, i) => ({ path: q.path, slot: start + i, name: q.name, staged: !!q.staged }));
      state.queue.forEach(q => { q.status = 'queued'; q.error = null; q.progress = 0; });
      renderQueue();

      let polling = true;
      const poll = async () => {
        while (polling) {
          try {
            const job = await api('/api/progress');
            if (job.running && job.items) {
              job.items.forEach((p, i) => {
                const q = state.queue[i];
                if (!q || q.path !== p.path) return;
                q.status = p.status; q.error = p.error || null; q.progress = p.progress || 0;
              });
              renderQueue();
            }
          } catch {}
          await new Promise(r => setTimeout(r, 450));
        }
      };
      poll();
      const data = await run(action, { items });
      polling = false;

      const results = data?.result?.items || [];
      state.queue.forEach((q, i) => {
        const r = results[i];
        if (r && r.path === q.path) {
          q.status = r.status; q.error = r.error || null; q.slot = r.slot; q.pngPath = r.pngPath; q.downloadUrl = r.downloadUrl || null;
        } else if (q.status !== 'done') {
          q.status = 'failed'; q.error = q.error || 'Not processed';
        }
        q.progress = 0;
        q.uploaded = action === 'upload' && q.status === 'done';
      });
      renderQueue();
    }

    async function takeToAir(slot) {
      if (!requireSwitcher()) return;
      if (slot) { $('stillSlot').value = slot; saveSettings({ stillSlot: slot }); }
      return air('switch');
    }
    // Works during uploads too: it does not go through run() and its lock.
    let airBusy = false;
    async function air(mode) {
      if (airBusy || !requireSwitcher()) return;
      airBusy = true;
      const ip = state.ip;
      try {
        const data = await api('/api/air', {
          ip, mode, stillSlot: intValue('stillSlot'), mediaPlayer: state.settings.mediaPlayer || 1, dsk: state.settings.dsk || 1,
          transition: state.settings.transition === 'fade' ? 'fade' : 'cut', fadeMs: fadeMs(),
        });
        if (data.done) {
          addLog('ok', data.message);
          // Show it now rather than at the next poll.
          const keyer = ip === state.ip && selectedKeyer();
          if (keyer) { keyer.onAir = data.on; renderProgram(); }
        }
        toast(data.message, data.done ? 'ok' : 'info');
      } catch (err) {
        addLog('error', err.message);
        toast(err.message, 'error');
      } finally {
        airBusy = false;
      }
      pollProgram();
    }

    // ------------------------------------------------------------- hotkey
    // Stored as modifiers plus the physical key, e.g. "Ctrl+KeyG" or "F9".
    function hotkeyOf(event) {
      if (!event.code || /^(Control|Alt|Shift|Meta|OS)/.test(event.code)) return '';
      return [event.ctrlKey && 'Ctrl', event.altKey && 'Alt', event.shiftKey && 'Shift', event.metaKey && 'Meta', event.code].filter(Boolean).join('+');
    }
    function hotkeyLabel(hotkey) {
      return (hotkey || '').replace(/Key(?=[A-Z]$)|Digit(?=\d$)/, '').replace(/Numpad(?=.)/, 'Num ');
    }
    let recordingHotkey = false;
    function recordHotkey(on) {
      recordingHotkey = on;
      $('hotkeySet').classList.toggle('recording', on);
      renderHotkey();
    }
    function renderHotkey() {
      const label = hotkeyLabel(state.settings.airHotkey);
      $('hotkeySet').textContent = recordingHotkey ? 'Press a key… (Esc cancels)' : label || 'Set a key';
      $('hotkeyClear').hidden = !label;
      renderAir();
    }
    function onHotkeyDown(event) {
      const hotkey = hotkeyOf(event);
      if (recordingHotkey) {
        event.preventDefault();
        event.stopPropagation();
        if (event.code === 'Escape') { recordHotkey(false); return; }
        if (!hotkey) return;  // only a modifier so far
        if (/(^|\+)(Tab|Enter|NumpadEnter)$/.test(hotkey)) { toast('Tab and Enter are needed for moving around; choose another key.', 'info'); return; }
        saveSettings({ airHotkey: hotkey });
        recordHotkey(false);
        return;
      }
      if (!hotkey || hotkey !== state.settings.airHotkey) return;
      // Typing a name must not put anything on air; function keys type nothing.
      const typing = event.target.closest?.('input:not([type=checkbox]), textarea, select, [contenteditable]');
      if ((typing && !/^F\d+$/.test(event.code)) || event.isComposing || document.querySelector('dialog[open]')) return;
      event.preventDefault();
      event.stopPropagation();
      if (!event.repeat) air('toggle');
    }

    async function runDiagnostics() {
      if (!requireSwitcher()) return;
      closePopovers();
      toast('Running diagnostics (read-only)…', 'info');
      const data = await run('diagnose', {}, { quiet: true });
      if (data && !data.failed) {
        toast(`Report saved: ${data.result.reportPath}`, 'ok');
        $('activity').classList.add('open');
        $('activityBar').setAttribute('aria-expanded', 'true');
      }
    }

    // ------------------------------------------------------- live program
    // The server keeps one connection open to the selected switcher, so this
    // also shows changes made on the switcher itself or in ATEM Software Control.
    let programBusy = false;
    async function pollProgram() {
      if (!state.ip || programBusy || document.visibilityState === 'hidden') return;
      programBusy = true;
      const ip = state.ip;
      try {
        const data = await api('/api/program-state', { ip });
        if (ip === state.ip) state.program = data;
      } catch {
        if (ip === state.ip) state.program = { live: false, status: 'error' };
      } finally {
        programBusy = false;
      }
      if (ip === state.ip) {
        trackLink(ip, state.program.status);
        // The probe is refused when the switcher has no free session, so the
        // live connection also says how many players and keyers there are.
        const counts = state.program.counts, caps = state.caps[ip] || {};
        if (counts && ['mediaPlayers', 'dsks', 'stillSlots'].some(k => counts[k] && counts[k] !== caps[k])) {
          rememberCaps({ ip, ...caps, ...Object.fromEntries(Object.entries(counts).filter(([, n]) => n)) });
        }
      }
      renderProgram();
      loadPreviews();
    }
    setInterval(pollProgram, 1000);
    document.addEventListener('visibilitychange', pollProgram);

    // ------------------------------------------------- connection watch
    // The selected switcher's online dot follows the live connection above,
    // so a switcher that drops off the network (or comes back) shows within a
    // few seconds, with a note in the activity log.
    const CONNECTING_GRACE_MS = 8000;
    const link = { ip: '', connectingSince: 0 };
    function switcherLabel(ip) { const s = state.switchers.find(x => x.ip === ip); return s ? s.name : ip; }
    function trackLink(ip, status) {
      if (link.ip !== ip) Object.assign(link, { ip, connectingSince: 0 });
      const before = state.probe[ip];
      let now = before;
      if (status === 'live') { now = 'online'; link.connectingSince = 0; }
      else if (status === 'lost' || status === 'unresolved' || status === 'error') now = 'offline';
      else if (status === 'connecting') {
        link.connectingSince = link.connectingSince || Date.now();
        if (Date.now() - link.connectingSince > CONNECTING_GRACE_MS) now = 'offline';
      }
      if (now === before) return;
      state.probe[ip] = now;
      if (before === 'online' && now === 'offline') {
        addLog('error', `Lost the connection to ${switcherLabel(ip)}. Retrying…`);
        toast(`Lost the connection to ${switcherLabel(ip)}`, 'error');
      } else if (before === 'offline' && now === 'online') {
        addLog('ok', `${switcherLabel(ip)} is online.`);
        toast(`${switcherLabel(ip)} is online`, 'ok');
      }
      renderSwitchers();
    }

    // Saved switchers that are not selected: re-check them while the
    // switcher list is open, with one handshake packet each (no session).
    const OTHERS_EVERY_MS = 20000;
    let othersTimer = null;
    async function checkOtherSwitchers() {
      for (const s of state.switchers) {
        if ($('switcherMenu').hidden || document.visibilityState === 'hidden') return;
        if (s.ip === state.ip || state.busy) continue;
        try {
          const data = await api('/api/probe', { ip: s.ip, quick: true });
          if (state.probe[s.ip] !== 'checking') state.probe[s.ip] = data.online ? 'online' : 'offline';
        } catch {}
        renderSwitchers();
      }
    }
    function watchOtherSwitchers(open) {
      clearInterval(othersTimer);
      othersTimer = null;
      if (!open) return;
      checkOtherSwitchers();
      othersTimer = setInterval(checkOtherSwitchers, OTHERS_EVERY_MS);
    }

    function selectedKeyer() {
      const p = state.program;
      if (!p || !p.live || !p.dsks || !p.dsks.length) return null;
      return p.dsks.find(k => k.index === (state.settings.dsk || 1)) || p.dsks[0];
    }

    function describeSource(keyer) {
      if (keyer.slot) return { name: keyer.name || '(empty slot)', meta: `Slot ${keyer.slot} · Media player ${keyer.mediaPlayer}` };
      if (keyer.mediaPlayer) return { name: `Media player ${keyer.mediaPlayer}`, meta: 'Not showing a still' };
      return { name: keyer.fill || 'Unknown source', meta: 'Fill source' };
    }

    function renderProgram() {
      const p = state.program;
      const block = $('nowBlock');
      const name = $('nowName');
      const keyer = selectedKeyer();
      $('nowOthers').hidden = true;
      if (!state.ip || !keyer) {
        block.classList.remove('on');
        $('nowLabel').textContent = 'On air';
        name.classList.add('quiet');
        name.textContent = !state.ip ? 'No switcher selected'
          : p && p.status === 'lost' ? 'Connection lost — reconnecting…'
          : p && p.status === 'error' ? 'Live status unavailable'
          : 'Connecting…';
        $('nowMeta').textContent = '';
      } else {
        const source = describeSource(keyer);
        block.classList.toggle('on', keyer.onAir);
        $('nowLabel').textContent = `DSK ${keyer.index} · ${keyer.inTransition ? 'Fading…' : keyer.onAir ? 'On air' : 'Off air · ready'}`;
        name.classList.toggle('quiet', !keyer.onAir);
        name.textContent = source.name;
        name.title = source.name;
        $('nowMeta').textContent = source.meta;
        const others = p.dsks.filter(k => k.index !== keyer.index && k.onAir);
        if (others.length) {
          $('nowOthers').hidden = false;
          $('nowOthers').textContent = 'Also on air: ' + others.map(k => `DSK ${k.index} · ${describeSource(k).name}`).join(', ');
        }
      }
      renderTally();
      renderSlotHint();
    }

    function renderSlotHint() {
      const p = state.program;
      const slot = intValue('stillSlot');
      const still = p && p.live && p.stills ? p.stills[slot - 1] : null;
      $('slotHint').textContent = still ? (still.used ? `Slot ${slot}: ${still.name}` : `Slot ${slot} is empty`) : '';
      $('slotHint').title = $('slotHint').textContent;
      renderAir();
      renderSlots();
    }

    // ------------------------------------------------------- still slots
    // What is in each slot. Clicking one makes it the slot the Program panel
    // works with; nothing changes on the switcher.
    const slotPreviews = { byHash: {}, busy: false, next: 0, error: '', drawn: '' };
    function renderSlots() {
      const p = state.program;
      const stills = state.ip && p && p.live && p.stills ? p.stills : [];
      const onAir = new Set(stills.length ? p.dsks.filter(k => k.onAir && k.slot).map(k => k.slot) : []);
      $('slotsNote').hidden = !!stills.length;
      $('slotsNote').textContent = !state.ip ? 'Choose a switcher to see what is in its still slots.'
        : p && p.live ? 'This switcher reports no still slots.' : 'Waiting for the switcher…';
      $('slotsCount').hidden = !stills.length;
      $('slotsCount').textContent = `${stills.filter(s => s.used).length} of ${stills.length} in use`;
      $('slotsHint').hidden = !stills.length || !slotPreviews.error;
      $('slotsHint').textContent = slotPreviews.error ? `Some slotPreviews could not be loaded; trying again shortly. ${slotPreviews.error}` : '';

      // Polled every second: rebuild the tiles only when something changed.
      const drawn = JSON.stringify(stills.map(s => [s.slot, s.used, s.name, s.hash, s.hash in slotPreviews.byHash, onAir.has(s.slot)]));
      const grid = $('slotGrid');
      if (drawn !== slotPreviews.drawn) {
        slotPreviews.drawn = drawn;
        const focused = grid.contains(document.activeElement) ? document.activeElement.dataset.slot : null;
        grid.innerHTML = stills.map(s => {
          const url = s.hash && slotPreviews.byHash[s.hash];
          const name = s.used ? s.name || 'Untitled' : 'Empty';
          const label = `Slot ${s.slot}: ${name}${onAir.has(s.slot) ? ', on air' : ''}`;
          return `<button type="button" class="slot-tile ${s.used ? '' : 'empty'}" data-slot="${s.slot}" title="${esc(label)}" aria-label="${esc(label)}">
            <span class="thumb ${s.used && s.hash && !url ? 'loading' : ''}">${url ? `<img src="${url}" alt="" />` : s.used && !s.hash ? icon('image') : ''}</span>
            <span class="slot-cap"><b>${s.slot}</b><span>${esc(name)}</span></span>
            ${onAir.has(s.slot) ? '<span class="slot-live">On air</span>' : ''}
          </button>`;
        }).join('');
        if (focused) grid.querySelector(`[data-slot="${focused}"]`)?.focus();
      }
      const selected = String(intValue('stillSlot'));
      for (const tile of grid.children) tile.setAttribute('aria-pressed', String(tile.dataset.slot === selected));
    }
    // Arrow keys move the selection from anywhere on the page, so a slot can be
    // picked and taken to air (with the hotkey) without the mouse. Fields,
    // menus and dialogs keep their own arrow keys.
    function onSlotArrow(event) {
      const direction = { ArrowLeft: 'left', ArrowRight: 'right', ArrowUp: 'up', ArrowDown: 'down' }[event.key];
      if (!direction || event.defaultPrevented || event.ctrlKey || event.altKey || event.shiftKey || event.metaKey) return;
      if (event.target.closest?.('input:not([type=checkbox]), textarea, select, [contenteditable]')) return;
      if (document.querySelector('dialog[open], .popover:not([hidden])')) return;
      const tiles = [...$('slotGrid').children];
      if (!tiles.length) return;
      event.preventDefault();
      const columns = tiles.filter(tile => tile.offsetTop === tiles[0].offsetTop).length;
      const from = tiles.findIndex(tile => tile.dataset.slot === String(intValue('stillSlot')));
      const to = from < 0 ? 0 : from + { left: -1, right: 1, up: -columns, down: columns }[direction];
      if (!tiles[to]) return;
      const hadFocus = $('slotGrid').contains(document.activeElement);
      selectSlot(tiles[to].dataset.slot);
      if (hadFocus) tiles[to].focus({ preventScroll: true });
      tiles[to].scrollIntoView({ block: 'nearest' });
    }
    function selectSlot(slot) {
      $('stillSlot').value = slot;
      $('stillSlot').dispatchEvent(new Event('change'));
    }
    async function loadPreviews() {
      const p = state.program, ip = state.ip;
      if (slotPreviews.busy || state.busy || Date.now() < slotPreviews.next || !p || !p.live || p.ip !== ip) return;
      const slots = (p.stills || []).filter(s => s.used && s.hash && !(s.hash in slotPreviews.byHash)).map(s => ({ slot: s.slot, hash: s.hash }));
      if (!slots.length) { slotPreviews.error = ''; return; }
      slotPreviews.busy = true;
      try {
        const data = await api('/api/still-previews', { ip, slots });
        Object.assign(slotPreviews.byHash, data.previews);
        slotPreviews.error = data.error || '';
        slotPreviews.next = Date.now() + (data.error ? 3000 : 0);
      } catch (err) {
        slotPreviews.error = err.message;
        slotPreviews.next = Date.now() + 10000;
      } finally {
        slotPreviews.busy = false;
      }
      renderSlots();
    }

    let clearArmTimer = null;
    async function clearSlot() {
      if (!requireSwitcher()) return;
      const button = $('clearSlotButton');
      if (!button.classList.contains('danger-armed')) {
        button.classList.add('danger-armed');
        button.lastChild.textContent = `Clear slot ${intValue('stillSlot')}?`;
        clearTimeout(clearArmTimer);
        clearArmTimer = setTimeout(disarmClear, 3500);
        return;
      }
      disarmClear();
      await run('clear');
    }
    function disarmClear() {
      const button = $('clearSlotButton');
      button.classList.remove('danger-armed');
      button.lastChild.textContent = 'Clear slot';
    }

    // ------------------------------------------------------------ rendering
    function renderSwitchers() {
      const current = currentSwitcher();
      const chip = $('switcherChip');
      const probe = state.probe[state.ip];
      chip.classList.toggle('empty', !state.ip);
      $('chipDot').className = `dot ${probe || ''}`;
      if (!state.ip) {
        $('chipName').textContent = 'Choose a switcher';
        $('chipSub').textContent = state.switchers.length ? `${state.switchers.length} saved` : 'Scan or add one';
      } else {
        $('chipName').textContent = current ? current.name : state.ip;
        const model = current?.model || state.models[state.ip] || '';
        const status = probe === 'online' ? 'Online' : probe === 'offline' ? 'Not responding' : probe === 'checking' ? 'Checking…' : '';
        $('chipSub').textContent = [current ? state.ip : 'Not saved', model, status].filter(Boolean).join(' · ');
      }

      const list = $('savedList');
      if (!state.switchers.length) {
        list.innerHTML = `<li class="empty-note">No saved switchers yet. Scan your network or add one by address.</li>`;
      } else {
        list.innerHTML = state.switchers.map(s => `
          <li class="sw-row ${s.ip === state.ip ? 'selected' : ''}" data-ip="${esc(s.ip)}" data-act="select">
            <span class="dot ${state.probe[s.ip] || ''}"></span>
            <span class="sw-text"><strong>${esc(s.name)}</strong><span>${esc(s.ip)}${s.model ? ' · ' + esc(s.model) : ''}</span></span>
            <button type="button" class="icon-btn sm" data-act="probe" title="Check connection">${icon('refresh')}</button>
            <button type="button" class="icon-btn sm" data-act="rename" title="Rename">${icon('pencil')}</button>
            <button type="button" class="icon-btn sm" data-act="delete" title="Forget">${icon('trash')}</button>
          </li>`).join('');
      }
      if (state.ip && !current) {
        list.insertAdjacentHTML('afterbegin', `
          <li class="sw-row selected" data-ip="${esc(state.ip)}">
            <span class="dot ${state.probe[state.ip] || ''}"></span>
            <span class="sw-text"><strong>${esc(state.ip)}</strong><span>In use, not saved</span></span>
            <button type="button" class="btn sm" data-act="save">${icon('plus')}Save</button>
          </li>`);
      }
      renderScan();
    }

    function renderScan() {
      const list = $('scanList');
      const button = $('scanButton');
      const running = state.scan === 'running';
      button.disabled = running;
      $('scanIcon').classList.toggle('spin', running);
      button.lastChild.textContent = running ? 'Scanning…' : 'Scan';
      if (!state.scan || running) {
        list.innerHTML = running ? `<li class="empty-note">Looking for ATEM switchers on port 9910…</li>` : '';
        return;
      }
      if (state.scan.error) { list.innerHTML = `<li class="empty-note" style="color:var(--err)">${esc(state.scan.error)}</li>`; return; }
      if (!state.scan.switchers.length) {
        list.innerHTML = `<li class="empty-note">No switchers answered on ${esc(state.scan.networks.join(', '))}. Check the network, or enter the subnet the switcher is on.</li>`;
        return;
      }
      list.innerHTML = state.scan.switchers.map(found => {
        const saved = state.switchers.find(s => s.ip === found.ip);
        return `
          <li class="sw-row ${found.ip === state.ip ? 'selected' : ''}" data-ip="${esc(found.ip)}" data-model="${esc(found.model || '')}" data-act="select">
            <span class="dot online"></span>
            <span class="sw-text"><strong>${esc(found.model || 'ATEM switcher')}</strong><span>${esc(found.ip)}${saved ? ' · saved as ' + esc(saved.name) : ''}</span></span>
            ${saved ? `<span class="badge done">${icon('check')}</span>` : `<button type="button" class="btn sm" data-act="save">${icon('plus')}Save</button>`}
          </li>`;
      }).join('');
    }

    // Progress updates rebuild the list. Remember when each row first appeared so a rebuild
    // resumes its entrance fade mid-way instead of restarting it (or replaying it later).
    const rowBorn = new Map();
    const ENTER_MS = 220;
    function renderQueue() {
      const list = $('queue');
      const start = intValue('startSlot');
      const n = state.queue.length;
      $('queueCount').hidden = !n;
      $('queueCount').textContent = n;
      $('clearQueue').hidden = !n;
      $('queueFoot').hidden = !n;
      $('dropzone').classList.toggle('compact', n > 0);
      $('uploadLabel').textContent = n ? `Upload ${n} to slot${n > 1 ? 's' : ''} ${n > 1 ? `${start}–${start + n - 1}` : start}` : 'Upload';

      const labels = { queued: 'Ready', working: 'Working', done: 'Done', failed: 'Failed', converting: 'Converting', uploading: 'Uploading' };
      list.innerHTML = state.queue.map((q, i) => {
        const slot = start + i;
        const working = q.status === 'converting' || q.status === 'uploading' || q.status === 'working';
        const badgeClass = working ? 'working' : q.status;
        const badgeText = q.status === 'done' ? (q.uploaded ? 'On switcher' : 'Exported') : labels[q.status] || q.status;
        let thumb = icon('image', '');
        if (q.thumb === 'loading') thumb = '';
        else if (q.thumb && q.thumb !== 'none') thumb = `<img src="${q.thumb}" alt="" />`;
        const meta = [ext(q.name).toUpperCase(), q.dims, fmtSize(q.size), q.folder].filter(Boolean).join(' · ');
        if (!rowBorn.has(q.id)) rowBorn.set(q.id, performance.now());
        const age = performance.now() - rowBorn.get(q.id);
        const fresh = age < ENTER_MS;
        return `
          <li class="q-item ${q.status === 'failed' ? 'failed' : ''} ${fresh ? 'fresh' : ''}" data-id="${q.id}" ${fresh ? `style="animation-delay:-${Math.round(age)}ms"` : ''}>
            <div class="thumb ${q.thumb === 'loading' ? 'loading' : ''}">${thumb}</div>
            <div class="q-main">
              <div class="q-name" title="${esc(q.path)}">${esc(q.name)}</div>
              <div class="q-meta">${esc(meta)}</div>
              ${q.error ? `<div class="q-err">${esc(q.error)}</div>` : ''}
            </div>
            <div class="q-side">
              <span class="slot-pill">Slot ${slot}</span>
              ${q.status === 'queued' ? '' : `<span class="badge ${badgeClass}">${esc(badgeText)}${working && q.progress ? ' ' + Math.round(q.progress) + '%' : ''}</span>`}
            </div>
            <div class="q-actions">
              ${REMOTE && q.downloadUrl && q.status === 'done' ? `<a class="icon-btn sm" href="${esc(q.downloadUrl)}" download title="Download the PNG to this device">${icon('download')}</a>` : ''}
              ${q.uploaded ? `<button type="button" class="icon-btn sm live" data-act="air" title="Take slot ${slot} to air" ${state.busy ? 'disabled' : ''}>${icon('air')}</button>` : ''}
              <button type="button" class="icon-btn sm" data-act="remove" title="Remove from list" ${state.busy ? 'disabled' : ''}>${icon('x')}</button>
            </div>
            ${working ? `<div class="q-progress" style="width:${Math.max(4, q.progress || 0)}%"></div>` : ''}
          </li>`;
      }).join('');

      const hint = $('queueHint');
      const staged = state.queue.some(q => q.staged);
      hint.hidden = !n;
      hint.textContent = n > 1 ? 'Files go into consecutive slots in list order.' : '';
      if (REMOTE) hint.textContent += (hint.textContent ? ' ' : '') + 'Exported PNGs download to this device.';
      else if (staged && !$('outputDir').value.trim()) hint.textContent += (hint.textContent ? ' ' : '') + 'Exports of dropped files go to your Downloads folder.';
      renderControls();
    }

    function renderControls() {
      const noIp = !state.ip;
      $('uploadButton').disabled = state.busy || !state.queue.length;
      $('exportButton').disabled = state.busy || !state.queue.length;
      $('clearQueue').disabled = state.busy;
      ['downloadButton', 'clearSlotButton'].forEach(id => $(id).disabled = state.busy);
      $('uploadButton').title = noIp ? 'Choose a switcher first' : '';
      document.querySelectorAll('.q-actions button').forEach(b => b.disabled = state.busy);
    }

    function renderSegments() {
      // Offer only the media players and keyers the selected switcher reports
      // (an ATEM Mini has one of each); all four when that is not known yet.
      const caps = state.caps[state.ip] || {};
      for (const [id, key, capKey] of [['mediaPlayerSeg', 'mediaPlayer', 'mediaPlayers'], ['dskSeg', 'dsk', 'dsks']]) {
        const count = caps[capKey] || 4;
        let value = state.settings[key] || 1;
        if (value > count) { value = count; saveSettings({ [key]: value }); }
        $(id).innerHTML = Array.from({ length: count }, (_, i) => i + 1)
          .map(n => `<button type="button" data-key="${key}" data-value="${n}" aria-pressed="${n === value}">${n}</button>`).join('');
        $(id).title = caps[capKey] ? `This switcher has ${count}` : '';
      }
      renderProgram();
    }

    function renderTally() {
      const keyer = selectedKeyer();
      const live = !!(keyer && keyer.onAir);
      $('tally').classList.toggle('is-live', !!live);
      $('tallyDot').className = `dot ${live ? 'live' : ''}`;
      $('tallyText').textContent = !keyer ? '' : live ? 'On air' : 'Off air';
      $('tallyDot').hidden = !keyer;
    }

    function renderLog() {
      const last = state.log[0];
      const lastEl = $('activityLast');
      lastEl.textContent = last ? last.text : 'Ready.';
      lastEl.className = `last ${last ? last.kind : ''}`;
      $('logList').innerHTML = state.log.map(entry => `
        <li class="log-item ${entry.kind}">
          <time>${entry.time.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}</time>
          ${icon(entry.kind === 'ok' ? 'check' : entry.kind === 'error' ? 'alert' : 'info')}
          <div>${esc(entry.text)}${entry.link ? ` <a class="log-link" href="${esc(entry.link.url)}" download>${icon('download')}${esc(entry.link.label)}</a>` : ''}${entry.logs ? `<details><summary>Details (${entry.logs.length} lines)</summary><pre>${esc(entry.logs.join('\n'))}</pre></details>` : ''}</div>
        </li>`).join('') || `<li class="empty-note" style="padding:12px 0">Nothing yet.</li>`;
    }

    // ------------------------------------------------------------ popovers
    function openPopover(id, anchor) {
      const pop = $(id);
      closePopovers(id);
      pop.hidden = false;
      anchor.setAttribute('aria-expanded', 'true');
      const rect = anchor.getBoundingClientRect();
      const width = pop.offsetWidth;
      pop.style.top = `${rect.bottom + 8}px`;
      pop.style.left = `${Math.max(12, Math.min(rect.right - width, window.innerWidth - width - 12))}px`;
      if (id === 'switcherMenu') watchOtherSwitchers(true);
    }
    function closePopovers(except) {
      for (const [pop, anchor] of [['switcherMenu', 'switcherChip'], ['settingsMenu', 'settingsButton'], ['themeMenu', 'themeButton']]) {
        if (pop === except) continue;
        if (pop === 'switcherMenu' && !$(pop).hidden) watchOtherSwitchers(false);
        $(pop).hidden = true;
        $(anchor).setAttribute('aria-expanded', 'false');
      }
    }
    function togglePopover(id, anchor) {
      if ($(id).hidden) openPopover(id, anchor); else closePopovers();
    }

    // -------------------------------------------------------------- events
    $('switcherChip').addEventListener('click', () => togglePopover('switcherMenu', $('switcherChip')));
    $('settingsButton').addEventListener('click', () => togglePopover('settingsMenu', $('settingsButton')));
    document.addEventListener('mousedown', event => {
      if (event.target.closest('.popover, .path-dialog, #switcherChip, #settingsButton, #themeButton')) return;
      closePopovers();
    });
    document.addEventListener('keydown', event => { if (event.key === 'Escape') closePopovers(); });
    window.addEventListener('resize', () => closePopovers());

    function setTheme(theme, save = true) {
      document.documentElement.dataset.theme = theme;
      $('themeIcon').setAttribute('href', { dark: '#i-moon', light: '#i-sun', control: '#i-terminal' }[theme]);
      for (const item of $('themeMenu').children) item.setAttribute('aria-checked', String(item.dataset.themeChoice === theme));
      if (save) {
        try { localStorage.setItem('atem-cg-theme', theme); } catch {}
        saveSettings({ theme });  // the desktop window doesn't keep localStorage, so keep it in the config too
      }
    }
    // Dark unless a theme was chosen before (whatever the system's light/dark setting).
    setTheme(document.documentElement.dataset.theme || 'dark', false);
    const THEMES = ['dark', 'light', 'control'];
    $('themeButton').addEventListener('click', () => {
      togglePopover('themeMenu', $('themeButton'));
      if (!$('themeMenu').hidden) $('themeMenu').querySelector('[aria-checked="true"]')?.focus();
    });
    $('themeMenu').addEventListener('click', event => {
      const item = event.target.closest('[data-theme-choice]');
      if (!item) return;
      setTheme(item.dataset.themeChoice);
      closePopovers();
      $('themeButton').focus();
    });
    $('themeMenu').addEventListener('keydown', event => {
      const step = { ArrowDown: 1, ArrowUp: -1 }[event.key];
      if (event.key === 'Escape') $('themeButton').focus();
      if (!step) return;
      event.preventDefault();
      const items = [...$('themeMenu').children];
      items[(items.indexOf(document.activeElement) + step + items.length) % items.length].focus();
    });

    function handleSwitcherList(event) {
      const row = event.target.closest('.sw-row');
      if (!row || !row.dataset.ip) return;
      const ip = row.dataset.ip;
      const act = event.target.closest('[data-act]')?.dataset.act;
      if (act === 'delete') { removeSwitcher(ip); return; }
      if (act === 'probe') { probeSwitcher(ip); return; }
      if (act === 'save') { saveSwitcher(ip, '', row.dataset.model || state.models[ip]); return; }
      if (act === 'rename') {
        const saved = state.switchers.find(s => s.ip === ip);
        const text = row.querySelector('.sw-text');
        text.innerHTML = `<input class="field" value="${esc(saved.name)}" maxlength="64" aria-label="Switcher name" />`;
        const input = text.querySelector('input');
        input.focus(); input.select();
        let done = false;
        const commit = keep => {
          if (done) return; done = true;
          if (keep && input.value.trim()) saved.name = input.value.trim();
          saveSwitchers();
        };
        input.addEventListener('keydown', e => { if (e.key === 'Enter') commit(true); if (e.key === 'Escape') { e.stopPropagation(); commit(false); } });
        input.addEventListener('blur', () => commit(true));
        input.addEventListener('click', e => e.stopPropagation());
        return;
      }
      if (event.target.closest('input')) return;
      if (row.dataset.model) state.models[ip] = row.dataset.model;
      selectSwitcher(ip);
      closePopovers();
    }
    $('savedList').addEventListener('click', handleSwitcherList);
    $('scanList').addEventListener('click', handleSwitcherList);
    $('scanButton').addEventListener('click', scanNetwork);
    $('scanSubnet').addEventListener('keydown', e => { if (e.key === 'Enter') scanNetwork(); });
    $('addForm').addEventListener('submit', event => {
      event.preventDefault();
      const ip = $('addIp').value.trim();
      if (!ip) return;
      saveSwitcher(ip, $('addName').value.trim(), '');
      $('addIp').value = ''; $('addName').value = '';
      selectSwitcher(ip);
    });

    $('addFiles').addEventListener('click', pickFiles);
    $('addFolder').addEventListener('click', pickFolder);
    $('filePicker').addEventListener('change', async () => {
      const files = [...$('filePicker').files];
      $('filePicker').value = '';
      addToQueue(sortByName(await stageFiles(files)));
    });
    $('folderPicker').addEventListener('change', async () => {
      // Top-level files only (folder/file), matching how dropped and picked folders behave.
      const files = [...$('folderPicker').files].filter(f => (f.webkitRelativePath || f.name).split('/').length <= 2);
      const folder = (files[0]?.webkitRelativePath || '').split('/')[0];
      $('folderPicker').value = '';
      addToQueue(sortByName(await stageFiles(files, folder)));
    });
    $('clearQueue').addEventListener('click', () => { state.queue = []; renderQueue(); });
    $('queue').addEventListener('click', event => {
      const button = event.target.closest('[data-act]');
      if (!button) return;
      const index = state.queue.findIndex(q => String(q.id) === button.closest('.q-item').dataset.id);
      if (index < 0) return;
      if (button.dataset.act === 'remove') { state.queue.splice(index, 1); renderQueue(); }
      if (button.dataset.act === 'air') takeToAir(intValue('startSlot') + index);
    });
    $('uploadButton').addEventListener('click', () => runQueue('upload'));
    $('exportButton').addEventListener('click', () => runQueue('convert'));

    document.querySelectorAll('[data-step]').forEach(button => button.addEventListener('click', () => {
      const id = button.dataset.target;
      $(id).value = intValue(id) + Number(button.dataset.step);
      $(id).value = intValue(id);
      $(id).dispatchEvent(new Event('change'));
    }));
    $('startSlot').addEventListener('input', renderQueue);
    $('startSlot').addEventListener('change', () => { $('startSlot').value = intValue('startSlot'); saveSettings({ startSlot: intValue('startSlot') }); renderQueue(); });
    $('stillSlot').addEventListener('change', () => { $('stillSlot').value = intValue('stillSlot'); saveSettings({ stillSlot: intValue('stillSlot') }); disarmClear(); renderSlotHint(); });
    $('stillSlot').addEventListener('input', renderSlotHint);
    $('slotGrid').addEventListener('click', event => {
      const tile = event.target.closest('[data-slot]');
      if (tile) selectSlot(tile.dataset.slot);
    });
    document.addEventListener('keydown', onSlotArrow);
    $('diagnoseButton').addEventListener('click', runDiagnostics);
    $('transitionSeg').addEventListener('click', event => {
      const button = event.target.closest('button');
      if (!button) return;
      saveSettings({ transition: button.dataset.transition });
      renderTransition();
    });
    $('fadeSeconds').addEventListener('change', () => {
      const ms = fadeMs();
      $('fadeSeconds').value = (ms / 1000).toFixed(ms % 100 ? 2 : 1);
      saveSettings({ fadeMs: ms });
    });
    for (const id of ['mediaPlayerSeg', 'dskSeg']) {
      $(id).addEventListener('click', event => {
        const button = event.target.closest('button');
        if (!button) return;
        saveSettings({ [button.dataset.key]: Number(button.dataset.value) });
        renderSegments();
        renderProgram();
      });
    }
    $('airButton').addEventListener('click', () => air('toggle'));
    $('switchButton').addEventListener('click', () => air('switch'));
    document.addEventListener('keydown', onHotkeyDown, true);
    // A focused button is clicked when Space comes up; the hotkey already acted.
    document.addEventListener('keyup', event => {
      if (event.code === 'Space' && event.target.closest?.('button') && hotkeyOf(event) === state.settings.airHotkey) event.preventDefault();
    }, true);
    $('hotkeySet').addEventListener('click', () => recordHotkey(!recordingHotkey));
    $('hotkeySet').addEventListener('blur', () => { if (recordingHotkey) recordHotkey(false); });
    $('hotkeyClear').addEventListener('click', () => { saveSettings({ airHotkey: '' }); recordHotkey(false); });
    $('downloadButton').addEventListener('click', () => { if (requireSwitcher()) run('download'); });
    $('clearSlotButton').addEventListener('click', clearSlot);

    $('keepAlpha').addEventListener('change', () => saveSettings({ keepAlpha: $('keepAlpha').checked }));
    $('debugLogs').addEventListener('change', () => saveSettings({ debug: $('debugLogs').checked }));
    $('outputDir').addEventListener('change', () => { saveSettings({ outputDir: $('outputDir').value.trim() }); renderQueue(); });
    $('outputBrowse').addEventListener('click', async () => {
      try {
        const data = await choosePath('directory', 'Choose where to save PNGs', $('outputDir').value.trim());
        if (data.path) { $('outputDir').value = data.path; saveSettings({ outputDir: data.path }); renderQueue(); }
        else if (data.error && !data.cancelled) toast(data.error, 'error');
      } catch (err) { toast(err.message, 'error'); }
    });

    const toggleActivity = () => {
      const open = $('activity').classList.toggle('open');
      $('activityBar').setAttribute('aria-expanded', String(open));
    };
    $('activityBar').addEventListener('click', event => { if (!event.target.closest('#clearLog')) toggleActivity(); });
    $('activityBar').addEventListener('keydown', event => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); toggleActivity(); } });
    $('clearLog').addEventListener('click', () => { state.log = []; renderLog(); });

    // Drag and drop anywhere in the window.
    let dragDepth = 0;
    const hasFiles = event => [...(event.dataTransfer?.types || [])].includes('Files');
    window.addEventListener('dragenter', event => { if (!hasFiles(event)) return; event.preventDefault(); dragDepth++; $('dropOverlay').classList.add('on'); });
    window.addEventListener('dragover', event => { if (!hasFiles(event)) return; event.preventDefault(); event.dataTransfer.dropEffect = 'copy'; });
    window.addEventListener('dragleave', event => { if (!hasFiles(event)) return; dragDepth = Math.max(0, dragDepth - 1); if (!dragDepth) $('dropOverlay').classList.remove('on'); });
    window.addEventListener('drop', event => {
      if (!hasFiles(event)) return;
      event.preventDefault();
      dragDepth = 0;
      $('dropOverlay').classList.remove('on');
      if (state.busy) { toast('Wait for the current task to finish.', 'info'); return; }
      handleDrop(event.dataTransfer).catch(err => toast(`Could not add dropped items: ${err.message}`, 'error'));
    });

    // -------------------------------------------------------------- service
    // Leaders from the Planning Center plan, each with a lower third from the library.
    const svc = { plan: null, rows: [], groups: [], open: {}, include: {}, thumbs: {}, drafts: {}, query: {}, results: {}, loading: false };
    const STATUS = {
      matched: ['done', 'Found'], chosen: ['done', 'Chosen'], check: ['warn', 'Confirm'],
      missing: ['failed', 'Missing'], skipped: ['muted', 'Skipped'],
    };

    async function loadService() {
      if (svc.loading) return;
      svc.loading = true;
      $('serviceLoad').disabled = true;
      $('serviceBody').innerHTML = '<div class="svc-note">Loading the plan from Planning Center…</div>';
      try {
        const request = { date: $('serviceDate').value };
        if (!$('serviceType').hidden) request.serviceType = $('serviceType').value;
        const data = await api('/api/service', request);
        svc.plan = data.plan; svc.rows = data.leaders; svc.groups = data.groups; svc.open = {};
        svc.include = Object.fromEntries(data.leaders.map(r => [r.key, !!r.file]));
        const p = data.plan;
        const several = (data.plans || []).length > 1;
        $('servicePlan').textContent = [p.dates || p.date, several ? p.serviceType : p.title || p.series].filter(Boolean).join(' · ');
        addLog('info', `Loaded ${p.serviceType} plan for ${p.dates || p.date}: ${data.leaders.length} leaders.`, data.timings);
      } catch (err) {
        svc.rows = [];
        const needsSetup = /Settings/.test(err.message);
        $('serviceBody').innerHTML = `<div class="svc-note" style="color:var(--err)">${esc(err.message)}</div>`
          + (needsSetup ? '<button type="button" class="btn sm" id="serviceSetup" style="margin-top:8px">Open Settings</button>' : '');
        $('serviceFoot').hidden = true;
        return;
      } finally {
        svc.loading = false;
        $('serviceLoad').disabled = false;
      }
      renderService();
      loadServiceThumbs();
    }

    function rowFile(row) { return row.file || null; }

    function renderService() {
      if (!svc.plan) return;
      const rows = svc.rows;
      if (!rows.length) {
        $('serviceBody').innerHTML = '<div class="svc-note">No leaders in this plan\'s Leader column.</div>';
        $('serviceFoot').hidden = true;
        return;
      }
      $('serviceBody').innerHTML = '<ul class="svc-list">' + rows.map(renderServiceRow).join('') + '</ul>'
        + (svc.groups.length ? `<div class="svc-note" style="margin-top:8px">Left out as groups: ${esc(svc.groups.join(', '))}</div>` : '');
      const ready = rows.filter(r => svc.include[r.key] && rowFile(r));
      const waiting = rows.filter(r => r.status === 'check' || r.status === 'missing').length;
      $('serviceFoot').hidden = false;
      $('serviceSummary').textContent = `${ready.length} of ${rows.length} ready` + (waiting ? ` · ${waiting} need attention` : '');
      $('serviceAddLabel').textContent = ready.length ? `Add ${ready.length} to Graphics` : 'Add to Graphics';
      $('serviceAdd').disabled = !ready.length;
    }

    function thumbHtml(file) {
      const url = file && svc.thumbs[file.path];
      return url && url !== 'none' ? `<img src="${url}" alt="" />` : (file ? '' : icon('image', ''));
    }

    function renderServiceRow(row) {
      const [badgeClass, badgeText] = STATUS[row.status] || ['muted', row.status];
      const file = rowFile(row);
      const items = row.items.length > 3 ? row.items.slice(0, 3).join(' · ') + ` · +${row.items.length - 3}` : row.items.join(' · ');
      const open = svc.open[row.key];
      const multi = /,|&|\band\b/i.test(row.leader);
      return `
        <li class="svc-row ${row.status === 'skipped' ? 'skipped' : ''}" data-key="${esc(row.key)}">
          <div class="svc-line">
            <input type="checkbox" data-act="include" ${svc.include[row.key] && file ? 'checked' : ''} ${file ? '' : 'disabled'} aria-label="Include ${esc(row.leader)}" />
            <div class="thumb ${file && !svc.thumbs[file.path] ? 'loading' : ''}">${thumbHtml(file)}</div>
            <div style="min-width:0">
              <div class="svc-leader">${esc(row.leader)} <span class="badge ${badgeClass}">${badgeText}</span></div>
              <div class="svc-items">${esc(items)}</div>
              <div class="svc-file">${file ? `→ <b>${esc(file.lines.join(' / ') || file.text)}</b> · ${esc(file.file)}` : row.status === 'skipped' ? 'No lower third' : row.status === 'check' ? 'Possible matches below' : 'No lower third yet'}</div>
            </div>
            <div class="svc-actions">
              <button type="button" class="btn sm" data-act="pick">${file ? 'Change' : 'Find'}</button>
              <button type="button" class="btn sm" data-act="create">Create</button>
              ${multi && !row.split ? '<button type="button" class="btn sm ghost" data-act="split" title="One row per person">Split</button>' : ''}
              <button type="button" class="btn sm ghost" data-act="${row.status === 'skipped' ? 'unskip' : 'skip'}">${row.status === 'skipped' ? 'Unskip' : 'Skip'}</button>
            </div>
          </div>
          ${row.status === 'check' && !open && !file ? `<div class="svc-panel"><div class="svc-choices">${row.candidates.map(c => choiceHtml(c)).join('')}</div></div>` : ''}
          ${open === 'pick' ? pickPanel(row) : ''}
          ${open === 'create' ? createPanel(row) : ''}
        </li>`;
    }

    function choiceHtml(entry) {
      return `<button type="button" class="svc-choice" data-act="choose" data-file="${esc(entry.file)}" title="${esc(entry.file)}">
        <div class="thumb">${thumbHtml(entry)}</div><span>${esc(entry.lines.join(' / ') || entry.text)}<small>${esc(entry.file)}</small></span></button>`;
    }

    function pickPanel(row) {
      return `<div class="svc-panel">
        <input class="field" data-act="search" placeholder="Search the library by name" value="${esc(svc.query?.[row.key] ?? row.leader.replace(/^pastor\s+/i, ''))}" />
        <div class="svc-choices" data-results>${(svc.results?.[row.key] || row.candidates).map(c => choiceHtml(c)).join('') || '<span class="svc-note">No matches.</span>'}</div>
      </div>`;
    }

    function createPanel(row) {
      const draft = svc.drafts?.[row.key] || [row.suggestion, ''];
      return `<div class="svc-panel">
        <div class="svc-create">
          <input class="field" data-act="line1" value="${esc(draft[0])}" aria-label="Name line" />
          <input class="field" data-act="line2" value="${esc(draft[1])}" placeholder="Second line (optional)" aria-label="Second line" />
        </div>
        <div class="svc-preview" data-preview></div>
        <div style="display:flex;gap:8px;justify-content:flex-end">
          <button type="button" class="btn sm ghost" data-act="close">Cancel</button>
          <button type="button" class="btn sm primary" data-act="save">${icon('check')}Save to library</button>
        </div>
      </div>`;
    }

    let thumbQueueRunning = false;
    async function loadServiceThumbs() {
      if (thumbQueueRunning) return;
      thumbQueueRunning = true;
      try {
        for (;;) {
          const files = svc.rows.flatMap(r => [r.file, ...(r.status === 'check' || svc.open[r.key] === 'pick' ? (svc.results?.[r.key] || r.candidates) : [])]).filter(Boolean);
          const next = files.find(f => !(f.path in svc.thumbs));
          if (!next) break;
          svc.thumbs[next.path] = '';
          try { svc.thumbs[next.path] = (await api('/api/thumbnail', { path: next.path })).dataUrl; }
          catch { svc.thumbs[next.path] = 'none'; }
          renderService();
          restorePreviews();
        }
      } finally { thumbQueueRunning = false; }
    }

    async function chooseFile(row, file) {
      await api('/api/leader-choice', { key: row.key, file });
      await refreshRows([row]);
    }

    async function refreshRows(rows) {
      // Re-match after a change; keep the rows' plan item titles.
      const data = await api('/api/match', { leaders: rows.map(r => r.leader) });
      for (const fresh of data.leaders) {
        const index = svc.rows.findIndex(r => r.key === fresh.key);
        if (index < 0) continue;
        svc.rows[index] = { ...fresh, items: svc.rows[index].items, split: svc.rows[index].split };
        svc.include[fresh.key] = !!fresh.file;
        delete svc.open[fresh.key];
      }
      renderService();
      loadServiceThumbs();
    }

    let previewTimer = null;
    const previews = {};
    function schedulePreview(row) {
      clearTimeout(previewTimer);
      previewTimer = setTimeout(async () => {
        const lines = svc.drafts[row.key];
        try {
          const data = await api('/api/l3/preview', { lines });
          previews[row.key] = `<img src="${data.dataUrl}" alt="Preview" />`;
        } catch (err) {
          previews[row.key] = `<div class="svc-note" style="color:var(--err);padding:8px">${esc(err.message)}</div>`;
        }
        restorePreviews();
      }, 350);
    }
    function restorePreviews() {
      document.querySelectorAll('.svc-row').forEach(li => {
        const target = li.querySelector('[data-preview]');
        if (target && previews[li.dataset.key]) target.innerHTML = previews[li.dataset.key];
      });
    }

    let searchTimer = null;
    $('serviceBody').addEventListener('input', event => {
      const li = event.target.closest('.svc-row');
      if (!li) return;
      const row = svc.rows.find(r => r.key === li.dataset.key);
      const act = event.target.dataset.act;
      if (act === 'search') {
        svc.query = { ...(svc.query || {}), [row.key]: event.target.value };
        clearTimeout(searchTimer);
        searchTimer = setTimeout(async () => {
          try {
            const data = await api('/api/library', { query: event.target.value, limit: 12 });
            svc.results = { ...(svc.results || {}), [row.key]: data.entries };
            const box = li.querySelector('[data-results]');
            if (box) box.innerHTML = data.entries.map(c => choiceHtml(c)).join('') || '<span class="svc-note">No matches.</span>';
            loadServiceThumbs();
          } catch (err) { toast(err.message, 'error'); }
        }, 250);
      }
      if (act === 'line1' || act === 'line2') {
        svc.drafts[row.key] = [li.querySelector('[data-act=line1]').value, li.querySelector('[data-act=line2]').value];
        schedulePreview(row);
      }
    });

    $('serviceBody').addEventListener('click', async event => {
      if (event.target.closest('#serviceSetup')) { openPopover('settingsMenu', $('settingsButton')); return; }
      const control = event.target.closest('[data-act]');
      const li = event.target.closest('.svc-row');
      if (!control || !li) return;
      const row = svc.rows.find(r => r.key === li.dataset.key);
      const act = control.dataset.act;
      try {
        if (act === 'include') { svc.include[row.key] = control.checked; renderService(); return; }
        if (act === 'choose') { await chooseFile(row, control.dataset.file); return; }
        if (act === 'pick' || act === 'create') {
          svc.open[row.key] = svc.open[row.key] === act ? null : act;
          if (act === 'create') {
            svc.drafts = svc.drafts || {};
            svc.drafts[row.key] = svc.drafts[row.key] || [row.suggestion, ''];
            schedulePreview(row);
          }
          if (act === 'pick') {
            const query = row.leader.replace(/^pastor\s+/i, '').replace(/\b(solo|family|families)\b/ig, '').trim();
            svc.query = { ...(svc.query || {}), [row.key]: query };
            const data = await api('/api/library', { query, limit: 12 });
            svc.results = { ...(svc.results || {}), [row.key]: data.entries.length ? data.entries : row.candidates };
          }
          renderService();
          restorePreviews();
          loadServiceThumbs();
          li.parentElement.querySelector(`[data-key="${CSS.escape(row.key)}"] [data-act=${act === 'pick' ? 'search' : 'line1'}]`)?.focus();
          return;
        }
        if (act === 'close') { svc.open[row.key] = null; renderService(); return; }
        if (act === 'save') {
          control.disabled = true;
          const data = await api('/api/l3/create', { lines: svc.drafts[row.key], key: row.key });
          toast(`Saved ${data.entry.file} to the library.`, 'ok');
          addLog('ok', `Created lower third ${data.entry.file} for ${row.leader}.`);
          await refreshRows([row]);
          return;
        }
        if (act === 'skip' || act === 'unskip') {
          await api('/api/leader-choice', act === 'skip' ? { key: row.key, skip: true } : { key: row.key, clear: true });
          await refreshRows([row]);
          return;
        }
        if (act === 'split') {
          const parts = row.leader.split(/\s*,\s*/).filter(Boolean);
          const people = parts.length > 1 ? parts : row.leader.split(/\s*(?:&|\band\b)\s*/i).filter(Boolean);
          const data = await api('/api/match', { leaders: people, items: row.items });
          const index = svc.rows.indexOf(row);
          const fresh = data.leaders.filter(r => !svc.rows.some(existing => existing.key === r.key)).map(r => ({ ...r, split: true }));
          svc.rows.splice(index, 1, ...fresh);
          fresh.forEach(r => { svc.include[r.key] = !!r.file; });
          renderService();
          loadServiceThumbs();
        }
      } catch (err) {
        toast(err.message, 'error');
        control.disabled = false;
      }
    });

    $('serviceLoad').addEventListener('click', loadService);
    $('serviceAdd').addEventListener('click', () => {
      const files = svc.rows.filter(r => svc.include[r.key] && rowFile(r)).map(r => rowFile(r));
      const added = addToQueue(files.map(f => ({ path: f.path, name: f.file.split('/').pop(), folder: f.lines[0] || f.text })));
      toast(added ? `Added ${added} lower third${added === 1 ? '' : 's'} to Graphics, in service order.` : 'They are already in Graphics.', added ? 'ok' : 'info');
    });

    // ------------------------------------------------- service types
    // Every service type in the account, plus all of them at once; the
    // choice is remembered (the server saves it when a plan loads).
    const ALL_SERVICE_TYPES = '*';
    function showServiceTypes(types) {
      const current = state.settings.pcoServiceType || '';
      const options = types.map(t => `<option value="${esc(t.name)}">${esc(t.name)}</option>`);
      if (types.length > 1) options.push(`<option value="${ALL_SERVICE_TYPES}">All service types</option>`);
      $('serviceType').innerHTML = options.join('');
      const known = current === ALL_SERVICE_TYPES ? types.length > 1 : types.some(t => t.name === current);
      $('serviceType').value = known ? current : (types[0]?.name || '');
      $('serviceType').hidden = !types.length;
      if (!known && types.length) saveSettings({ pcoServiceType: $('serviceType').value });
    }
    $('serviceType').addEventListener('change', () => saveSettings({ pcoServiceType: $('serviceType').value }));

    // ------------------------------------------------- new lower third
    // Always available, with or without a plan: type the text, check the
    // preview, save it to the library (and add it to Graphics if wanted).
    let newPreviewTimer = null;
    function newL3Lines() { return [$('newL3Line1').value, $('newL3Line2').value]; }
    function toggleNewL3(open) {
      $('newL3').hidden = !open;
      $('serviceCreate').setAttribute('aria-expanded', String(open));
      if (open) { $('newL3Line1').focus(); previewNewL3(); }
    }
    function previewNewL3() {
      clearTimeout(newPreviewTimer);
      newPreviewTimer = setTimeout(async () => {
        if (!newL3Lines().some(line => line.trim())) { $('newL3Preview').innerHTML = ''; return; }
        try {
          const data = await api('/api/l3/preview', { lines: newL3Lines() });
          $('newL3Preview').innerHTML = `<img src="${data.dataUrl}" alt="Preview" />`;
        } catch (err) {
          $('newL3Preview').innerHTML = `<div class="svc-note" style="color:var(--err);padding:8px">${esc(err.message)}</div>`;
        }
      }, 350);
    }
    async function saveNewL3(addToGraphics) {
      if (!newL3Lines()[0].trim()) { toast('Type the name line first.', 'error'); $('newL3Line1').focus(); return; }
      for (const id of ['newL3Save', 'newL3SaveAdd']) $(id).disabled = true;
      try {
        const data = await api('/api/l3/create', { lines: newL3Lines() });
        const entry = data.entry;
        addLog('ok', `Created lower third ${entry.file}.`);
        if (addToGraphics) {
          addToQueue([{ path: entry.path, name: entry.file.split('/').pop(), folder: (entry.lines && entry.lines[0]) || entry.text || '' }]);
          toast(`Saved ${entry.file} and added it to Graphics.`, 'ok');
        } else {
          toast(`Saved ${entry.file} to the library.`, 'ok');
        }
        $('newL3Line1').value = ''; $('newL3Line2').value = ''; $('newL3Preview').innerHTML = '';
        toggleNewL3(false);
        if (svc.rows && svc.rows.length) await refreshRows(svc.rows);  // a leader may match it now
      } catch (err) {
        toast(err.message, 'error');
      } finally {
        for (const id of ['newL3Save', 'newL3SaveAdd']) $(id).disabled = false;
      }
    }
    $('serviceCreate').addEventListener('click', () => toggleNewL3($('newL3').hidden));
    $('newL3Cancel').addEventListener('click', () => toggleNewL3(false));
    $('newL3Save').addEventListener('click', () => saveNewL3(false));
    $('newL3SaveAdd').addEventListener('click', () => saveNewL3(true));
    for (const id of ['newL3Line1', 'newL3Line2']) {
      $(id).addEventListener('input', previewNewL3);
      $(id).addEventListener('keydown', event => { if (event.key === 'Enter') saveNewL3(false); });
    }

    // ------------------------------------------------- settings: library, PCO
    async function refreshPcoStatus(withTypes = false) {
      try {
        const data = await api('/api/pco/status', { serviceTypes: withTypes });
        showPco(data);
      } catch {}
    }
    function showPco(data) {
      $('pcoStatus').textContent = data.configured ? (data.error ? 'Check connection' : 'Connected') : 'Not set up';
      $('pcoStatus').className = `badge ${data.configured ? (data.error ? 'warn' : 'done') : 'muted'}`;
      $('pcoCredentials').hidden = !!data.configured;
      $('pcoConnected').hidden = !data.configured;
      if (data.serviceTypes) showServiceTypes(data.serviceTypes);
      if (!data.configured) $('serviceType').hidden = true;
      if (data.error) toast(data.error, 'error');
    }
    $('pcoSave').addEventListener('click', async () => {
      $('pcoSave').disabled = true;
      try {
        const data = await api('/api/pco/credentials', { appId: $('pcoAppId').value, secret: $('pcoSecret').value });
        $('pcoAppId').value = ''; $('pcoSecret').value = '';
        showPco(data);
        toast('Connected to Planning Center.', 'ok');
      } catch (err) { toast(err.message, 'error'); }
      finally { $('pcoSave').disabled = false; }
    });
    $('pcoForget').addEventListener('click', async () => { showPco(await api('/api/pco/credentials', { clear: true })); });
    for (const [id, key] of [['libraryDir', 'libraryDir'], ['fontPath', 'fontPath'], ['templatePath', 'templatePath'], ['pcoLeaderColumn', 'pcoLeaderColumn'], ['pcoGroups', 'groups']]) {
      $(id).addEventListener('change', () => saveSettings({ [key]: $(id).value.trim() }));
    }
    for (const [button, field, kind, title] of [['libraryBrowse', 'libraryDir', 'directory', 'Choose the lower-third library folder'], ['fontBrowse', 'fontPath', 'font', ''], ['templateBrowse', 'templatePath', 'template', '']]) {
      $(button).addEventListener('click', async () => {
        try {
          const data = await choosePath(kind, title, $(field).value.trim() || $('libraryDir').value.trim());
          if (data.path) { $(field).value = data.path; $(field).dispatchEvent(new Event('change')); }
          else if (data.error && !data.cancelled) toast(data.error, 'error');
        } catch (err) { toast(err.message, 'error'); }
      });
    }

    // ------------------------------------------------- choosing paths
    // Settings paths are on the computer running the app. There, a native
    // dialog opens; a remote device gets an in-page browser of that computer.
    async function choosePath(kind, title, suggestedPath) {
      if (!REMOTE) return api('/api/browse-file', { kind, title, suggestedPath });
      const path = await browseServer(kind, title, suggestedPath);
      return path ? { path } : { cancelled: true };
    }

    const PATH_TITLES = { directory: 'Choose a folder', font: 'Choose a font file', template: 'Choose a template PSD' };
    const browser = { kind: 'directory', path: '', picked: '', resolve: null };
    function browseServer(kind, title, start) {
      return new Promise(resolve => {
        if (browser.resolve) browser.resolve(null);
        Object.assign(browser, { kind, picked: '', resolve });
        $('pathTitle').textContent = title || PATH_TITLES[kind] || 'Choose';
        $('pathChoose').textContent = kind === 'directory' ? 'Use this folder' : 'Choose';
        closePopovers();
        $('pathDialog').showModal();
        loadServerDir(start || '');
      });
    }
    function finishBrowse(path) {
      const resolve = browser.resolve;
      browser.resolve = null;
      if ($('pathDialog').open) $('pathDialog').close();
      if (resolve) resolve(path || null);
    }
    async function loadServerDir(path) {
      $('pathList').innerHTML = '<li><span class="muted">Loading…</span></li>';
      let data;
      try {
        data = await api('/api/list-dir', { path, kind: browser.kind });
      } catch (err) {
        data = err.data || {};
        $('pathList').innerHTML = `<li><span>${esc(err.message)}</span></li>`;
        if (data.roots) renderRoots(data.roots);
        return;
      }
      browser.path = data.path;
      browser.picked = '';
      $('pathInput').value = data.path;
      $('pathInput').scrollLeft = $('pathInput').scrollWidth;  // the end of a long path is the useful part
      $('pathUp').disabled = !data.parent;
      $('pathUp').dataset.path = data.parent || '';
      renderRoots(data.roots || []);
      const rows = [
        ...data.dirs.map(d => `<li tabindex="0" data-dir="${esc(d.path)}">${icon('folder')}<span>${esc(d.name)}</span></li>`),
        ...data.files.map(f => `<li tabindex="0" data-file="${esc(f.path)}">${icon('file')}<span>${esc(f.name)}</span><small class="muted">${fmtSize(f.size)}</small></li>`),
      ];
      $('pathList').innerHTML = rows.join('') || `<li><span class="muted">${browser.kind === 'directory' ? 'No folders here' : 'No matching files here'}</span></li>`;
      $('pathChoose').disabled = browser.kind !== 'directory';
    }
    function renderRoots(roots) {
      $('pathRoots').innerHTML = roots.map(r => `<button type="button" class="btn sm" data-dir="${esc(r.path)}">${esc(r.name)}</button>`).join('');
    }
    function pathRowAction(target, open) {
      const row = target.closest('[data-dir], [data-file]');
      if (!row) return;
      if (row.dataset.dir !== undefined) { loadServerDir(row.dataset.dir); return; }
      if (open) { finishBrowse(row.dataset.file); return; }
      for (const el of $('pathList').querySelectorAll('.picked')) el.classList.remove('picked');
      row.classList.add('picked');
      browser.picked = row.dataset.file;
      $('pathChoose').disabled = false;
    }
    $('pathList').addEventListener('click', event => pathRowAction(event.target, false));
    $('pathList').addEventListener('dblclick', event => pathRowAction(event.target, true));
    $('pathList').addEventListener('keydown', event => { if (event.key === 'Enter') pathRowAction(event.target, true); });
    $('pathRoots').addEventListener('click', event => pathRowAction(event.target, false));
    $('pathUp').addEventListener('click', () => { if ($('pathUp').dataset.path) loadServerDir($('pathUp').dataset.path); });
    $('pathInput').addEventListener('keydown', event => { if (event.key === 'Enter') { event.preventDefault(); loadServerDir($('pathInput').value.trim()); } });
    $('pathCancel').addEventListener('click', () => finishBrowse(null));
    $('pathChoose').addEventListener('click', () => finishBrowse(browser.kind === 'directory' ? browser.path : browser.picked));
    $('pathDialog').addEventListener('close', () => finishBrowse(null));

    // ------------------------------------------------------ remote control
    const remotePort = () => ($('remotePort').value.trim() ? intValue('remotePort', 1024, 65535) : 8080);
    function showRemote(data) {
      const on = !!data.running;
      $('remoteStatus').textContent = on ? 'On' : data.enabled && data.error ? 'Error' : 'Off';
      $('remoteStatus').className = `badge ${on ? 'done' : data.enabled && data.error ? 'failed' : 'muted'}`;
      // On when it runs, even if only started with --remote for this session.
      $('remoteEnabled').checked = on || !!data.enabled;
      $('remoteEnabled').disabled = !data.hasPassword && !on && !data.enabled;
      $('remotePassword').placeholder = data.hasPassword ? 'Password is set; type a new one to change it' : 'At least 8 characters';
      if (document.activeElement !== $('remotePort')) $('remotePort').value = (on ? data.port : data.configuredPort) || '';
      const lines = on ? data.urls.map(url => `<a href="${esc(url)}" target="_blank" rel="noopener">${esc(url)}</a>`) : [];
      if (on && !data.urls.length) lines.push(`<span class="fine">Listening on port ${data.port}; use this computer's network address.</span>`);
      if (on && data.sessions) lines.push(`<span class="fine">${data.sessions} device${data.sessions === 1 ? '' : 's'} logged in</span>`);
      if (data.error) lines.push(`<span class="fine" style="color:var(--err)">${esc(data.error)}</span>`);
      if (!data.hasPassword) lines.push('<span class="fine">Set a password to turn remote control on.</span>');
      $('remoteUrls').innerHTML = lines.join('');
      $('remoteLogoutAll').hidden = !on;
    }
    async function remoteAction(body) {
      try { showRemote(await api('/api/remote', body)); return true; }
      catch (err) { if (err.data && 'running' in err.data) showRemote(err.data); toast(err.message, 'error'); return false; }
    }
    if (REMOTE) {
      $('remoteLocal').hidden = true;
      $('remoteClient').hidden = false;
      $('remoteTag').hidden = false;
      $('remoteStatus').textContent = 'Connected';
      $('remoteStatus').className = 'badge done';
      $('addFiles').title = 'Add graphics from this device';
      $('addFolder').title = 'Add a folder of graphics from this device';
      $('remoteLogout').addEventListener('click', async () => {
        try { await api('/api/logout'); } catch {}
        location.reload();
      });
    } else {
      $('remoteEnabled').addEventListener('change', async () => {
        const port = remotePort();
        const ok = await remoteAction($('remoteEnabled').checked ? { action: 'enable', port } : { action: 'disable' });
        if (ok) toast($('remoteEnabled').checked ? 'Remote control is on.' : 'Remote control is off.', 'ok');
      });
      $('remotePasswordSave').addEventListener('click', async () => {
        const password = $('remotePassword').value;
        if (await remoteAction({ action: 'set-password', password })) {
          $('remotePassword').value = '';
          toast('Remote password saved. Remote devices need to log in again.', 'ok');
        }
      });
      $('remotePassword').addEventListener('keydown', event => { if (event.key === 'Enter') $('remotePasswordSave').click(); });
      $('remotePort').addEventListener('change', () => {
        const port = remotePort();
        $('remotePort').value = port;
        if ($('remoteEnabled').checked) remoteAction({ action: 'enable', port });
        else saveSettings({ remotePort: port });
      });
      $('remoteLogoutAll').addEventListener('click', async () => {
        if (await remoteAction({ action: 'logout-all' })) toast('Every remote device was logged out.', 'ok');
      });
      $('settingsButton').addEventListener('click', () => remoteAction({ action: 'status' }));
    }

    // ---------------------------------------------------------------- boot
    async function boot() {
      try {
        const data = await api('/api/config');
        state.switchers = data.switchers || [];
        state.settings = data.settings || {};
        $('configPath').textContent = data.configPath ? `Switchers and settings are saved in ${data.configPath}` : '';
      } catch (err) {
        addLog('error', `Could not load saved settings: ${err.message}`);
      }
      const s = state.settings;
      if (THEMES.includes(s.theme) && !new URLSearchParams(location.search).get('theme')) setTheme(s.theme, false);
      $('keepAlpha').checked = s.keepAlpha !== false;
      $('debugLogs').checked = !!s.debug;
      $('outputDir').value = s.outputDir || '';
      $('startSlot').value = s.startSlot || 1;
      $('stillSlot').value = s.stillSlot || 1;
      $('fadeSeconds').value = ((s.fadeMs || 1000) / 1000).toFixed((s.fadeMs || 1000) % 100 ? 2 : 1);
      for (const [id, key] of [['libraryDir', 'libraryDir'], ['fontPath', 'fontPath'], ['templatePath', 'templatePath'], ['pcoLeaderColumn', 'pcoLeaderColumn'], ['pcoGroups', 'groups']]) $(id).value = s[key] || '';
      refreshPcoStatus(true);
      if (!REMOTE) remoteAction({ action: 'status' });
      renderHotkey();
      renderTransition();
      renderSegments();
      renderTally();
      renderLog();
      renderQueue();
      const ip = s.lastIp || (state.switchers[0] && state.switchers[0].ip) || '';
      selectSwitcher(ip, { probe: !!ip });
    }
    boot();
  </script>
</body>
</html>
"""

LOGIN_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>ATEM Graphics</title>
  <link rel="icon" type="image/png" href="/favicon.png" />
  <script>
    // Dark by default; light if this device picked the light theme in the app before.
    try { if (localStorage.getItem('atem-cg-theme') === 'light') document.documentElement.dataset.theme = 'light'; } catch {}
  </script>
  <style>
    :root {
      color-scheme: dark;
      --bg: #0d1015; --surface: #151a21; --border: #354152; --text: #e8edf3; --muted: #8b97a7;
      --accent: #5b8cff; --on-accent: #ffffff; --err: #ff6b6b;
    }
    :root[data-theme="light"] {
      color-scheme: light; --bg: #f3f5f9; --surface: #ffffff; --border: #cbd3de; --text: #17202b; --muted: #5f6b7b; --accent: #3d6df2; --err: #d63c3c;
    }
    * { box-sizing: border-box; }
    body { margin: 0; min-height: 100vh; display: grid; place-items: center; padding: 16px; background: var(--bg); color: var(--text);
      font: 15px/1.45 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
    form { width: min(360px, 100%); background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 24px; }
    .brand { display: flex; align-items: center; gap: 10px; font-weight: 700; font-size: 17px; margin-bottom: 4px; }
    .brand img { width: 30px; height: 30px; border-radius: 8px; }
    p { margin: 0 0 18px; color: var(--muted); font-size: 13px; }
    label { display: block; font-size: 12px; font-weight: 600; color: var(--muted); margin-bottom: 6px; }
    input { width: 100%; height: 44px; padding: 0 12px; border-radius: 10px; border: 1px solid var(--border); background: var(--bg); color: var(--text); font: inherit; }
    input:focus { outline: 2px solid var(--accent); outline-offset: 1px; }
    button { width: 100%; height: 44px; margin-top: 14px; border: 0; border-radius: 10px; background: var(--accent); color: var(--on-accent); font: inherit; font-weight: 600; cursor: pointer; }
    button:disabled { opacity: .6; cursor: default; }
    .error { color: var(--err); font-size: 13px; margin: 10px 0 0; min-height: 1.2em; }
  </style>
</head>
<body>
  <form id="login">
    <div class="brand"><img src="/favicon.png" alt="" /><span>ATEM Graphics</span></div>
    <p>Remote control. Enter the password set on the computer running the app.</p>
    <label for="password">Password</label>
    <input id="password" type="password" autocomplete="current-password" autofocus required />
    <button type="submit" id="submit">Log in</button>
    <div class="error" id="error" role="alert"></div>
  </form>
  <script>
    const form = document.getElementById('login');
    form.addEventListener('submit', async event => {
      event.preventDefault();
      const button = document.getElementById('submit');
      const error = document.getElementById('error');
      button.disabled = true;
      error.textContent = '';
      try {
        const response = await fetch('/api/login', {
          method: 'POST',
          headers: { '__API_HEADER_NAME__': '__API_HEADER_VALUE__', 'Content-Type': 'application/json' },
          body: JSON.stringify({ password: document.getElementById('password').value }),
        });
        const data = await response.json().catch(() => ({}));
        if (response.ok) { location.reload(); return; }
        error.textContent = data.error || `Login failed (${response.status})`;
      } catch (err) {
        error.textContent = 'Could not reach ATEM Graphics. Is the app still running?';
      }
      button.disabled = false;
      document.getElementById('password').select();
    });
  </script>
</body>
</html>
"""
