"""The lower-third library: index, leader matching and new graphics.

The library is a folder of name graphics (PSD, plus PNGs this app creates).
File names are not reliable ("RIO.psd" holds "RIO OKAFOR", "QUINN T.psd"
holds "QUINN TALBOT"), so each PSD is indexed by the text in its text layer.
Reading a PSD takes a moment, so results are cached per file (by size and
modification time) and only new or changed files are read again.

Matching compares words, ignoring titles ("Rev.", "Pastor", "Dr."), "The",
"Family" and joining words, so "Ana & Luis Ferreira" in Planning Center
finds "ANA & LUIS FERREIRA". Results:

- matched: exactly one graphic has the same words;
- check:   likely graphics that need a human to confirm ("Pastor Dana" ->
           "Rev. DANA REYES", "Pat M" -> "PAT MORENO", near misspellings);
- missing: nothing close, so a new graphic can be made from the template.

A confirmed choice is remembered per leader text by the caller.
"""

from __future__ import annotations

import difflib
import json
import logging
import re
import threading
import time
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

EXTENSIONS = {'.psd', '.png'}
GENERATED_FOLDER = 'generated'
PNG_TEXT_KEY = 'atem-cg-lines'
TITLE_WORDS = {'REV', 'PASTOR', 'DR', 'PROFESSOR', 'THE', 'FAMILY', 'FAMILIES', 'AND', 'SOLO', 'MR', 'MRS', 'MS'}
# Distance from the end of the name to the end of the green line in most of
# the library's graphics (template pixels).
TYPICAL_LINE_GAP = (6, 12)
TITLED = re.compile(r'^(rev|pastor|dr)\b', re.IGNORECASE)
_INDEX_LOCK = threading.Lock()


# ---------------------------------------------------------------- matching

def words(text: str) -> list[str]:
    """Comparable words: upper case, no punctuation, titles and joiners removed."""

    cleaned = re.sub(r"[^A-Z0-9 \-]", ' ', str(text).upper().replace('’', "'").replace("'", ''))
    return [word for word in cleaned.split() if word not in TITLE_WORDS]


def match(entries: list[dict[str, Any]], leader: str) -> dict[str, Any]:
    """Find library graphics for a Planning Center leader text."""

    want = words(leader)
    if not want:
        return {'status': 'missing', 'candidates': []}
    names = [entry for entry in entries if entry.get('lines')]

    exact = [entry for entry in names if words(entry['lines'][0]) == want]
    if exact:
        # Prefer a plain name graphic over one with a second line (a role or song).
        exact.sort(key=lambda entry: (len(entry['lines']), entry['file'].lower()))
        return {'status': 'matched', 'candidates': [entry['file'] for entry in exact]}

    candidates: list[dict[str, Any]] = []
    if len(want) == 1 or (len(want) == 2 and len(want[1]) == 1):
        # "Pastor Dana", "Pat M": a first name, perhaps with a last initial.
        initial = want[1] if len(want) == 2 else ''
        found = [entry for entry in names
                 if len(words(entry['lines'][0])) == 2
                 and words(entry['lines'][0])[0] == want[0]
                 and words(entry['lines'][0])[1].startswith(initial)]
        if re.match(r'\s*pastor\b', leader, re.IGNORECASE):
            titled = [entry for entry in found if TITLED.match(entry['lines'][0])]
            found = titled or found
        candidates += found
    else:
        wanted = set(want)
        candidates += [entry for entry in names
                       if wanted <= set(words(entry['lines'][0])) and len(words(entry['lines'][0])) <= len(want) + 1]
        joined = ' '.join(want)
        for entry in names:
            ratio = difflib.SequenceMatcher(None, joined, ' '.join(words(entry['lines'][0]))).ratio()
            if ratio >= 0.85 and entry not in candidates:
                candidates.append(entry)

    if candidates:
        return {'status': 'check', 'candidates': [entry['file'] for entry in candidates[:6]]}
    return {'status': 'missing', 'candidates': []}


