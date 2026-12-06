import argparse
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[1] / "skills" / "jyotish-horoscope"
sys.path.insert(0, str(SKILL / "scripts"))

ELENA = dict(name="Елена Смирнова", gender="female", date="1991-06-18", time="14:25", tz="Europe/Moscow",
             lat=55.7558, lon=37.6173, place="Москва, Россия", confidence="A", ref_date="2026-12-06")


def make_args(**overrides) -> argparse.Namespace:
    return argparse.Namespace(**{**ELENA, **overrides})


@pytest.fixture(scope="session")
def skill_root() -> Path:
    return SKILL


@pytest.fixture(scope="session")
def elena():
    from calculate_chart_swisseph import calculate_chart
    return calculate_chart(make_args())


@pytest.fixture(scope="session")
def elena_c():
    from calculate_chart_swisseph import calculate_chart
    return calculate_chart(make_args(confidence="C"))
