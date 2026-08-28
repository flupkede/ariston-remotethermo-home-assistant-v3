"""Unit tests for the holiday select option mapping (const.py helpers)."""

import asyncio
import sys
from pathlib import Path
from unittest.mock import patch

CLONE_ROOT = Path(__file__).resolve().parent.parent
if str(CLONE_ROOT) not in sys.path:
    sys.path.insert(0, str(CLONE_ROOT))

from custom_components.ariston.const import (  # noqa: E402
    HOLIDAY_DURATION_OPTIONS,
    HOLIDAY_SELECT_OFF,
    holiday_current_option,
    holiday_select_option,
)
from homeassistant.util import dt as dt_util  # noqa: E402


class _Device:
    def __init__(self, holiday_until=None) -> None:
        self.data = {"holidayUntil": holiday_until} if holiday_until else {}
        self.calls: list = []

    async def async_set_velis_holiday(self, value) -> None:
        self.calls.append(value)


class _Entity:
    def __init__(self, device) -> None:
        self.device = device


def _iso(days: int) -> str:
    from datetime import timedelta

    return (dt_util.now().date() + timedelta(days=days)).isoformat()


def test_current_option_off_when_no_holiday():
    entity = _Entity(_Device(None))
    assert holiday_current_option(entity) == HOLIDAY_SELECT_OFF


def test_current_option_matches_bucket():
    for label, days in HOLIDAY_DURATION_OPTIONS.items():
        entity = _Entity(_Device(_iso(days)))
        assert holiday_current_option(entity) == label, label


def test_current_option_none_for_odd_date():
    entity = _Entity(_Device(_iso(5)))  # geen bucket
    assert holiday_current_option(entity) is None


def test_current_option_off_for_past_date():
    from datetime import timedelta

    past = (dt_util.now().date() - timedelta(days=1)).isoformat()
    entity = _Entity(_Device(past))
    assert holiday_current_option(entity) == HOLIDAY_SELECT_OFF


def test_select_option_week_sets_date():
    from datetime import timedelta

    device = _Device()
    entity = _Entity(device)
    asyncio.run(holiday_select_option(entity, "1 week"))
    assert device.calls == [
        dt_util.now().date() + timedelta(days=HOLIDAY_DURATION_OPTIONS["1 week"])
    ]


def test_select_option_off_cancels():
    device = _Device("2026-08-30T00:00:00")
    entity = _Entity(device)
    asyncio.run(holiday_select_option(entity, HOLIDAY_SELECT_OFF))
    assert device.calls == [None]


def test_select_option_unknown_raises():
    device = _Device()
    entity = _Entity(device)
    try:
        asyncio.run(holiday_select_option(entity, "42 dagen"))
    except ValueError:
        pass
    else:
        raise AssertionError("ValueError verwacht")
    assert device.calls == []
