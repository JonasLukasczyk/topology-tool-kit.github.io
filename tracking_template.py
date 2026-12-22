#!/usr/bin/env python3
"""Generate a static HTML tracking-approaches page from a BibTeX JSON file.

Usage:
    python tracking_template.py tracking_template.html tracking_data.json

The generated page is written to ./tracking.html. An optional third argument
can be used to choose a different output path.
"""

from __future__ import annotations

import html
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any


HEADER_RE = re.compile(r"@\s*[A-Za-z]+\s*([{(])\s*([^,\s]+)\s*,")
FIELD_NAME_RE = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")


# JSON indices 4-8 describe the five tracking-framework stages.
# Index 9 is a numeric ordering field, not a stage indicator.
# Material Symbols Rounded, filled variants (Google; Apache License 2.0).
# Icon path data uses the Material Symbols viewBox: 0 -960 960 960.
# JSON indices 4-8 map to these five stages, in this order.
STAGES = (
    (
        "Feature characterization",
        "feature-characterization",
        "M440-91 160-252q-19-11-29.5-29T120-321v-318q0-22 10.5-40t29.5-29l280-161q19-11 40-11t40 11l280 161q19 11 29.5 29t10.5 40v318q0 22-10.5 40T800-252L520-91q-19 11-40 11t-40-11Zm0-366v274l40 23 40-23v-274l240-139v-42l-43-25-237 137-237-137-43 25v42l240 139Z",
    ),
    (
        "Similarity computation",
        "similarity-computation",
        "M400-120H200q-33 0-56.5-23.5T120-200v-560q0-33 23.5-56.5T200-840h200v-40q0-17 11.5-28.5T440-920q17 0 28.5 11.5T480-880v800q0 17-11.5 28.5T440-40q-17 0-28.5-11.5T400-80v-40ZM200-240h200v-240L200-240Zm360 120v-360l200 240v-520H560v-80h200q33 0 56.5 23.5T840-760v560q0 33-23.5 56.5T760-120H560Z",
    ),
    (
        "Correspondence assignment",
        "correspondence-assignment",
        "M280-80q-50 0-85-35t-35-85q0-39 22.5-70t57.5-43v-334q-35-12-57.5-43T160-760q0-50 35-85t85-35q50 0 85 35t35 85q0 39-22.5 70T320-647v167q25-19 55.5-29.5T440-520h80q50 0 85-35t35-85v-7q-35-12-57.5-43T560-760q0-50 35-85t85-35q50 0 85 35t35 85q0 39-22.5 70T720-647v7q0 83-58.5 141.5T520-440h-80q-50 0-85 35t-35 85v7q35 12 57.5 43t22.5 70q0 50-35 85t-85 35Z",
    ),
    (
        "Visualization",
        "visualization",
        "M480-320q75 0 127.5-52.5T660-500q0-75-52.5-127.5T480-680q-75 0-127.5 52.5T300-500q0 75 52.5 127.5T480-320Zm0-72q-45 0-76.5-31.5T372-500q0-45 31.5-76.5T480-608q45 0 76.5 31.5T588-500q0 45-31.5 76.5T480-392Zm0 192q-134 0-244.5-72T61-462q-5-9-7.5-18.5T51-500q0-10 2.5-19.5T61-538q64-118 174.5-190T480-800q134 0 244.5 72T899-538q5 9 7.5 18.5T909-500q0 10-2.5 19.5T899-462q-64 118-174.5 190T480-200Zm0-300Zm0 220q113 0 207.5-59.5T832-500q-50-101-144.5-160.5T480-720q-113 0-207.5 59.5T128-500q50 101 144.5 160.5T480-280Z",
    ),
    (
        "Workflow",
        "workflow",
        "M222-540q-12-5-22.5-10.5T178-564l-29 9q-13 4-25.5-1T104-572l-8-14q-7-12-5-26t13-23l22-19q-2-13-2-26t2-26l-22-19q-11-9-13-22.5t5-25.5l9-15q7-11 19-16t25-1l29 9q11-8 21.5-13.5T222-820l6-29q3-14 13.5-22.5T266-880h16q14 0 24.5 9t13.5 23l6 28q12 5 22.5 10.5T370-796l29-9q13-4 25.5 1t19.5 16l8 14q7 12 5 26t-13 23l-22 19q2 13 2 26t-2 26l22 19q11 9 13 22.5t-5 25.5l-9 15q-7 11-19 16t-25 1l-29-9q-11 8-21.5 13.5T326-540l-6 29q-3 14-13.5 22.5T282-480h-16q-14 0-24.5-9T228-512l-6-28Zm52-60q33 0 56.5-23.5T354-680q0-33-23.5-56.5T274-760q-33 0-56.5 23.5T194-680q0 33 23.5 56.5T274-600Zm300 476q-17-6-31.5-14.5T514-158l-38 12q-18 6-36-.5T412-170l-11-19q-10-17-7-36.5t18-32.5l30-26q-2-18-2-36t2-36l-30-27q-15-13-18-32t7-36l11-19q10-17 28-23.5t36-.5l38 12q14-11 28.5-19.5T574-516l9-41q4-19 18.5-31t34.5-12h24q20 0 34.5 12t18.5 31l9 41q17 6 31.5 14.5T782-482l38-12q18-6 36 .5t28 23.5l11 19q10 17 7 36.5T884-382l-30 26q2 18 2 36t-2 36l30 27q15 13 18 32t-7 36l-11 19q-10 17-28 23.5t-36 .5l-38-12q-14 11-28.5 19.5T722-124l-9 41q-4 19-18.5 31T660-40h-24q-20 0-34.5-12T583-83l-9-41Zm74-76q50 0 85-35t35-85q0-50-35-85t-85-35q-50 0-85 35t-35 85q0 50 35 85t85 35Z",
    ),
)



