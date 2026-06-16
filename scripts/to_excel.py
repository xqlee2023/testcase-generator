#!/usr/bin/env python3
"""
Export test cases to Excel (.xlsx) format using openpyxl.
"""

import sys
from pathlib import Path

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    Workbook = None


STYLE_HEADER_FONT = Font(name='Microsoft YaHei', bold=True, size=11, color='FFFFFF')
STYLE_HEADER_FILL = PatternFill(start_color='2F5496', end_color='2F5496', fill_type='solid')
STYLE_HEADER_ALIGNMENT = Alignment(horizontal='center', vertical='center', wrap_text=True)

STYLE_CELL_FONT = Font(name='Microsoft YaHei', size=10)
STYLE_CELL_ALIGNMENT = Alignment(vertical='top', wrap_text=True)

STYLE_CENTER_ALIGNMENT = Alignment(horizontal='center', vertical='center', wrap_text=True)

THIN_BORDER = Border(
    left=Side(style='thin'),
    right=Side(style='thin'),
    top=Side(style='thin'),
    bottom=Side(style='thin'),
)

PRIORITY_FILLS = {
    'Smoke': PatternFill(start_color='FF6B6B', end_color='FF6B6B', fill_type='solid'),
    'P0': PatternFill(start_color='FF6B6B', end_color='FF6B6B', fill_type='solid'),
    'P1': PatternFill(start_color='FFA726', end_color='FFA726', fill_type='solid'),
    'P2': PatternFill(start_color='42A5F5', end_color='42A5F5', fill_type='solid'),
    'P3': PatternFill(start_color='BDBDBD', end_color='BDBDBD', fill_type='solid'),
}

DEFAULT_COLUMNS = [
    ('用例编号', 14, 'TestCaseID'),
    ('模块', 16, 'Module'),
    ('功能点', 20, 'Feature'),
    ('用例标题', 40, 'Title'),
    ('用例类型', 14, 'Type'),
    ('优先级', 10, 'Priority'),
    ('追踪溯源', 25, 'Trace'),
    ('前置条件', 25, 'Preconditions'),
    ('测试数据', 30, 'TestData'),
    ('测试步骤', 40, 'Steps'),
    ('预期结果', 35, 'ExpectedResult'),
    ('断言条件', 30, 'Assertions'),
    ('状态', 10, 'Status'),
]


