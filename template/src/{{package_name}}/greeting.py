"""Example logic. Replace it with your own."""


def greet(name: str) -> str:
    """Return a one-line greeting. Extra whitespace in the name is removed."""
    return f"Hello, {' '.join(name.split()) or 'stranger'}!"
