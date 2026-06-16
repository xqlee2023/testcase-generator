#!/usr/bin/env python3
"""
Parse requirement documents and extract structured information for test case generation.
"""

import json
import re
import sys
from pathlib import Path


SECTION_HEADING_RE = re.compile(r'^#{1,4}[ \t]+(.+)$')
ACCEPTANCE_LABELS = re.compile(
    r'(?:验收|acceptance[ \t]*criterion|acceptance[ \t]*criteria|AC:|given|when|then)',
    re.IGNORECASE,
)
PRECONDITION_LABELS = re.compile(
    r'(?:前置条件|前提条件|precondition|pre-condition|prerequisite|before|setup)',
    re.IGNORECASE,
)
MODULE_LABELS = re.compile(
    r'(?:所属模块|模块|module|function[ \t]*module|业务模块)',
    re.IGNORECASE,
)
IS_HEADING_RE = re.compile(r'^\d+[.\u3001\)][ \t]+')
IS_CAPS_RE = re.compile(r'^[A-Z][^\u3002\uff01\uff1f\n]{2,40}$')
MODULE_VALUE_RE = re.compile(r'^[^:\uff1a]*[:\uff1a][ \t]*')
PATH_HEADING_RE = re.compile(r'^#{1,4}[ \t]+')


def parse_markdown(text):
    """Parse structured Markdown requirement document."""
    items = []
    lines = text.split('\n')
    current_section = None
    current_desc_lines = []
    buffer = {}

    for line in lines:
        m = SECTION_HEADING_RE.match(line)
        if m:
            if current_section:
                buffer['description'] = '\n'.join(current_desc_lines).strip()
                _extract_metadata(buffer)
                if buffer.get('title'):
                    items.append(buffer)
            current_section = m.group(1).strip()
            current_desc_lines = []
            buffer = {
                'title': current_section,
                'module': '',
                'type': 'functional',
                'preconditions': '',
                'acceptance_criteria': '',
            }
        else:
            if current_section:
                current_desc_lines.append(line)

    if current_section and buffer.get('title'):
        buffer['description'] = '\n'.join(current_desc_lines).strip()
        _extract_metadata(buffer)
        items.append(buffer)

    return items


def parse_plain_text(text):
    """Parse plain text requirement."""
    items = []
    lines = text.split('\n')
    buffer = None
    buf_lines = []

    def _flush():
        nonlocal buffer, buf_lines
        if buffer:
            buffer['description'] = '\n'.join(buf_lines).strip()
            _extract_metadata(buffer)
            if buffer.get('title'):
                items.append(buffer)
        buffer = None
        buf_lines = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        is_heading = (
            IS_HEADING_RE.match(stripped)
            or IS_CAPS_RE.match(stripped)
            or (stripped.isupper() and len(stripped) > 3 and len(stripped) < 60)
        )
        if is_heading:
            _flush()
            buffer = {
                'title': IS_HEADING_RE.sub('', stripped),
                'module': '',
                'type': 'functional',
                'preconditions': '',
                'acceptance_criteria': '',
            }
            buf_lines = []
        else:
            if buffer is None:
                buffer = {
                    'title': stripped[:60],
                    'module': '',
                    'type': 'functional',
                    'preconditions': '',
                    'acceptance_criteria': '',
                }
            buf_lines.append(stripped)

    _flush()
    return items


def _extract_metadata(buffer):
    """Extract metadata from description."""
    desc = buffer.get('description', '')
    lines = desc.split('\n')

    ac_lines = []
    pc_lines = []
    module_value = ''

    in_ac = False
    in_pc = False

    for line in lines:
        stripped = line.strip()

        if ACCEPTANCE_LABELS.match(stripped) and len(stripped) < 60:
            in_ac = True
            in_pc = False
            ac_lines.append(stripped)
            continue

        if PRECONDITION_LABELS.match(stripped) and len(stripped) < 60:
            in_pc = True
            in_ac = False
            pc_lines.append(stripped)
            continue

        if MODULE_LABELS.match(stripped):
            module_value = MODULE_VALUE_RE.sub('', stripped).strip()
            continue

        if in_ac:
            if stripped and not PATH_HEADING_RE.match(line):
                ac_lines.append(stripped)
            else:
                in_ac = False
        elif in_pc:
            if stripped and not PATH_HEADING_RE.match(line):
                pc_lines.append(stripped)
            else:
                in_pc = False

    if ac_lines:
        buffer['acceptance_criteria'] = '\n'.join(ac_lines)
    if pc_lines:
        buffer['preconditions'] = '\n'.join(pc_lines)
    if module_value:
        buffer['module'] = module_value


def parse_requirement(file_path):
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Requirement file not found: {file_path}")

    text = path.read_text(encoding='utf-8')

    items = parse_markdown(text) if path.suffix.lower() == '.md' else parse_plain_text(text)

    KEYWORDS_MAP = {
        'ui': ['ui', '界面', '展示', '显示', '页面', 'layout'],
        'performance': ['性能', 'performance', '并发', '压力', '响应时间'],
        'security': ['安全', 'security', '权限', '认证', '鉴权', '加密'],
        'compatibility': ['兼容', 'compatibility', '浏览器', 'browser', '移动', 'mobile'],
    }

    for item in items:
        desc = (item.get('description', '') + item.get('title', '')).lower()
        for rtype, keywords in KEYWORDS_MAP.items():
            if any(k in desc for k in keywords):
                item['type'] = item.get('type', '') or rtype

    return items


def main():
    if len(sys.argv) < 2:
        print("Usage: parse_requirement.py <requirement_file> [--json]")
        sys.exit(1)

    items = parse_requirement(sys.argv[1])

    if '--json' in sys.argv:
        print(json.dumps(items, ensure_ascii=False, indent=2))
    else:
        print(f"Parsed {len(items)} requirement items:")
        for i, item in enumerate(items, 1):
            print(f"  {i}. [{item['type']}] {item['title']}  (module: {item['module']})")


if __name__ == '__main__':
    main()
