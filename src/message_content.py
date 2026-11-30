import hashlib
from html.parser import HTMLParser


class HTMLTextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def get_text(self):
        return " ".join(self.parts)


def decode_part(part):
    payload = part.get_payload(decode=True)

    if payload is None:
        raw = part.get_payload()
        if isinstance(raw, str):
            return raw
        return ""

    charset = part.get_content_charset() or "utf-8"

    try:
        return payload.decode(charset, errors="replace")
    except (LookupError, UnicodeDecodeError):
        return payload.decode("utf-8", errors="replace")


def extract_body(message):
    plain_parts = []
    html_parts = []

    for part in message.walk():
        if part.is_multipart():
            continue

        disposition = part.get_content_disposition()

        if disposition == "attachment" or part.get_filename():
            continue

        content_type = part.get_content_type()
        text = decode_part(part)

        if content_type == "text/plain":
            plain_parts.append(text)
        elif content_type == "text/html":
            html_parts.append(text)

    if plain_parts:
        body = "\n".join(plain_parts)
    elif html_parts:
        parser = HTMLTextExtractor()
        parser.feed("\n".join(html_parts))
        body = parser.get_text()
    else:
        body = ""

    body = body.replace("\r\n", "\n").replace("\r", "\n")
    return body.strip()


def body_hash(message):
    body = extract_body(message)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()