def suggest_text(leader: str) -> str:
    """Text for a new graphic in the library's style.

    Names in capitals; "Rev.", "Dr.", "Pastor", "The" and "von" as written;
    "and" becomes "&"; "Lindqvist family" becomes "The LINDQVIST FAMILY".
    """

    keep = {'rev', 'rev.', 'dr', 'dr.', 'pastor', 'the', 'von'}
    parts = []
    for word in str(leader).split():
        lowered = word.lower()
        if lowered == 'and':
            parts.append('&')
        elif lowered in keep:
            parts.append(word[:1].upper() + word[1:] if lowered != 'von' else 'von')
        else:
            parts.append(word.upper())
    text = ' '.join(parts)
    if re.search(r'\bFAMIL(Y|IES)$', text) and not re.match(r'(?i)the\b', text):
        text = 'The ' + text
    return text


# ------------------------------------------------------------------- index

def _psd_lines(path: Path) -> list[str]:
    """Lines of the first text layer of a PSD (empty if it has none)."""

    from psd_tools import PSDImage

    psd = PSDImage.open(path)
    for layer in psd.descendants():
        if layer.kind == 'type':
            return [line.strip() for line in str(layer.text).replace('\n', '\r').split('\r') if line.strip()]
    return []


def _png_lines(path: Path) -> tuple[list[str], bool]:
    """Lines stored in a PNG this app generated, else the file name."""

    from PIL import Image

    try:
        with Image.open(path) as image:
            stored = image.text.get(PNG_TEXT_KEY) if hasattr(image, 'text') else None
        if stored:
            lines = [str(line) for line in json.loads(stored) if str(line).strip()]
            if lines:
                return lines, True
    except Exception:
        pass
    return [path.stem], False


# How the last build_index() went: files found, files read again (not in the
# cache or changed since), and seconds spent; shown when a plan loads slowly.
LAST_INDEX_STATS: dict[str, Any] = {'files': 0, 'reread': 0, 'seconds': 0.0}


def build_index(folder: Path, cache_path: Path | None = None) -> list[dict[str, Any]]:
    """Index the library folder (and its subfolders), reusing cached results."""

    folder = Path(folder).expanduser()
    if not folder.is_dir():
        raise FileNotFoundError(f'Lower-third library not found: {folder}')

    with _INDEX_LOCK:
        cache: dict[str, Any] = {}
        if cache_path is not None:
            try:
                stored = json.loads(Path(cache_path).read_text(encoding='utf-8'))
                if stored.get('folder') == str(folder):
                    cache = stored.get('files', {})
            except (OSError, ValueError):
                pass

        files = sorted(
            (path for path in folder.rglob('*')
             if path.is_file() and path.suffix.lower() in EXTENSIONS
             and not any(part.startswith('.') for part in path.relative_to(folder).parts)),
            key=lambda path: str(path.relative_to(folder)).lower(),
        )
        psd_stems = {(path.parent, path.stem.lower()) for path in files if path.suffix.lower() == '.psd'}

        entries: list[dict[str, Any]] = []
        fresh: dict[str, Any] = {}
        started, reread = time.monotonic(), 0
        for path in files:
            relative = path.relative_to(folder).as_posix()
            stat = path.stat()
            stamp = [stat.st_size, stat.st_mtime_ns]
            cached = cache.get(relative)
            if cached and cached.get('stamp') == stamp:
                lines, generated = cached['lines'], cached.get('generated', False)
            else:
                reread += 1
                try:
                    if path.suffix.lower() == '.psd':
                        lines, generated = _psd_lines(path), False
                    else:
                        lines, generated = _png_lines(path)
                except Exception as exc:
                    logger.warning('Could not read %s: %s', relative, exc)
                    lines, generated = [], False
            fresh[relative] = {'stamp': stamp, 'lines': lines, 'generated': generated}
            # A PNG exported next to its PSD is the same graphic; list it once.
            if path.suffix.lower() == '.png' and not generated and (path.parent, path.stem.lower()) in psd_stems:
                continue
            entries.append({
                'file': relative,
                'path': str(path),
                'lines': lines,
                'text': lines[0] if lines else path.stem,
                'generated': generated,
            })

        if cache_path is not None:
            try:
                Path(cache_path).parent.mkdir(parents=True, exist_ok=True)
                Path(cache_path).write_text(json.dumps({'folder': str(folder), 'files': fresh}), encoding='utf-8')
            except OSError as exc:
                logger.warning('Could not save the library index: %s', exc)
        LAST_INDEX_STATS.update(files=len(files), reread=reread, seconds=time.monotonic() - started)
        if reread:
            logger.info('Library index: read %d new or changed of %d files in %.1f s',
                        reread, len(files), LAST_INDEX_STATS['seconds'])
        return entries