def _read_bibtex_fields(entry: str | None) -> dict[str, str]:
    """Read simple BibTeX fields, respecting nested braces and quoted values."""
    if not isinstance(entry, str) or not entry.strip():
        return {}

    header = HEADER_RE.search(entry)
    if not header:
        return {}

    fields: dict[str, str] = {}
    i = header.end()
    n = len(entry)

    while i < n:
        # Skip whitespace and field-separating commas.
        while i < n and (entry[i].isspace() or entry[i] == ','):
            i += 1

        # End of the enclosing BibTeX entry.
        if i >= n or entry[i] in '})':
            break

        name_match = FIELD_NAME_RE.match(entry, i)
        if not name_match:
            # Skip unrecognized syntax until the next field separator.
            while i < n and entry[i] not in ',})':
                i += 1
            continue

        field_name = name_match.group(0).lower()
        i = name_match.end()

        while i < n and entry[i].isspace():
            i += 1

        if i >= n or entry[i] != '=':
            while i < n and entry[i] not in ',})':
                i += 1
            continue

        i += 1
        while i < n and entry[i].isspace():
            i += 1

        value_start = i
        brace_depth = 0
        in_quotes = False
        escaped = False

        while i < n:
            char = entry[i]

            if escaped:
                escaped = False
                i += 1
                continue

            if char == '\\':
                escaped = True
                i += 1
                continue

            if char == '"':
                in_quotes = not in_quotes
                i += 1
                continue

            if not in_quotes:
                if char == '{':
                    brace_depth += 1
                elif char == '}':
                    if brace_depth > 0:
                        brace_depth -= 1
                    else:
                        # This is the outer entry's closing delimiter.
                        break
                elif char == ',' and brace_depth == 0:
                    break

            i += 1

        raw_value = entry[value_start:i].strip()
        fields[field_name] = _clean_bibtex_value(raw_value)

        # Skip the comma, if present, before the next field.
        if i < n and entry[i] == ',':
            i += 1
        elif i < n and entry[i] == '}':
            break

    return fields


def _clean_bibtex_value(value: str) -> str:
    """Convert common BibTeX/LaTeX text conventions into readable text."""
    value = value.strip()

    # Remove one pair of outer braces or quotation marks.
    if len(value) >= 2 and value[0] == '{' and value[-1] == '}':
        value = value[1:-1]
    elif len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        value = value[1:-1]

    # Decode common LaTeX accent commands, e.g. {\\'e}, {\\"o}.
    combining_accents = {
        '"': '\u0308', "'": '\u0301', '`': '\u0300', '^': '\u0302',
        '~': '\u0303', '=': '\u0304', '.': '\u0307',
        'c': '\u0327', 'v': '\u030c', 'u': '\u0306', 'H': '\u030b',
    }

    accent_pattern = re.compile(r"\\([\"'`^~=\.uvHc])\s*\{?([A-Za-z])\}?")

    def replace_accent(match: re.Match[str]) -> str:
        accent = combining_accents[match.group(1)]
        return unicodedata.normalize('NFC', match.group(2) + accent)

    value = accent_pattern.sub(replace_accent, value)

    latex_replacements = {
        r'\&': '&', r'\%': '%', r'\_': '_', r'\#': '#',
        r'\$': '$', r'\{': '{', r'\}': '}',
        r'\ss': 'ß', r'\ae': 'æ', r'\AE': 'Æ',
        r'\oe': 'œ', r'\OE': 'Œ', r'\aa': 'å', r'\AA': 'Å',
    }
    for source, replacement in latex_replacements.items():
        value = value.replace(source, replacement)

    # Braces remaining at this point are BibTeX capitalization groups.
    value = value.replace('{', '').replace('}', '')
    value = value.replace('~', ' ')
    value = value.replace('---', '—').replace('--', '–')
    value = re.sub(r'\s+', ' ', value).strip()
    return value


