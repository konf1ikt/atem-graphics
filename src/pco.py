"""Read service leaders from Planning Center Online (Services API).

A plan's items carry notes in custom columns; the "Leader" column names who
leads each item ("Pastor Dana", "Lee Harmon", "Choir", "Robin Hale, Theo &
Mara and kids"). leaders_from_plan() turns that into one entry per leader,
in service order, without groups and without repeats, so each person gets
one lower third: a pastor who leads the Welcome and five later items is
listed once, at the Welcome.

Authentication uses a Personal Access Token (application ID + secret) as
HTTP Basic credentials.
"""

from __future__ import annotations

import base64
import datetime as dt
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

API = 'https://api.planningcenteronline.com/services/v2'
TIMEOUT = 30
# The service-type setting value that means "every service type".
ALL_SERVICE_TYPES = '*'
# Planning Center allows 100 requests per 20 seconds; a few at once is plenty.
PARALLEL_REQUESTS = 4


class PCOError(RuntimeError):
    """A Planning Center request failed; the message is meant for the user."""


class Client:
    def __init__(self, app_id: str, secret: str) -> None:
        token = base64.b64encode(f'{app_id}:{secret}'.encode()).decode()
        self._auth = f'Basic {token}'
        # Requests made and the slowest one, in seconds (shown with a plan's timings).
        self.requests = 0
        self.slowest = 0.0
        self._stats_lock = threading.Lock()

    def get(self, url: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        if params:
            url += ('&' if '?' in url else '?') + urllib.parse.urlencode(params)
        if not url.startswith(API):
            raise PCOError('Refusing to send Planning Center credentials outside its API')
        request = urllib.request.Request(url, headers={'Authorization': self._auth, 'Accept': 'application/json'})
        started = time.monotonic()
        with self._stats_lock:
            self.requests += 1
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403):
                raise PCOError('Planning Center refused the application ID or secret (check them in Settings)') from exc
            if exc.code == 429:
                raise PCOError('Planning Center is rate limiting requests; try again in a minute') from exc
            raise PCOError(f'Planning Center answered with HTTP {exc.code}') from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            reason = getattr(exc, 'reason', exc)
            raise PCOError(f'Could not reach Planning Center: {reason}') from exc
        except ValueError as exc:
            raise PCOError('Planning Center sent a response that is not JSON') from exc
        finally:
            with self._stats_lock:
                self.slowest = max(self.slowest, time.monotonic() - started)

    def get_all(self, url: str, params: dict[str, Any] | None = None, max_pages: int = 20) -> dict[str, list]:
        result: dict[str, list] = {'data': [], 'included': []}
        page = self.get(url, params)
        for _ in range(max_pages):
            result['data'] += page.get('data', [])
            result['included'] += page.get('included', [])
            following = (page.get('links') or {}).get('next')
            if not following:
                break
            page = self.get(following)
        return result


def norm(text: str | None) -> str:
    return ' '.join(str(text or '').lower().split())


def service_types(client: Client) -> list[dict[str, str]]:
    data = client.get_all(f'{API}/service_types', {'per_page': 100})['data']
    return [{'id': item['id'], 'name': (item.get('attributes') or {}).get('name') or ''} for item in data]


def find_service_type(client: Client, wanted: str) -> dict[str, str]:
    types = service_types(client)
    if not types:
        raise PCOError('This Planning Center account has no service types')
    if not wanted:
        return types[0]
    for item in types:
        if item['id'] == wanted or norm(item['name']) == norm(wanted):
            return item
    raise PCOError(f'Service type "{wanted}" not found. Available: ' + ', '.join(t['name'] for t in types))


def plan_date(plan: dict[str, Any]) -> str:
    return ((plan.get('attributes') or {}).get('sort_date') or '')[:10]


def plans_on(client: Client, service_type_id: str, date: dt.date) -> list[dict[str, Any]]:
    """The service type's plans on ``date``, earliest first (often none or one)."""

    after = (date - dt.timedelta(days=1)).isoformat()
    plans = client.get(f'{API}/service_types/{service_type_id}/plans',
                       {'filter': 'after', 'after': after, 'order': 'sort_date', 'per_page': 5})['data']
    return [plan for plan in plans if plan_date(plan) == date.isoformat()]


def next_plan(client: Client, service_type_id: str) -> dict[str, Any] | None:
    plans = client.get(f'{API}/service_types/{service_type_id}/plans',
                       {'filter': 'future', 'order': 'sort_date', 'per_page': 1})['data']
    return plans[0] if plans else None


def find_plan(client: Client, service_type_id: str, date: dt.date | None) -> dict[str, Any]:
    """The plan on ``date``, or the next upcoming plan when no date is given."""

    if date:
        plans = plans_on(client, service_type_id, date)
        if not plans:
            raise PCOError(f'No plan on {date.isoformat()}')
        return plans[0]
    plan = next_plan(client, service_type_id)
    if plan is None:
        raise PCOError('No upcoming plan')
    return plan