def create_testcase_workbook(test_cases: list[dict], sheet_name: str = '测试用例') -> Workbook:
    """
    Create an Excel workbook from a list of test case dicts.

    Args:
        test_cases: List of test case dicts with keys matching DEFAULT_COLUMNS
        sheet_name: Name of the sheet

    Returns:
        openpyxl Workbook object
    """
    if Workbook is None:
        raise ImportError("openpyxl is required. Install with: pip install openpyxl")

    wb = Workbook()
    ws = wb.active
    ws.title = sheet_name

    # Write header
    for col_idx, (header, width, key) in enumerate(DEFAULT_COLUMNS, 1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = STYLE_HEADER_FONT
        cell.fill = STYLE_HEADER_FILL
        cell.alignment = STYLE_HEADER_ALIGNMENT
        cell.border = THIN_BORDER
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    # Freeze header row
    ws.freeze_panes = 'A2'

    # Auto-filter
    ws.auto_filter.ref = f"A1:{get_column_letter(len(DEFAULT_COLUMNS))}1"

    # Write data
    for row_idx, tc in enumerate(test_cases, 2):
        for col_idx, (header, width, key) in enumerate(DEFAULT_COLUMNS, 1):
            value = tc.get(key, tc.get(header, ''))
            if isinstance(value, list):
                value = '\n'.join(str(v) for v in value)
            cell = ws.cell(row=row_idx, column=col_idx, value=str(value) if value else '')
            cell.font = STYLE_CELL_FONT
            cell.alignment = STYLE_CELL_ALIGNMENT if col_idx not in (1, 8, 9, 10) else STYLE_CENTER_ALIGNMENT
            cell.border = THIN_BORDER

            # Apply priority color
            if col_idx == 6:
                priority_key = str(value).lower() if value else ''
                for p_key, p_fill in PRIORITY_FILLS.items():
                    if p_key in priority_key:
                        cell.fill = p_fill
                        cell.font = Font(name='Microsoft YaHei', bold=True, size=10, color='FFFFFF')
                        break

    return wb




def save_excel_with_traceability(test_cases: list, output_path: str, title: str = '测试用例'):
    """Generate Excel with test cases + traceability matrix."""
    wb = create_testcase_workbook(test_cases, title)
    
    # Second sheet: Traceability Matrix
    ws2 = wb.create_sheet('追溯矩阵')
    
    # Build trace map
    trace_map = {}
    for tc in test_cases:
        trace = tc.get('Trace', tc.get('trace', ''))
        mod = tc.get('Module', tc.get('module', ''))
        case_id = tc.get('TestCaseID', tc.get('id', ''))
        priority = tc.get('Priority', tc.get('priority', ''))
        ttype = tc.get('Type', tc.get('type', ''))
        
        if trace:
            key = trace.strip()
            if key not in trace_map:
                trace_map[key] = {'cases': [], 'module': mod, 'type': set()}
            trace_map[key]['cases'].append({
                'id': case_id,
                'priority': priority,
                'type': ttype,
            })
            trace_map[key]['type'].add(ttype)
    
    if not trace_map:
        trace_map = {'未分类': {'cases': [
            {'id': tc.get('TestCaseID',''), 'priority': tc.get('Priority',''), 'type': tc.get('Type','')}
            for tc in test_cases
        ], 'module': '-', 'type': {'unknown'}}}
    
    # Write traceability headers
    trace_headers = ['追溯来源', '模块', '测试用例IDs', '用例数量',
                     '优先级分布', '类型分布', '覆盖完整度']
    for col, h in enumerate(trace_headers, 1):
        cell = ws2.cell(row=1, column=col, value=h)
        cell.font = STYLE_HEADER_FONT
        cell.fill = STYLE_HEADER_FILL
        cell.alignment = STYLE_HEADER_ALIGNMENT
        cell.border = THIN_BORDER
    
    ws2.freeze_panes = 'A2'
    ws2.column_dimensions['A'].width = 40
    ws2.column_dimensions['B'].width = 16
    ws2.column_dimensions['C'].width = 40
    ws2.column_dimensions['D'].width = 10
    ws2.column_dimensions['E'].width = 20
    ws2.column_dimensions['F'].width = 20
    ws2.column_dimensions['G'].width = 12
    
    row = 2
    for trace_key, info in sorted(trace_map.items()):
        case_ids = ', '.join(c['id'] for c in info['cases'])
        priorities = {}
        for c in info['cases']:
            p = c.get('priority', '')
            if p: priorities[p] = priorities.get(p, 0) + 1
        
        priority_dist = ', '.join(f"{k}:{v}" for k,v in sorted(priorities.items()))
        type_dist = ', '.join(sorted(info['type']))
        coverage = '高' if len(info['cases']) >= 3 else '中' if len(info['cases']) >= 2 else '低'
        
        values = [trace_key, str(info['module'])[:30], case_ids, len(info['cases']),
                  priority_dist or '-', type_dist, coverage]
        for col, val in enumerate(values, 1):
            cell = ws2.cell(row=row, column=col, value=str(val) if val else '-')
            cell.font = STYLE_CELL_FONT
            cell.alignment = STYLE_CELL_ALIGNMENT
            cell.border = THIN_BORDER
        row += 1
    
    wb.save(output_path)
    print(f'[OK] Excel with traceability matrix: {output_path}')
    print(f'     Cases: {len(test_cases)}, Trace items: {len(trace_map)}')
    return wb

def save_excel(test_cases: list[dict], output_path: str, sheet_name: str = '测试用例'):
    """
    Generate an Excel file from test cases and save to disk.

    Args:
        test_cases: List of test case dicts
        output_path: Path to save the .xlsx file
        sheet_name: Sheet name (default: 测试用例)
    """
    wb = create_testcase_workbook(test_cases, sheet_name)
    wb.save(output_path)
    print(f"[OK] Test cases exported to: {output_path}")


def main():
    if len(sys.argv) < 3:
        print("Usage: to_excel.py <input_json_file> <output_xlsx_file> [--sheet NAME]")
        sys.exit(1)

    import json
    with open(sys.argv[1], 'r', encoding='utf-8') as f:
        test_cases = json.load(f)

    sheet_name = '测试用例'
    if '--sheet' in sys.argv:
        idx = sys.argv.index('--sheet')
        if idx + 1 < len(sys.argv):
            sheet_name = sys.argv[idx + 1]

    save_excel(test_cases, sys.argv[2], sheet_name)


if __name__ == '__main__':
    main()
