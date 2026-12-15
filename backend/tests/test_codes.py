import re

from app.security.codes import (
    code_matches,
    hash_code,
    new_invite_token,
    new_recovery_code,
    normalize_code,
)


def test_normalize_ignores_case_dashes_and_spaces() -> None:
    assert normalize_code(" ABCD-1234 ") == "abcd1234"
    assert normalize_code("abcd 1234") == "abcd1234"


def test_hash_is_the_same_for_equivalent_codes() -> None:
    assert hash_code("ABCD-1234") == hash_code("abcd1234")


def test_hash_differs_for_different_codes() -> None:
    assert hash_code("abcd1234") != hash_code("abcd1235")


def test_hash_is_not_the_code_itself() -> None:
    assert b"abcd1234" not in hash_code("abcd1234")


def test_invite_tokens_are_random_and_url_safe() -> None:
    tokens = {new_invite_token() for _ in range(100)}
    assert len(tokens) == 100
    assert all(len(token) == 32 and token.isalnum() and token.islower() for token in tokens)


def test_recovery_codes_have_no_look_alike_characters() -> None:
    codes = {new_recovery_code() for _ in range(200)}
    assert len(codes) == 200
    for code in codes:
        # Raw string (r"..."): backslashes are not escapes, handy for regular expressions.
        assert re.fullmatch(r"[a-z2-9]{4}-[a-z2-9]{4}", code), code
        assert not set(code) & set("0o1li")


def test_code_matches_its_hash_however_it_is_typed() -> None:
    code = new_recovery_code()
    assert code_matches(code.upper().replace("-", " "), hash_code(code))
    assert not code_matches("aaaa-aaaa", hash_code(code))
