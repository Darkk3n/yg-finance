from app.security.codes import hash_code, new_invite_token, normalize_code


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
