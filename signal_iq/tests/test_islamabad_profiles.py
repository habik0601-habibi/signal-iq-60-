"""Islamabad-style calibration profiles: per-profile vehicle mix and the separate profile file."""

from pathlib import Path

import pytest

from signal_iq.rl.demand import DEFAULT_PROFILES, load_profiles
from signal_iq.sumo.sumo_sim import DEFAULT_MIX, VTYPES, vtypes_xml

ISB = Path(__file__).resolve().parents[1] / "data" / "islamabad_profiles.json"


def test_islamabad_file_loads_without_the_note():
    profiles = load_profiles(str(ISB))
    assert set(profiles) == {"isb_peak", "isb_daytime", "isb_light"}
    for p in profiles.values():
        assert len(p.rates) == 4
        assert abs(sum(p.vehicle_mix.values()) - 1.0) < 1e-6


def test_default_profiles_keep_the_training_mix():
    assert all(p.vehicle_mix is None for p in DEFAULT_PROFILES.values())
    assert VTYPES == vtypes_xml(None)
    assert 'id="moto"' in VTYPES and f'probability="{DEFAULT_MIX["moto"]:g}"' in VTYPES


def test_custom_mix_is_written_and_validated():
    xml = vtypes_xml({"car": 0.6, "moto": 0.4})
    assert 'probability="0.4"' in xml and 'id="bus"' not in xml
    with pytest.raises(ValueError):
        vtypes_xml({"rickshaw": 1.0})
