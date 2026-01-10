"""Генерация коротких URL-безопасных кодов."""

from nanoid import generate

# URL-безопасный алфавит без визуально похожих символов (0/O, 1/l/I).
ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz"


def generate_code(length: int = 7) -> str:
    """Сгенерировать случайный код заданной длины."""
    return generate(ALPHABET, length)
