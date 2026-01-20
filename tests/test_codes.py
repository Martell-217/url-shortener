from app.services.codes import ALPHABET, generate_code


def test_generate_code_length():
    assert len(generate_code(7)) == 7
    assert len(generate_code(10)) == 10


def test_generate_code_alphabet():
    code = generate_code(12)
    assert all(ch in ALPHABET for ch in code)


def test_generate_code_is_random():
    codes = {generate_code(8) for _ in range(1000)}
    # Коллизии при 1000 генерациях практически невозможны.
    assert len(codes) == 1000
