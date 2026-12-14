"""Bound multipart reads without adding a multipart runtime dependency."""
from email import policy
from email.parser import BytesParser

from glossary_agent import GlossaryError, MAX_FILES, MAX_FILE_BYTES


async def read_pdf_uploads(request, *, with_settings=False):
    header = request.headers.get("content-type", "")
    if not header.lower().startswith("multipart/form-data;") or "\r" in header or "\n" in header:
        raise GlossaryError(400, "invalid_upload", "Upload PDFs using the files field.")
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_FILES * MAX_FILE_BYTES + 65536:
            raise GlossaryError(413, "upload_too_large", "The PDF upload exceeds the size limit.")
        body.extend(chunk)
    try:
        message = BytesParser(policy=policy.default).parsebytes(
            b"Content-Type: " + header.encode("ascii") + b"\r\n\r\n" + body
        )
        if not message.is_multipart() or message.defects:
            raise ValueError
        files = []
        settings = None
        for part in message.iter_parts():
            name = part.get_filename()
            field = part.get_param("name", header="content-disposition")
            if with_settings and field == "settings" and not part.is_multipart() and not name:
                if settings is not None:
                    raise ValueError
                settings = part.get_payload(decode=True)
                if len(settings) > 4096:
                    raise ValueError
                continue
            if (not name or field != "files"
                    or part.is_multipart() or part.get("Content-Transfer-Encoding")):
                raise ValueError
            files.append((name, part.get_payload(decode=True)))
        return (files, settings) if with_settings else files
    except (ValueError, TypeError):
        raise GlossaryError(400, "invalid_upload", "Upload PDFs using the files field.") from None

