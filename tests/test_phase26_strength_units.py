"""Tests for Phase 2.6: Gram unit strength extraction fix."""

import pytest
from drug_norm.parser import parse_name


def _strength_key(name):
    p = parse_name(name)
    return p.get("strength_key"), p.get("pattern")


# --- Intact single-unit cases (gram units now work) ---

def test_l_arginine_1g():
    """L-ARGININE TABLET ORAL 1 g -> 1g"""
    key, _ = _strength_key("L-ARGININE TABLET ORAL 1 g")
    assert key == "1g"


def test_l_arginine_5g():
    """L-ARGININE TABLET ORAL 5 g -> 5g"""
    key, _ = _strength_key("L-ARGININE TABLET ORAL 5 g")
    assert key == "5g"


def test_l_arginine_hcl_1g():
    """L-ARGININE HCL TABLET ORAL 1 g -> 1g"""
    key, _ = _strength_key("L-ARGININE HCL TABLET ORAL 1 g")
    assert key == "1g"


def test_ceftriaxone_1g():
    """CEFTRIAXONE (AS SODIUM) 1 g INJECTION, POWDER, FOR SOLUTION PARENTERAL -> 1g"""
    key, _ = _strength_key(
        "CEFTRIAXONE (AS SODIUM) 1 g INJECTION, POWDER, FOR SOLUTION PARENTERAL"
    )
    assert key == "1g"


def test_ceftriaxone_2g():
    """CEFTRIAXONE (AS SODIUM) 2 g INJECTION, POWDER, FOR SOLUTION PARENTERAL -> 2g"""
    key, _ = _strength_key(
        "CEFTRIAXONE (AS SODIUM) 2 g INJECTION, POWDER, FOR SOLUTION PARENTERAL"
    )
    assert key == "2g"


def test_cytarabine_1g():
    """CYTARABINE 1 g INJECTION, POWDER, FOR SOLUTION PARENTERAL -> 1g"""
    key, _ = _strength_key("CYTARABINE 1 g INJECTION, POWDER, FOR SOLUTION PARENTERAL")
    assert key == "1g"


def test_cytarabine_100mg():
    """CYTARABINE 100 mg INJECTION, POWDER, FOR SOLUTION PARENTERAL -> 100mg"""
    key, _ = _strength_key("CYTARABINE 100 mg INJECTION, POWDER, FOR SOLUTION PARENTERAL")
    assert key == "100mg"


def test_vitamin_d3_1000iu():
    """VITAMIN D3 1000 IU CAPSULE ORAL -> 1000IU"""
    key, _ = _strength_key("VITAMIN D3 1000 IU CAPSULE ORAL")
    assert key == "1000IU"


def test_sodium_iodide_25mci():
    """SODIUM IODIDE 25 mCi CAPSULE ORAL -> 25mCi"""
    key, _ = _strength_key("SODIUM IODIDE 25 mCi CAPSULE ORAL")
    assert key == "25mCi"


# --- Regression: existing units must still pass ---

def test_acetaminophen_500mg():
    """ACETAMINOPHEN 500 mg TABLET ORAL -> 500mg"""
    key, _ = _strength_key("ACETAMINOPHEN 500 mg TABLET ORAL")
    assert key == "500mg"


def test_bisoprolol_combo():
    """BISOPROLOL FUMARATE / HYDROCHLOROTHIAZIDE 5 mg/12.5 mg TABLET ORAL -> combo"""
    key, _ = _strength_key(
        "BISOPROLOL FUMARATE / HYDROCHLOROTHIAZIDE 5 mg/12.5 mg TABLET ORAL"
    )
    assert key == "5mg/12.5mg"


def test_acetaminophen_caffeine_asa():
    """ACETAMINOPHEN / CAFFEINE / ASA 162.5 mg/32.5 mg/325 mg TABLET ORAL -> combo"""
    key, _ = _strength_key(
        "ACETAMINOPHEN / CAFFEINE / ASA 162.5 mg/32.5 mg/325 mg TABLET ORAL"
    )
    assert key == "162.5mg/32.5mg/325mg"


# --- Edge cases ---

def test_foo_1g_500mg_combo():
    """FOO 1 g/500 mg TABLET ORAL -> combo strength tuple (1g, 500mg)"""
    key, _ = _strength_key("FOO 1 g/500 mg TABLET ORAL")
    assert key == "1g/500mg"


def test_foo_1_5g():
    """FOO 1.5 g CAPSULE ORAL -> 1.5g"""
    key, _ = _strength_key("FOO 1.5 g CAPSULE ORAL")
    assert key == "1.5g"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])