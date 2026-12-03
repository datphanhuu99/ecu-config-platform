from typing import Optional

FREE_TEXT_DELIMITER = b"\r\n"


def encode_free_text(text: str) -> bytes:
    """Encode free-style text as UTF-8 ending with a single CRLF terminator."""
    if text.endswith("\r\n"):
        wire_text = text
    elif text.endswith(("\r", "\n")):
        wire_text = text[:-1] + "\r\n"
    else:
        wire_text = text + "\r\n"
    return wire_text.encode("utf-8")


def decode_free_text(frame: bytes) -> Optional[str]:
    """
    Decode a CRLF-terminated free-style text line.

    Returns None when the bytes are not a non-empty printable UTF-8 line so
    binary COBS frames that happen to contain 0x0D 0x0A are not split or
    misclassified as free text.
    """
    if not frame.endswith(FREE_TEXT_DELIMITER):
        return None

    body = frame[:-len(FREE_TEXT_DELIMITER)].lstrip(b"\r\n")
    if not body:
        return None

    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError:
        return None

    if not all(ch == "\t" or ch.isprintable() for ch in text):
        return None

    return text
