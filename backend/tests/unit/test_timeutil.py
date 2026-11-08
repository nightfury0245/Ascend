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


def test_database_password_with_url_special_characters():
    """A generated password like 'abc@0245' must not turn into the host name (seen on the first deploy)."""
    from app.core.config import Settings
    s = Settings(database_url="postgresql+psycopg://player@db:5432/player", database_password="x@y:z/w#0245%")
    url = s.sqlalchemy_url()
    assert (url.host, url.port, url.username, url.password, url.database) == ("db", 5432, "player", "x@y:z/w#0245%", "player")
    assert Settings(database_url="postgresql+psycopg://u:p@h/d").sqlalchemy_url().password == "p"