def search(entries: list[dict[str, Any]], query: str, limit: int = 40) -> list[dict[str, Any]]:
    """Graphics whose text or file name contains every word of ``query``."""

    terms = [term for term in re.split(r'\s+', str(query).upper().strip()) if term]
    if not terms:
        return entries[:limit]
    found = []
    for entry in entries:
        haystack = (' '.join(entry['lines']) + ' ' + entry['file']).upper()
        if all(term in haystack for term in terms):
            found.append(entry)
    return found[:limit]


# ---------------------------------------------------------------- creating

def default_template(entries: list[dict[str, Any]], font_path: Path) -> Path:
    """A single-line name graphic from the library to use as the template."""

    import lower_third

    # Hand-made graphics vary: some lines stop 2 px past the name, most 8-11 px.
    # Prefer a template with a typical gap so new graphics look like the rest.
    first_usable = None
    tried = 0
    for entry in entries:
        if not (entry['file'].lower().endswith('.psd') and len(entry['lines']) == 1 and not entry['generated']):
            continue
        try:
            template = lower_third.load_template(Path(entry['path']), font_path)
        except Exception:
            continue
        first_usable = first_usable or Path(entry['path'])
        if TYPICAL_LINE_GAP[0] <= template.line_gap <= TYPICAL_LINE_GAP[1]:
            return Path(entry['path'])
        tried += 1
        if tried >= 25:
            break
    if first_usable is not None:
        return first_usable
    raise FileNotFoundError('No PSD in the library can serve as a template; choose one in Settings')


def safe_file_name(text: str) -> str:
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', ' ', text).strip(' .')
    return ' '.join(name.split())[:120] or 'lower third'


def create(folder: Path, template_path: Path, font_path: Path, lines: list[str], width: int = 1920) -> Path:
    """Render ``lines`` from the template and save it as a PNG in the library."""

    from PIL import PngImagePlugin

    import lower_third

    lines = [str(line).strip() for line in lines if str(line).strip()]
    if not lines:
        raise ValueError('Enter the text for the lower third')
    template = lower_third.load_template(Path(template_path), Path(font_path))
    image = lower_third.render(template, lines, scale=width / template.size[0])

    target_folder = Path(folder) / GENERATED_FOLDER
    target_folder.mkdir(parents=True, exist_ok=True)
    stem = safe_file_name(lines[0])
    target = target_folder / f'{stem}.png'
    counter = 2
    while target.exists():
        target = target_folder / f'{stem} ({counter}).png'
        counter += 1
    info = PngImagePlugin.PngInfo()
    info.add_text(PNG_TEXT_KEY, json.dumps(lines))
    info.add_text('Software', 'ATEM Graphics lower-third generator')
    image.save(target, format='PNG', pnginfo=info)
    return target


def preview(template_path: Path, font_path: Path, lines: list[str], width: int = 960) -> Any:
    """A smaller rendering for showing in the page before saving."""

    import lower_third

    template = lower_third.load_template(Path(template_path), Path(font_path))
    return lower_third.render(template, [line for line in lines if str(line).strip()] or [''],
                              scale=width / template.size[0])
