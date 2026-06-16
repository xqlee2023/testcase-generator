#!/usr/bin/env python3
"""
Export test cases to XMind (.xmind) format.

XMind files are ZIP archives containing XML content.
This creates a valid XMind 8+ compatible file with a mind map
organized by module -> priority -> test cases.
"""

import json
import sys
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime
from pathlib import Path
from xml.dom import minidom


def _make_element(tag: str, text: str = '', attrs: dict = None) -> ET.Element:
    """Create an XML element with optional text and attributes."""
    el = ET.Element(tag, attrib=attrs or {})
    if text:
        el.text = text
    return el


def _make_topic(title: str, children: list[ET.Element] = None) -> ET.Element:
    """Create a topic element for the mind map."""
    topic = ET.Element('topic')
    title_el = ET.SubElement(topic, 'title')
    title_el.text = title
    if children:
        children_el = ET.SubElement(topic, 'children')
        attached = ET.SubElement(children_el, 'attached')
        for child in children:
            attached.append(child)
    return topic


def _pretty_xml(elem: ET.Element) -> str:
    """Return pretty-printed XML string."""
    rough = ET.tostring(elem, encoding='unicode')
    reparsed = minidom.parseString(rough.encode('utf-8'))
    return reparsed.toprettyxml(indent='  ', encoding='utf-8').decode('utf-8')


def _build_content_xml(test_cases: list[dict], title: str = '测试用例') -> str:
    """Build the content.xml for XMind file."""
    # Group test cases by module, then priority
    modules = {}
    priority_order = {'smoke': 0, 'p0': 1, 'p1': 2, 'p2': 3, 'p3': 4}

    for tc in test_cases:
        module = tc.get('Module', tc.get('module', '未分类'))
        priority = tc.get('Priority', tc.get('priority', 'p2')).lower()
        modules.setdefault(module, {}).setdefault(priority, []).append(tc)

    # Build topic tree
    root_topic = _make_topic(title)

    for module_name in sorted(modules.keys()):
        priorities = modules[module_name]
        priority_topics = []
        for priority in sorted(priorities.keys(), key=lambda p: priority_order.get(p, 99)):
            cases = priorities[priority]
            case_topics = []
            for tc in cases:
                tc_title = tc.get('Title', tc.get('title', '无标题'))
                tc_id = tc.get('TestCaseID', tc.get('id', ''))
                ttype = tc.get('Type', tc.get('type', ''))
                priority = tc.get('Priority', tc.get('priority', ''))
                trace = tc.get('Trace', tc.get('trace', ''))
                test_data = tc.get('TestData', tc.get('test_data', ''))
                expected = tc.get('ExpectedResult', tc.get('expected', ''))
                assertions = tc.get('Assertions', tc.get('assertions', ''))
                
                lines = [tc_title]
                if tc_id:
                    lines[0] = f"[{tc_id}] {tc_title}"
                if ttype:
                    lines.append(f"类型: {ttype}")
                if priority:
                    lines.append(f"优先级: {priority}")
                if trace:
                    lines.append(f"溯源: {str(trace)[:80]}")
                if test_data:
                    lines.append(f"数据: {str(test_data)[:80]}")
                if expected:
                    lines.append(f"预期: {str(expected)[:100]}")
                if assertions:
                    if isinstance(assertions, list):
                        lines.append(f"断言: {'; '.join(str(a)[:50] for a in assertions[:3])}")
                    else:
                        lines.append(f"断言: {str(assertions)[:100]}")
                
                label = '\\n'.join(lines)
                case_topics.append(_make_topic(label))

            priority_label = f"优先级 {priority.upper()}"
            priority_topics.append(_make_topic(priority_label, case_topics))

        root_topic.append(_make_topic(f"模块: {module_name}", priority_topics))

    # Build full XMind content.xml structure
    xmap_content = ET.Element('xmap-content', attrib={
        'xmlns': 'urn:xmind:xmap:xmlns:content:2.0',
        'xmlns:fo': 'http://www.w3.org/1999/XSL/Format',
        'xmlns:svg': 'http://www.w3.org/2000/svg',
        'xmlns:xhtml': 'http://www.w3.org/1999/xhtml',
        'xmlns:xlink': 'http://www.w3.org/1999/xlink',
    })

    sheet = ET.SubElement(xmap_content, 'sheet')
    sheet_topic = ET.SubElement(sheet, 'topic')
    sheet_topic.append(root_topic)

    return _pretty_xml(xmap_content)


def _build_manifest_xml() -> str:
    """Build the manifest.xml for XMind file."""
    manifest = ET.Element('manifest', attrib={
        'xmlns': 'urn:xmind:xmap:xmlns:manifest:1.0',
    })

    # Standard XMind file entries
    entries = [
        'content.xml',
        'META-INF/manifest.xml',
    ]
    for entry_path in entries:
        entry = ET.SubElement(manifest, 'file-entry')
        entry.set('full-path', entry_path)
        if entry_path == 'content.xml':
            entry.set('media-type', 'text/xml')
        elif entry_path == 'META-INF/manifest.xml':
            entry.set('media-type', 'text/xml')

    # Add META-INF entry
    meta_entry = ET.SubElement(manifest, 'file-entry')
    meta_entry.set('full-path', 'META-INF/')
    meta_entry.set('media-type', '')

    rough = ET.tostring(manifest, encoding='unicode')
    reparsed = minidom.parseString(rough.encode('utf-8'))
    return reparsed.toprettyxml(indent='  ', encoding='utf-8').decode('utf-8')


def save_xmind(test_cases: list[dict], output_path: str, title: str = '测试用例'):
    """
    Generate an XMind file from test cases and save to disk.

    Args:
        test_cases: List of test case dicts
        output_path: Path to save the .xmind file
        title: Mind map central topic title
    """
    output_path = str(output_path)
    if not output_path.endswith('.xmind'):
        output_path += '.xmind'

    content_xml = _build_content_xml(test_cases, title)
    manifest_xml = _build_manifest_xml()

    with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('content.xml', content_xml)
        zf.writestr('META-INF/manifest.xml', manifest_xml)

    print(f"[OK] Test cases exported to: {output_path}")


def main():
    if len(sys.argv) < 3:
        print("Usage: to_xmind.py <input_json_file> <output_xmind_file> [--title NAME]")
        sys.exit(1)

    with open(sys.argv[1], 'r', encoding='utf-8') as f:
        test_cases = json.load(f)

    title = '测试用例'
    if '--title' in sys.argv:
        idx = sys.argv.index('--title')
        if idx + 1 < len(sys.argv):
            title = sys.argv[idx + 1]

    save_xmind(test_cases, sys.argv[2], title)


if __name__ == '__main__':
    main()
