import pytest

from app.core.timeutil import zone
from app.domain.errors import ValidationFailed


@pytest.mark.parametrize("tz", ["Asia/Kolkata", "Asia/Calcutta", "Europe/London", "UTC", "America/Argentina/Buenos_Aires"])
def test_accepts_canonical_and_legacy_iana_names(tz):
    # Browsers still report legacy aliases such as Asia/Calcutta; they must be accepted.
    assert zone(tz) is not None


@pytest.mark.parametrize("tz", ["Mars/Olympus", "", "../etc/passwd"])
def test_rejects_unknown_zones(tz):
    with pytest.raises(ValidationFailed):
        zone(tz)