def _publication_details(fields: dict[str, str]) -> str:
    """Build a concise third line from venue and publication metadata."""
    venue_keys = ('journal', 'booktitle', 'howpublished', 'series', 'school', 'institution')
    venue = next((fields[key] for key in venue_keys if fields.get(key)), '')

    details: list[str] = []
    if venue:
        details.append(venue)

    if fields.get('volume'):
        volume = f"vol. {fields['volume']}"
        if fields.get('number'):
            volume += f", no. {fields['number']}"
        details.append(volume)
    elif fields.get('number'):
        details.append(f"no. {fields['number']}")

    if fields.get('pages'):
        details.append(f"pp. {fields['pages']}")

    for key in ('publisher', 'organization'):
        value = fields.get(key, '')
        if value and value not in details:
            details.append(value)

    if fields.get('year'):
        details.append(fields['year'])

    if not details and fields.get('note'):
        details.append(fields['note'])

    return ', '.join(details) if details else 'Publication details unavailable.'


def _stage_icons_html(record: list[Any]) -> str:
    # Render all five stage icons, highlighting stages marked with 'x'.
    icons: list[str] = []

    for offset, (label, css_name, path_data) in enumerate(STAGES):
        data_index = 4 + offset
        value = record[data_index] if len(record) > data_index else ""
        active = str(value).strip().lower() == "x"
        state_class = "is-active" if active else "is-inactive"
        state_label = "included" if active else "not included"

        icons.append(
            f'''            <span class="tracking-stage {css_name} {state_class}"
                  role="img"
                  aria-label="{html.escape(label)}: {state_label}"
                  title="{html.escape(label)}">
              <svg viewBox="0 -960 960 960" fill="currentColor"
                   aria-hidden="true" focusable="false">
                <path d="{path_data}" fill="currentColor"/>
              </svg>
            </span>'''
        )

    return "\n".join(icons)


def _record_to_html(record: Any, position: int) -> str:
    if not isinstance(record, list):
        raise ValueError(f"Tracking record {position + 1} is not a JSON array")

    # Data schema: index 3 = implemented in the framework;
    # indices 4-8 = characterization, similarity, correspondence,
    # visualization, and workflow; index 10 = clean title;
    # index 1 = author-summary fallback; index 12 = BibTeX entry.
    status_value = record[3] if len(record) > 3 else ""
    implemented = str(status_value).strip().lower() == "x"

    author_fallback = str(record[1]).strip() if len(record) > 1 and record[1] else ""
    title_fallback = str(record[10]).strip() if len(record) > 10 and record[10] else ""
    bibtex = record[12] if len(record) > 12 else None

    fields = _read_bibtex_fields(bibtex)
    title = fields.get("title") or title_fallback or "Untitled tracking approach"
    authors = fields.get("author") or author_fallback or "Authors not specified."
    publication = _publication_details(fields)

    status_class = "implemented" if implemented else "missing"
    status_symbol = "✓" if implemented else "○"
    status_label = "Implemented" if implemented else "Not implemented"
    stages_html = _stage_icons_html(record)

    return f'''        <li class="tracking-item {status_class}">
          <span class="tracking-status" role="img" aria-label="{status_label}" title="{status_label}">{status_symbol}</span>
          <div class="tracking-paper">
            <div class="tracking-title"><strong>{html.escape(title)}</strong></div>
            <div class="tracking-authors"><em>{html.escape(authors)}</em></div>
            <div class="tracking-publication">{html.escape(publication)}</div>
          </div>
          <div class="tracking-stages" role="group" aria-label="Framework stages">
{stages_html}
          </div>
        </li>'''


def generate_page(template_path: Path, data_path: Path, output_path: Path) -> int:
    template = template_path.read_text(encoding='utf-8')
    data = json.loads(data_path.read_text(encoding='utf-8'))

    if not isinstance(data, list):
        raise ValueError('Expected the JSON file to contain a list of tracking approaches.')

    placeholder = '{{TRACKING_LIST}}'
    if placeholder not in template:
        raise ValueError(f"Template does not contain the required placeholder: {placeholder}")

    list_items = '\n'.join(
        _record_to_html(record, index)
        for index, record in enumerate(data)
    )

    page = template.replace(placeholder, list_items)
    output_path.write_text(page, encoding='utf-8')

    return len(data)


def main(argv: list[str]) -> int:
    if len(argv) not in (3, 4):
        print(
            'Usage: python tracking_template.py tracking_template.html '
            'tracking_data.json [output.html]',
            file=sys.stderr,
        )
        return 2

    template_path = Path(argv[1])
    data_path = Path(argv[2])
    output_path = Path(argv[3]) if len(argv) == 4 else Path('tracking.html')

    try:
        count = generate_page(template_path, data_path, output_path)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 1

    print(f'Generated {output_path} with {count} tracking approaches.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv))