def find_plans_all_types(client: Client, types: list[dict[str, str]],
                         date: dt.date | None) -> list[tuple[dict[str, str], dict[str, Any]]]:
    """Every service type's plan on ``date``, as (service type, plan) pairs in time order.

    Without a date: the plans on the next date any service type has a plan.
    """

    if not types:
        raise PCOError('This Planning Center account has no service types')
    with ThreadPoolExecutor(max_workers=PARALLEL_REQUESTS) as pool:
        if date:
            found = list(pool.map(lambda t: [(t, plan) for plan in plans_on(client, t['id'], date)], types))
            pairs = [pair for group in found for pair in group]
            if not pairs:
                raise PCOError(f'No plan on {date.isoformat()} in any service type')
        else:
            upcoming = [(t, plan) for t, plan in zip(types, pool.map(lambda t: next_plan(client, t['id']), types)) if plan]
            if not upcoming:
                raise PCOError('No upcoming plan in any service type')
            first = min(plan_date(plan) for _, plan in upcoming)
            pairs = [(t, plan) for t, plan in upcoming if plan_date(plan) == first]
    return sorted(pairs, key=lambda pair: (pair[1].get('attributes') or {}).get('sort_date') or '')


def plan_items_for(client: Client, pairs: list[tuple[dict[str, str], dict[str, Any]]]) -> list[dict[str, list]]:
    """Items of several plans, fetched a few at a time, in the order given."""

    with ThreadPoolExecutor(max_workers=PARALLEL_REQUESTS) as pool:
        return list(pool.map(lambda pair: plan_items(client, pair[0]['id'], pair[1]['id']), pairs))


def plan_items(client: Client, service_type_id: str, plan_id: str) -> dict[str, list]:
    return client.get_all(f'{API}/service_types/{service_type_id}/plans/{plan_id}/items',
                          {'include': 'item_notes', 'per_page': 100})


def parse_groups(text: str) -> set[str]:
    return {norm(part) for part in re.split(r'[,\n;]', text or '') if norm(part)}


def leaders_from_plan(items: dict[str, list], leader_column: str = 'Leader',
                      groups: set[str] | None = None) -> dict[str, Any]:
    """Leaders in service order, each once, groups left out.

    Returns {'leaders': [{'leader', 'key', 'items': [titles]}], 'groups':
    [cells skipped as groups]}. ``key`` is the normalised leader text that
    remembered choices are stored under.
    """

    return leaders_from_plans([items], leader_column, groups)


def leaders_from_plans(plans: list[dict[str, list]], leader_column: str = 'Leader',
                       groups: set[str] | None = None) -> dict[str, Any]:
    """Like leaders_from_plan, across several plans in the order given.

    Someone who leads in more than one of them is listed once, at their first
    item, so they still get a single lower third.
    """

    groups = groups or set()
    leaders: dict[str, dict[str, Any]] = {}
    skipped: list[str] = []
    for items in plans:
        _collect_leaders(items, leader_column, groups, leaders, skipped)
    return {'leaders': list(leaders.values()), 'groups': skipped}


def _collect_leaders(items: dict[str, list], leader_column: str, groups: set[str],
                     leaders: dict[str, dict[str, Any]], skipped: list[str]) -> None:
    notes = {n['id']: n.get('attributes') or {} for n in items.get('included', []) if n.get('type') == 'ItemNote'}
    ordered = sorted(items.get('data', []), key=lambda item: (item.get('attributes') or {}).get('sequence') or 0)
    for item in ordered:
        attributes = item.get('attributes') or {}
        title = (attributes.get('title') or '').strip()
        related = ((item.get('relationships') or {}).get('item_notes') or {}).get('data') or []
        for reference in related:
            note = notes.get(reference.get('id'))
            if not note or norm(note.get('category_name')) != norm(leader_column):
                continue
            cell = ' '.join(str(note.get('content') or '').split())
            if not cell:
                continue
            key = norm(cell)
            if key in groups:
                if cell not in skipped:
                    skipped.append(cell)
                continue
            entry = leaders.setdefault(key, {'leader': cell, 'key': key, 'items': []})
            if title and title not in entry['items']:
                entry['items'].append(title)


def plan_summary(plan: dict[str, Any], service_type: dict[str, str]) -> dict[str, Any]:
    attributes = plan.get('attributes') or {}
    return {
        'id': plan.get('id'),
        'date': (attributes.get('sort_date') or '')[:10],
        'dates': attributes.get('dates') or '',
        'title': attributes.get('title') or '',
        'series': attributes.get('series_title') or '',
        'serviceType': service_type.get('name') or '',
    }
