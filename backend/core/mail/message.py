"""What a mail contains: ``MailMessage`` (recipients, subject, content, attachments) and ``MailContent`` (a body
built from parts - headings, paragraphs, tables of data, charts, links - rendered as plain text AND as HTML for Outlook).

    content = MailContent().add_heading("Báo cáo sản xuất 03/12").add_paragraph("Kính gửi...").add_table(rows)
    message = MailMessage(to=["an@congty.vn"], subject="Báo cáo ngày", content=content, attachments=[excel_file])
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from html import escape
from typing import Any, Final

from backend.core.base.base_dto import FileDownloadDTO

MAIL_TABLE_MAX_ROWS: Final[int] = 200  # a mail is a summary: bigger tables go into an attached Excel file
FOOTER_TEXT: Final[str] = "Email tự động từ app"  # last line of EVERY mail, followed by the app's link

_TABLE_STYLE = "border-collapse:collapse;font-family:Segoe UI,Arial,sans-serif;font-size:13px"
_CELL_STYLE = "border:1px solid #c8c8c8;padding:4px 8px"
_HEAD_STYLE = _CELL_STYLE + ";background:#f0f0f0;text-align:left"
_BODY_STYLE = "font-family:Segoe UI,Arial,sans-serif;font-size:14px;color:#222"


def _cell(value: Any) -> str:
    return "" if value is None else str(value)


@dataclass
class MailContent:
    """Ordered parts of a mail body. Every value is escaped: data can never inject HTML into the mail."""

    blocks: list[tuple[str, Any]] = field(default_factory=list)

    def add_heading(self, text: str) -> "MailContent":
        self.blocks.append(("heading", text))
        return self

    def add_paragraph(self, text: str) -> "MailContent":
        self.blocks.append(("paragraph", text))
        return self

    def add_link(self, label: str, url: str) -> "MailContent":
        self.blocks.append(("link", (label, url)))
        return self

    def add_image(self, png: bytes, alt: str = "") -> "MailContent":
        """A PNG picture shown inside the mail (not as an attachment), e.g. a chart drawn by the app."""
        self.blocks.append(("image", (f"img{len(self.images) + 1}", png, alt)))
        return self

    def add_chart(
        self, rows: Sequence[Mapping[str, Any]], *, x: str, y: str | Sequence[str], kind: str = "bar", title: str = ""
    ) -> "MailContent":
        """A bar / line chart of ``rows`` drawn into the mail (``y``: one column or several series)."""
        from backend.core.mail.chart import chart_png  # matplotlib is loaded only by apps that mail a chart

        return self.add_image(chart_png(rows, x=x, y=y, kind=kind, title=title), alt=title or "Biểu đồ")

    @property
    def images(self) -> list[tuple[str, bytes]]:
        """``(content id, png)`` of every picture, in order."""
        return [(value[0], value[1]) for kind, value in self.blocks if kind == "image"]

    def add_table(self, rows: Sequence[Mapping[str, Any]], max_rows: int = MAIL_TABLE_MAX_ROWS) -> "MailContent":
        """A table from rows (list of dicts, columns = keys of the first row). At most ``MAIL_TABLE_MAX_ROWS`` rows
        are written, followed by how many were left out: attach the full data as an Excel file instead."""
        shown = list(rows[: min(max_rows, MAIL_TABLE_MAX_ROWS)])
        headers = [str(key) for key in shown[0]] if shown else []
        cells = [[_cell(row.get(header)) for header in headers] for row in shown]
        self.blocks.append(("table", (headers, cells, len(rows) - len(shown))))
        return self

    def to_text(self) -> str:
        parts: list[str] = []
        for kind, value in self.blocks:
            if kind == "heading":
                parts.append(str(value).upper())
            elif kind == "paragraph":
                parts.append(str(value))
            elif kind == "link":
                parts.append(f"{value[0]}: {value[1]}")
            elif kind == "image":
                parts.append(f"[Hình: {value[2] or 'biểu đồ'} - xem trong bản HTML của email]")
            else:
                headers, cells, hidden = value
                lines = [" | ".join(line) for line in ([headers, *cells] if headers else [])]
                parts.append("\n".join([*lines, *([_more_rows(hidden)] if hidden else [])]))
        return "\n\n".join(parts)

    def to_html(self) -> str:
        parts: list[str] = []
        for kind, value in self.blocks:
            if kind == "heading":
                parts.append(f'<h3 style="margin:16px 0 8px">{escape(str(value))}</h3>')
            elif kind == "paragraph":
                parts.append(f"<p>{escape(str(value)).replace(chr(10), '<br>')}</p>")
            elif kind == "link":
                parts.append(f'<p><a href="{escape(value[1], quote=True)}">{escape(value[0])}</a></p>')
            elif kind == "image":
                alt = escape(value[2], quote=True)
                parts.append(f'<p><img src="cid:{value[0]}" alt="{alt}" style="max-width:100%"></p>')
            else:
                headers, cells, hidden = value
                head = "".join(f'<th style="{_HEAD_STYLE}">{escape(h)}</th>' for h in headers)
                body = "".join(
                    "<tr>" + "".join(f'<td style="{_CELL_STYLE}">{escape(c)}</td>' for c in line) + "</tr>"
                    for line in cells
                )
                parts.append(f'<table style="{_TABLE_STYLE}"><tr>{head}</tr>{body}</table>')
                if hidden:
                    parts.append(f"<p><i>{escape(_more_rows(hidden))}</i></p>")
        return "".join(parts)


def _more_rows(hidden: int) -> str:
    return f"... còn {hidden} dòng nữa, xem đầy đủ trong ứng dụng hoặc file đính kèm."


@dataclass(frozen=True)
class MailMessage:
    """One mail. ``content`` is plain text (``str``) or a ``MailContent`` (sent as text + HTML).
    The sender and the last line "Email tự động từ app <link>" are added by the framework, never by the feature."""

    to: Sequence[str] | str
    subject: str
    content: MailContent | str = ""
    cc: Sequence[str] = ()
    bcc: Sequence[str] = ()
    attachments: Sequence[FileDownloadDTO] = ()

    @property
    def recipients(self) -> list[str]:
        return [a for group in (self.to, self.cc, self.bcc) for a in ([group] if isinstance(group, str) else group)]


def text_with_footer(content: MailContent | str, app_url: str) -> str:
    text = content if isinstance(content, str) else content.to_text()
    return f"{text.rstrip()}\n\n{FOOTER_TEXT} {app_url}".lstrip()


def html_with_footer(content: MailContent, app_url: str) -> str:
    link = escape(app_url, quote=True)
    footer = f'<p style="color:#666;font-size:12px">{FOOTER_TEXT} <a href="{link}">{escape(app_url)}</a></p>'
    return f'<html><body style="{_BODY_STYLE}">{content.to_html()}{footer}</body></html>'
