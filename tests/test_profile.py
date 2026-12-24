import pytest

from spotify_profile import ProfileError, parse_profile


def test_parse_profile_url():
    profile = parse_profile("https://open.spotify.com/user/31abcDEF123?si=demo")
    assert profile.user_id == "31abcDEF123"
    assert profile.url == "https://open.spotify.com/user/31abcDEF123"


def test_parse_spotify_uri():
    profile = parse_profile("spotify:user:abc123")
    assert profile.user_id == "abc123"


@pytest.mark.parametrize("value", ["", "https://open.spotify.com/track/123", "https://example.com/user/123"])
def test_reject_invalid_profile(value):
    with pytest.raises(ProfileError):
        parse_profile(value)
