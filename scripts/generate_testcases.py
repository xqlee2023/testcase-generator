#!/usr/bin/env python3
"""
Main entry point for the test case generator.

Orchestrates the full workflow:
  1. Parse source (requirement doc or Swagger spec)
  2. Generate test cases with priority classification
  3. Output to Excel or XMind

Usage:
  # From requirement document -> Excel
  python3 generate_testcases.py --requirement docs/req.md --output testcases.xlsx

  # From Swagger spec -> XMind
  python3 generate_testcases.py --swagger api/swagger.json --output api_testcases.xmind

  # Generate automated pytest tests for ChatGPT project
  python3 generate_testcases.py --swagger api/spec.yaml --output tests/ --auto-pytest
"""

import argparse
import json
import os
import sys
from pathlib import Path

# Add scripts dir to path for sibling imports
_SCRIPTS_DIR = Path(__file__).parent.resolve()
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

try:
    from parse_requirement import parse_requirement
except ImportError:
    parse_requirement = None

try:
    from parse_swagger import parse_swagger
except ImportError:
    parse_swagger = None

try:
    from to_excel import create_testcase_workbook, save_excel
except ImportError:
    create_testcase_workbook = None
    save_excel = None

try:
    from to_xmind import save_xmind
except ImportError:
    save_xmind = None


# ── Priority Classification ──────────────────────────────────────────────

PRIORITY_RULES_SMOKE = {
    'keywords': ['登录', 'login', '注册', 'register', '核心', 'core', '主流程',
                 'main flow', '基本', 'basic', 'smoke', '冒烟', '注册', '支付', 'pay'],
    'weight': 10,
}
PRIORITY_RULES_P0 = {
    'keywords': ['创建', 'create', '新增', 'add', '删除', 'delete', '查询', 'search',
                 '编辑', 'edit', '更新', 'update', '提交', 'submit', '审批', 'approve',
                 '导出', 'export', '导入', 'import', '关键', 'critical'],
    'weight': 8,
}
PRIORITY_RULES_P1 = {
    'keywords': ['列表', 'list', '分页', 'pagination', '筛选', 'filter', '排序', 'sort',
                 '详情', 'detail', '状态', 'status', '批量', 'batch', '配置', 'config',
                 '设置', 'settings', '上传', 'upload', '下载', 'download'],
    'weight': 5,
}
PRIORITY_RULES_P2 = {
    'keywords': ['提示', 'message', '提示信息', '样式', 'style', 'ui', '界面',
                 '文案', 'copy', '展示', 'display', '显示', 'show', '格式化', 'format',
                 '验证', 'validate', '校验', '检?查', 'check', '边界', 'boundary'],
    'weight': 3,
}
PRIORITY_RULES_P3 = {
    'keywords': ['兼容', 'compat', '性能', 'performance', '安全', 'security',
                 '异常', 'exception', '错误', 'error', '容错', 'fault', '恢复', 'recovery'],
    'weight': 1,
}


def classify_priority(title: str, description: str = '', method: str = '') -> str:
    """
    Classify test case priority based on title, description, and context.

    Returns: 'Smoke', 'P0', 'P1', 'P2', or 'P3'
    """
    text = f"{title} {description} {method}".lower()

    # Check Smoke first (highest priority)
    if any(k in text for k in PRIORITY_RULES_SMOKE['keywords']):
        return 'Smoke'
    if any(k in text for k in PRIORITY_RULES_P0['keywords']):
        return 'P0'
    if any(k in text for k in PRIORITY_RULES_P1['keywords']):
        return 'P1'
    if any(k in text for k in PRIORITY_RULES_P2['keywords']):
        return 'P2'
    return 'P3'


def classify_test_type(endpoint: dict = None, requirement: dict = None) -> str:
    """Classify test case type."""
    if endpoint:
        return '接口测试'
    if requirement:
        rtype = requirement.get('type', 'functional')
        type_map = {
            'functional': '功能测试',
            'ui': 'UI测试',
            'performance': '性能测试',
            'security': '安全测试',
            'compatibility': '兼容性测试',
        }
        return type_map.get(rtype, '功能测试')
    return '功能测试'


# ── Test Case Generators ─────────────────────────────────────────────────

def generate_from_requirement(requirement_items: list[dict]) -> list[dict]:
    """
    Generate functional test cases from parsed requirement items.

    This is a structured template generator. Codex should fill in the
    actual test steps and expected results based on domain knowledge.
    """
    test_cases = []

    for idx, req in enumerate(requirement_items, 1):
        title = req.get('title', '未命名需求')
        module = req.get('module', '未分类')
        preconditions = req.get('preconditions', '')
        acceptance = req.get('acceptance_criteria', '')
        req_type = req.get('type', 'functional')

        priority = classify_priority(title, req.get('description', ''))
        test_type = classify_test_type(requirement=req)
        desc = req.get('description', '')

        # Generate basic test case entry
        tc = {
            'TestCaseID': f'TC-REQ-{idx:04d}',
            'Module': module,
            'Feature': title[:50],
            'Title': f'验证{title}功能正常',
            'Type': test_type,
            'Priority': priority,
            'Trace': f'需求: {title}',
            'Preconditions': preconditions or '无',
            'Steps': _generate_steps_from_requirement(desc, title),
            'TestData': _extract_test_data_from_req(req),
            'ExpectedResult': acceptance or '功能正常，符合需求文档描述',
            'Assertions': ['确认操作成功', '确认返回符合预期'],
            'Status': '设计完成',
        }
        test_cases.append(tc)

        # Generate negative/boundary test cases for functional items
        if req_type == 'functional':
            negative_tc = {
                'TestCaseID': f'TC-REQ-{idx:04d}-N',
                'Module': module,
                'Feature': title[:50],
                'Title': f'验证{title}异常场景处理',
                'Type': 'negative_test',
                'Priority': 'P2',
                'Trace': f'需求: {title} - 异常场景',
                'Preconditions': preconditions or '无',
                'Steps': f'1. 准备异常输入数据\n2. 执行{title}操作\n3. 观察系统响应',
                'TestData': '异常输入（空值/越界/非法格式）',
                'ExpectedResult': '系统给出友好错误提示，不影响其他功能正常运行',
                'Assertions': ['错误提示合理', '系统状态不受影响'],
                'Status': '设计完成',
            }
            test_cases.append(negative_tc)

    return test_cases


def _generate_steps_from_requirement(desc: str, title: str) -> str:
    """Generate test steps from requirement description."""
    if desc:
        return f"1. 进入相关页面\n2. 执行{title}操作\n3. 检查结果是否符合预期"
    return f"1. 准备测试数据\n2. 执行{title}操作\n3. 验证输出结果"

def _extract_test_data_from_req(req: dict) -> str:
    """Extract test data hints from requirement item."""
    desc = req.get('description', '') + ' ' + req.get('acceptance_criteria', '')
    data_hints = []
    # Look for data-related keywords
    import re
    numbers = re.findall(r'\d+', desc)
    if numbers:
        data_hints.append(f"测试数值: {', '.join(numbers[:3])}")
    if req.get('module'):
        data_hints.append(f"模块数据: {req['module']}")
    return '\n'.join(data_hints) if data_hints else '标准测试数据集'



def generate_from_swagger(parsed: dict) -> list[dict]:
    """
    Generate API test cases from parsed Swagger/OpenAPI spec.

    For each endpoint, generates:
      - Positive test case (normal flow)
      - Negative test case (error handling)
      - Boundary test case for parameters where applicable
    """
    test_cases = []
    endpoints = parsed.get('endpoints', [])
    api_title = parsed.get('info', {}).get('title', 'API')

    for idx, ep in enumerate(endpoints, 1):
        path = ep['path']
        method = ep['method']
        summary = ep.get('summary', '') or ep.get('operation_id', '')
        tags = ', '.join(ep.get('tags', [])) if ep.get('tags') else '未分类'
        params = ep.get('parameters', [])
        req_body = ep.get('request_body', {})
        deprecated = ep.get('deprecated', False)

        param_desc = '; '.join(
            f"{p['name']}({p['in']})" for p in params if p['required']
        ) if params else '无'
        body_desc = '有请求体' if req_body else '无请求体'

        priority = classify_priority(summary or path, method=method)

        # Determine method-specific prefix
        dep_tag = " [已废弃] " if deprecated else " "

        # 1. Positive test case
        positive_tc = {
            'TestCaseID': f'TC-API-{idx:04d}',
            'Module': tags,
            'Feature': f"{method}{dep_tag}{path}",
            'Title': f'验证{summary or path} - 正常请求',
            'Type': 'api_test',
            'Priority': priority,
            'Trace': f'接口: {method} {path}',
            'Preconditions': f'API服务可用；{param_desc}; {body_desc}',
            'Steps': f'1. 准备请求参数：{param_desc}\n2. 发送{method}请求到{path}\n3. 验证响应状态码和数据结构',
            'TestData': f'请求方法: {method}; 路径参数: {param_desc}',
            'ExpectedResult': '返回200/201/204状态码，响应数据结构符合API规范定义',
            'Assertions': ['状态码为2xx', '响应体符合schema', '业务字段值正确'],
            'Status': '设计完成',
        }
        test_cases.append(positive_tc)

        # 2. Negative test case (error scenarios)
        error_tc = {
            'TestCaseID': f'TC-API-{idx:04d}-N',
            'Module': tags,
            'Feature': f"{method}{dep_tag}{path}",
            'Title': f'验证{summary or path} - 异常请求',
            'Type': 'negative_test',
            'Priority': 'P1',
            'Trace': f'接口: {method} {path} - 异常',
            'Preconditions': 'API服务可用',
            'Steps': f'1. 构造异常请求（缺失必填参数/无效格式/越界值）\n2. 发送{method}请求到{path}\n3. 验证错误响应',
            'TestData': '缺失必填参数、无效格式、越界值',
            'ExpectedResult': '返回400/401/403/404/422/500等错误码，错误信息清晰明确',
            'Assertions': ['状态码为4xx或5xx', '错误信息描述清晰'],
            'Status': '设计完成',
        }
        test_cases.append(error_tc)

        # 3. Auth/Security test case if endpoint has security
        if ep.get('security'):
            auth_tc = {
                'TestCaseID': f'TC-API-{idx:04d}-A',
                'Module': tags,
                'Feature': f"{method}{dep_tag}{path}",
                'Title': f'验证{summary or path} - 权限校验',
                'Type': 'security_test',
                'Priority': 'P0',
                'Trace': f'接口: {method} {path} - 安全',
                'Preconditions': 'API服务可用；已准备不同权限级别的Token',
                'Steps': f'1. 使用无权限Token发送请求\n2. 使用过期Token发送请求\n3. 使用正确Token发送请求',
                'TestData': '有效Token、过期Token、无Token、低权限Token',
                'ExpectedResult': '无权限返回403；过期Token返回401；正确Token正常响应',
                'Assertions': ['未授权返回401/403', '正确认证后正常响应'],
                'Status': '设计完成',
            }
            test_cases.append(auth_tc)

        # 4. Boundary test for parameters
        if params:
            for p in params:
                if p.get('type') in ('integer', 'number') or p.get('schema', {}).get('type') in ('integer', 'number'):
                    bound_tc = {
                        'TestCaseID': f'TC-API-{idx:04d}-B',
                        'Module': tags,
                        'Feature': f"{method}{dep_tag}{path}",
                        'Title': f'验证参数"{p["name"]}"边界值 - {method.upper()} {path}',
                        'Preconditions': 'API服务可用',
                        'Steps': f'1. 设置参数{p["name"]}为最小值/最大值/临界值\n2. 发送{method}请求到{path}\n3. 验证响应',
                        'ExpectedResult': '边界值正常处理，超出边界返回参数校验错误',
                        'Priority': 'P2',
                        'Type': '接口测试',
                        'Status': '设计完成',
                    }
                    test_cases.append(bound_tc)
                    break  # One boundary TC per endpoint

    if not test_cases:
        print("[WARN] No endpoints found in the spec. Check if the spec defines paths.")

    return test_cases



def generate_java_automation(parsed: dict, output_dir: str):
    """Generate Java + TestNG + RestAssured automation tests from Swagger spec."""
    from pathlib import Path
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    
    endpoints = parsed.get('endpoints', [])
    api_info = parsed.get('info', {})
    servers = parsed.get('servers', ['http://localhost'])
    base_url = servers[0].rstrip('/') if servers else 'http://localhost'
    
    # Group by tag
    tagged = {}
    for ep in endpoints:
        for tag in (ep.get('tags') or ['default']):
            tagged.setdefault(tag, []).append(ep)
    
    title = api_info.get('title', 'API').replace(' ', '')
    
    # Generate pom.xml
    pom = '''<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 http://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>
    <groupId>com.api.tests</groupId>
    <artifactId>''' + title + '''-api-tests</artifactId>
    <version>1.0-SNAPSHOT</version>
    <dependencies>
        <dependency>
            <groupId>org.testng</groupId>
            <artifactId>testng</artifactId>
            <version>7.8.0</version>
            <scope>test</scope>
        </dependency>
        <dependency>
            <groupId>io.rest-assured</groupId>
            <artifactId>rest-assured</artifactId>
            <version>5.3.2</version>
            <scope>test</scope>
        </dependency>
        <dependency>
            <groupId>io.rest-assured</groupId>
            <artifactId>json-schema-validator</artifactId>
            <version>5.3.2</version>
            <scope>test</scope>
        </dependency>
        <dependency>
            <groupId>com.google.code.gson</groupId>
            <artifactId>gson</artifactId>
            <version>2.10.1</version>
        </dependency>
    </dependencies>
    <build>
        <plugins>
            <plugin>
                <groupId>org.apache.maven.plugins</groupId>
                <artifactId>maven-surefire-plugin</artifactId>
                <version>3.1.2</version>
                <configuration>
                    <suiteXmlFiles>
                        <suiteXmlFile>testng.xml</suiteXmlFile>
                    </suiteXmlFiles>
                </configuration>
            </plugin>
        </plugins>
    </build>
</project>
'''
    (out / 'pom.xml').write_text(pom)
    
    # Generate testng.xml
    testng_xml = '''<!DOCTYPE suite SYSTEM "https://testng.org/testng-1.0.dtd">
<suite name="''' + title + ''' API Tests">
    <test name="All Tests">
        <packages>
'''
    for tag in sorted(tagged.keys()):
        pkg = tag.lower().replace(' ', '').replace('-', '')
        testng_xml += f'            <package name="com.api.tests.{pkg}"/>\n'
    testng_xml += '''        </packages>
    </test>
</suite>
'''
    (out / 'testng.xml').write_text(testng_xml)
    
    # Generate BaseTest.java
    base_test = '''package com.api.tests;

import io.restassured.RestAssured;
import io.restassured.filter.log.RequestLoggingFilter;
import io.restassured.filter.log.ResponseLoggingFilter;
import org.testng.annotations.BeforeClass;

public class BaseTest {
    protected static final String BASE_URL = "''' + base_url + '''";
    
    @BeforeClass
    public void setup() {
        RestAssured.baseURI = BASE_URL;
        RestAssured.filters(new RequestLoggingFilter(), new ResponseLoggingFilter());
    }
    
    protected String getAuthToken() {
        // TODO: Implement actual authentication
        // Example:
        // return given()
        //     .contentType("application/json")
        //     .body("{\"username\":\"test\",\"password\":\"test\"}")
        //     .when().post("/auth/login")
        //     .then().extract().path("token");
        return null;
    }
}
'''
    (out / 'src/test/java/com/api/tests/BaseTest.java').parent.mkdir(parents=True, exist_ok=True)
    (out / 'src/test/java/com/api/tests/BaseTest.java').write_text(base_test)
    
    # Generate test classes per tag
    for tag, eps in tagged.items():
        pkg = tag.lower().replace(' ', '').replace('-', '')
        class_name = ''.join(word.capitalize() for word in tag.replace('-', ' ').split()) + 'Test'
        dir_path = out / f'src/test/java/com/api/tests/{pkg}'
        dir_path.mkdir(parents=True, exist_ok=True)
        
        test_body = f'''package com.api.tests.{pkg};

import com.api.tests.BaseTest;
import io.restassured.http.ContentType;
import org.testng.annotations.Test;
import static io.restassured.RestAssured.given;
import static org.hamcrest.Matchers.*;

public class {class_name} extends BaseTest {{
'''
        for ep_idx, ep in enumerate(eps):
            method = ep['method'].lower()
            path = ep['path']
            summary = ep.get('summary', '') or ep.get('operation_id', '') or f'endpoint_{ep_idx}'
            sanitized = ''.join(c for c in summary.replace(' ', '_') if c.isalnum() or c == '_')
            if not sanitized:
                sanitized = f'test_{method}_{ep_idx}'
            if not sanitized.startswith('test'):
                sanitized = 'test_' + sanitized
            sanitized = sanitized[:80]
            
            has_body = bool(ep.get('request_body'))
            
            test_body += f'''
    @Test(description = "{summary}")
    public void {sanitized}() {{
'''
            if has_body:
                test_body += f'''        given()
            .contentType(ContentType.JSON)
            .body("{" + "}")
        .when()
            .{method}("{path}")
        .then()
            .statusCode(anyOf(is(200), is(201), is(204)));
'''
            else:
                test_body += f'''        given()
        .when()
            .{method}("{path}")
        .then()
            .statusCode(anyOf(is(200), is(201), is(204)));
'''
            test_body += '    }\n'
        
        test_body += '}\n'
        (dir_path / f'{class_name}.java').write_text(test_body)
    
    # Generate properties file
    props = f'''api.base.url={base_url}
api.auth.token=
'''
    (out / 'src/test/resources/api-test.properties').parent.mkdir(parents=True, exist_ok=True)
    (out / 'src/test/resources/api-test.properties').write_text(props)
    
    file_count = len(list(out.rglob('*.java'))) + len(list(out.rglob('*.xml'))) + len(list(out.rglob('*.properties')))
    print(f'[OK] Java automation tests generated: {out}')
    print(f'     Files: {file_count}')



def generate_pytest_automation(parsed: dict, output_dir: str):
    """
    Generate pytest-based automated test cases from Swagger/OpenAPI spec.

    Creates a directory structure:
      output_dir/
        conftest.py        - Shared fixtures (session, auth, client)
        test_<tag1>.py     - Tests grouped by tag
        test_<tag2>.py
        utils.py           - Helper functions
        requirements.txt   - Dependencies
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    endpoints = parsed.get('endpoints', [])
    api_info = parsed.get('info', {})
    servers = parsed.get('servers', ['http://localhost'])

    base_url = servers[0] if servers else 'http://localhost'

    # Group endpoints by tag
    tagged = {}
    for ep in endpoints:
        for tag in (ep.get('tags') or ['default']):
            tagged.setdefault(tag, []).append(ep)

    # Generate conftest.py
    conftest_content = f'''"""
Pytest configuration and shared fixtures for {api_info.get('title', 'API')} tests.
Auto-generated by testcase-generator skill.
"""

import json
import pytest
import requests


BASE_URL = "{base_url}"


@pytest.fixture(scope="session")
def base_url():
    """Base URL for API under test."""
    return BASE_URL


@pytest.fixture(scope="session")
def session():
    """Requests session with default headers."""
    sess = requests.Session()
    sess.headers.update({{
        "Content-Type": "application/json",
        "Accept": "application/json",
    }})
    return sess


@pytest.fixture(scope="session")
def auth_token(session, base_url):
    """Obtain authentication token.
    
    Override this fixture with actual auth logic for your project.
    """
    # TODO: Implement actual authentication
    # Example:
    # resp = session.post(f"{{base_url}}/auth/login", json={{"username": "...", "password": "..."}})
    # assert resp.status_code == 200
    # return resp.json().get("token")
    return None


@pytest.fixture
def headers(auth_token):
    """Request headers with auth token."""
    hdrs = {{
        "Content-Type": "application/json",
        "Accept": "application/json",
    }}
    if auth_token:
        hdrs["Authorization"] = f"Bearer {{auth_token}}"
    return hdrs
'''

    (output_path / 'conftest.py').write_text(conftest_content, encoding='utf-8')

    # Generate test files grouped by tag
    for tag, eps in tagged.items():
        test_filename = f"test_{tag.lower().replace(' ', '_').replace('-', '_')}.py"
        test_body_parts = []
        test_body_parts.append(f'''"""
Auto-generated API tests for: {tag}
Spec: {api_info.get('title', '')} v{api_info.get('version', '')}
"""

import pytest
import requests


class Test{''.join(word.capitalize() for word in tag.replace('-', ' ').split())}:
    """Test suite for {tag} endpoints."""
''')

        for ep_idx, ep in enumerate(eps):
            path = ep['path']
            method = ep['method'].lower()
            op_id = ep.get('operation_id', f'{method}_{path.replace("/", "_")}')
            summary = ep.get('summary', '')
            has_body = bool(ep.get('request_body'))

            # Sanitize operation ID for use as function name
            func_name = op_id.replace('-', '_').replace('.', '_').replace(' ', '_')
            if not func_name:
                func_name = f'test_{method}_{ep_idx}'
            if not func_name.startswith('test_'):
                func_name = f'test_{func_name}'

            # Build parameter list
            params = ep.get('parameters', [])
            path_params = [p for p in params if p['in'] == 'path']
            query_params = [p for p in params if p['in'] == 'query']

            # Build test URL
            test_url = path
            for pp in path_params:
                test_url = test_url.replace(f'{{{pp["name"]}}}', '{' + pp['name'] + '}')

            test_body_parts.append(f'''
    def {func_name}(self, session, base_url, headers):
        """Test: {summary or path} - {ep['method']} {path}"""
''')

            # Add path parameter setup
            if path_params:
                test_body_parts.append(f'        # Path parameters\n')
                for pp in path_params:
                    test_body_parts.append(f'        {pp["name"]} = "{pp.get("schema", {}).get("example", "test")}"\n')
                test_body_parts.append(f'        url = base_url + f"{test_url}"\n')
            else:
                test_body_parts.append(f'        url = base_url + "{test_url}"\n')

            # Add query parameters
            if query_params:
                test_body_parts.append(f'        params = {{\n')
                for qp in query_params:
                    example = qp.get('schema', {}).get('example', 'test_value')
                    test_body_parts.append(f'            "{qp["name"]}": "{example}",\n')
                test_body_parts.append(f'        }}\n')
                test_body_parts.append(f'        resp = session.{method}(url, headers=headers, params=params)\n')
            elif has_body:
                test_body_parts.append(f'        # TODO: Add request body\n')
                test_body_parts.append(f'        data = {{}}\n')
                test_body_parts.append(f'        resp = session.{method}(url, headers=headers, json=data)\n')
            else:
                test_body_parts.append(f'        resp = session.{method}(url, headers=headers)\n')

            test_body_parts.append(f'        assert resp.status_code in (200, 201, 204), f"Expected 2xx, got {{resp.status_code}}: {{resp.text}}"\n')

        test_content = ''.join(test_body_parts)
        (output_path / test_filename).write_text(test_content, encoding='utf-8')

    # Generate utils.py
    utils_content = '''"""
Utility functions for API tests.
"""

import json
from pathlib import Path


def load_test_data(filename: str) -> dict:
    """Load test data from a JSON file in the tests directory."""
    path = Path(__file__).parent / filename
    if path.exists():
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


def validate_schema(instance: dict, schema: dict) -> list[str]:
    """Basic JSON Schema validation.
    
    Returns a list of validation errors (empty if valid).
    For full schema validation, use: pip install jsonschema
    """
    errors = []
    required = schema.get('required', [])
    for field in required:
        if field not in instance:
            errors.append(f"Missing required field: {field}")
    return errors
'''
    (output_path / 'utils.py').write_text(utils_content, encoding='utf-8')

    # Generate requirements.txt
    requirements = '''pytest>=7.0
pytest-html>=3.0
requests>=2.28
pyyaml>=6.0
jsonschema>=4.0
'''
    (output_path / 'requirements.txt').write_text(requirements, encoding='utf-8')

    print(f"[OK] Pytest automation tests generated in: {output_path}")
    print(f"     Files: {len(list(output_path.glob('*.py')))} Python files + requirements.txt")


# ── Main ─────────────────────────────────────────────────────────────────


# ── OWASP Security Test Generation ──

_OWASP_SCENARIOS = {
    'sql_injection': {
        'title': 'SQL注入测试',
        'type': 'security_test',
        'priority': 'P0',
        'test_data': [
            "' OR '1'='1",
            "' UNION SELECT * FROM users--",
            "1; DROP TABLE users--",
            "admin'--",
        ],
        'expected': '请求被拒绝，返回400/403，不泄露SQL错误信息',
        'assertions': ['不返回500或SQL错误', '错误信息不包含SQL关键字', '请求被正确拦截'],
    },
    'xss': {
        'title': 'XSS跨站脚本测试',
        'type': 'security_test',
        'priority': 'P1',
        'test_data': [
            '<script>alert(1)</script>',
            '<img src=x onerror=alert(1)>',
            'javascript:alert(1)',
        ],
        'expected': '输入被正确转义或拒绝，不执行脚本',
        'assertions': ['输出不包含未转义的HTML标签', '脚本不被执行'],
    },
    'auth_bypass': {
        'title': '认证绕过测试',
        'type': 'security_test',
        'priority': 'P0',
        'test_data': ['无Token请求', '伪造Token', '空Token', '已撤销Token'],
        'expected': '未认证请求被拒绝，返回401',
        'assertions': ['未认证返回401', '伪造Token返回401', '不能绕过认证'],
    },
    'sensitive_data_exposure': {
        'title': '敏感数据泄露测试',
        'type': 'security_test',
        'priority': 'P1',
        'test_data': ['密码字段检查', '身份证号检查', '银行卡号检查'],
        'expected': '敏感数据被脱敏或加密传输，不在URL中传递密码',
        'assertions': ['密码不返回明文', '个人敏感信息被脱敏', '使用HTTPS传输'],
    },
    'rate_limiting': {
        'title': '请求频率限制测试',
        'type': 'security_test',
        'priority': 'P2',
        'test_data': ['短时间内高频请求（100次/分钟）'],
        'expected': '超出频率限制后返回429或限制响应',
        'assertions': ['高频请求被限流', '限流后返回适当状态码'],
    },
}



def _generate_test_data_from_swagger(endpoint: dict) -> str:
    """Generate realistic test data from Swagger endpoint schema."""
    parts = []
    
    # Path params
    for p in endpoint.get('parameters', []):
        if p.get('in') == 'path':
            schema = p.get('schema', {})
            if isinstance(schema, dict):
                ex = schema.get('example', '') or schema.get('default', '')
                ptype = schema.get('type', 'string')
                if not ex:
                    if ptype == 'integer': ex = '123'
                    elif ptype == 'number': ex = '12.5'
                    else: ex = 'test_value'
                parts.append(f"path[{p['name']}]={ex}")
    
    # Query params
    for p in endpoint.get('parameters', []):
        if p.get('in') == 'query':
            parts.append(f"query[{p['name']}]=<value>")
    
    # Request body
    req_body = endpoint.get('request_body', {})
    if req_body:
        content = req_body.get('content', {})
        if content:
            media = list(content.keys())[0]
            schema = content[media].get('schema', {})
            fields = []
            for k, v in schema.get('properties', {}).items():
                ex = v.get('example', v.get('default', ''))
                if not ex:
                    vt = v.get('type', 'string')
                    if vt == 'string': ex = 'string'
                    elif vt == 'integer': ex = 0
                    elif vt == 'boolean': ex = 'true'
                    elif vt == 'number': ex = 0.0
                    elif vt == 'array': ex = '[]'
                    else: ex = '{}'
                fields.append(f"{k}={ex}")
            if fields:
                parts.append(f"body: {', '.join(fields)}")
    
    return '\n'.join(parts) if parts else '标准测试数据'



def generate_security_test_cases(endpoints: list) -> list:
    """Generate OWASP security test cases for API endpoints."""
    cases = []
    for idx, ep in enumerate(endpoints[:10]):  # Sample first 10 endpoints
        path = ep['path']
        method = ep['method']
        tags = ', '.join(ep.get('tags', [])) or '未分类'
        has_security = bool(ep.get('security'))
        
        for scenario_name, scenario in _OWASP_SCENARIOS.items():
            # Skip auth_bypass if endpoint has no security
            if scenario_name == 'auth_bypass' and not has_security:
                continue
            # Skip rate_limiting for low-priority endpoints
            if scenario_name == 'rate_limiting' and ep.get('deprecated'):
                continue
            
            case = {
                'TestCaseID': f'TC-SEC-{idx+1:04d}-{scenario_name[:2].upper()}',
                'Module': tags,
                'Feature': f"{method} {path}",
                'Title': f'{scenario["title"]} - {method} {path}',
                'Type': scenario['type'],
                'Priority': scenario['priority'],
                'Trace': f'OWASP: {scenario_name}',
                'Preconditions': 'API服务可用，已准备测试载荷',
                'Steps': f'1. 构造{scenario["title"]}载荷\n2. 发送{method}请求到{path}\n3. 验证安全防护',
                'TestData': '\n'.join(scenario['test_data']),
                'ExpectedResult': scenario['expected'],
                'Assertions': scenario['assertions'],
                'Status': '设计完成',
            }
            cases.append(case)
    
    return cases


def generate_performance_test_cases(endpoints: list) -> list:
    """Generate performance test scenarios for critical endpoints."""
    cases = []
    for idx, ep in enumerate(endpoints[:5]):
        path = ep['path']
        method = ep['method']
        tags = ', '.join(ep.get('tags', [])) or '未分类'
        
        cases.append({
            'TestCaseID': f'TC-PERF-{idx+1:04d}',
            'Module': tags,
            'Feature': f"{method} {path}",
            'Title': f'响应时间验证 - {method} {path}',
            'Type': 'performance_test',
            'Priority': 'P3',
            'Trace': f'性能: {method} {path}',
            'Preconditions': 'API服务已部署，监控工具已就绪',
            'Steps': f'1. 预热：发送3次请求\n2. 连续发送50次{method}请求到{path}\n3. 记录P50/P95/P99响应时间',
            'TestData': '50次重复请求，记录响应时间分布',
            'ExpectedResult': 'P95响应时间 < 500ms，P99响应时间 < 1000ms',
            'Assertions': ['P95 < 500ms', '错误率 < 1%', '无超时'],
            'Status': '设计完成',
        })
        
        cases.append({
            'TestCaseID': f'TC-PERF-{idx+1:04d}-C',
            'Module': tags,
            'Feature': f"{method} {path}",
            'Title': f'并发请求测试 - {method} {path}',
            'Type': 'performance_test',
            'Priority': 'P3',
            'Trace': f'性能: {method} {path} - 并发',
            'Preconditions': 'API服务已部署，压测工具已就绪',
            'Steps': f'1. 准备20并发用户\n2. 同时发送{method}请求到{path}\n3. 监控系统资源使用情况',
            'TestData': '20并发用户，持续30秒',
            'ExpectedResult': '系统正常运行，无崩溃或数据错乱',
            'Assertions': ['并发请求正确响应', '无数据竞争问题', '系统资源使用正常'],
            'Status': '设计完成',
        })
    
    return cases


def generate_api_chain_cases(api_chains: list, endpoints: list) -> list:
    """Generate API chain/flow test cases from detected CRUD flows."""
    cases = []
    for chain_idx, chain in enumerate(api_chains, 1):
        resource = chain.get('resource', '未知')
        steps = chain.get('steps', [])
        
        # Build step descriptions
        step_desc = []
        for s in steps:
            step_desc.append(f'{s.upper()} on {resource}')
        
        cases.append({
            'TestCaseID': f'TC-FLOW-{chain_idx:04d}',
            'Module': resource,
            'Feature': f"业务流: {chain.get('name', '未命名')}",
            'Title': f'验证{resource}完整CRUD生命周期',
            'Type': 'business_flow',
            'Priority': 'P0',
            'Trace': f'API链: {" -> ".join(step_desc)}',
            'Preconditions': f'API服务可用；{resource}相关资源可访问',
            'Steps': '\n'.join([f'{i+1}. 执行{s}' for i, s in enumerate(step_desc)]),
            'TestData': f'链式数据: {resource} CRUD流程',
            'ExpectedResult': f'完成{resource}的创建→查询→更新→删除完整流程',
            'Assertions': ['每步状态码正确', '业务状态流转正确', '最终资源状态一致'],
            'Status': '设计完成',
        })
    return cases


def generate_coverage_report(test_cases: list, source: str, source_type: str = 'requirement') -> dict:
    """Generate coverage analysis report for generated test cases."""
    total = len(test_cases)
    types = {}
    priorities = {}
    modules = {}
    
    for tc in test_cases:
        t = tc.get('Type', 'unknown')
        p = tc.get('Priority', 'unknown')
        m = tc.get('Module', 'unknown')
        types[t] = types.get(t, 0) + 1
        priorities[p] = priorities.get(p, 0) + 1
        modules[m] = modules.get(m, 0) + 1
    
    return {
        'source': source,
        'source_type': source_type,
        'total_cases': total,
        'coverage_by_type': dict(sorted(types.items())),
        'coverage_by_priority': {k: priorities.get(k, 0) for k in ['Smoke', 'P0', 'P1', 'P2', 'P3']},
        'coverage_by_module': dict(sorted(modules.items())),
        'risk_level': 'Low' if total > 20 and priorities.get('P0', 0) > 5 else 'Medium' if total > 10 else 'High',
    }

def main():
    parser = argparse.ArgumentParser(
        description='Generate test cases from requirements or Swagger specs.'
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--requirement', '-r', help='Requirement document path (.md/.txt)')
    source.add_argument('--swagger', '-s', help='Swagger/OpenAPI spec path (.json/.yaml/.yml)')

    parser.add_argument('--output', '-o', required=False,
                        help='Output file path (.xlsx or .xmind) or directory (for --auto-pytest)')
    parser.add_argument('--format', '-f', choices=['excel', 'xmind', 'html', 'auto'],
                        default='excel', help='Output format (default: excel)')
    parser.add_argument('--auto-pytest', action='store_true',
                        help='Generate pytest automation tests from Swagger spec')
    parser.add_argument('--title', default='测试用例',
                        help='Sheet/topic title (default: 测试用例)')
    parser.add_argument('--batch', '-b', nargs='*', default=[],
                        help='Batch glob patterns for multiple files')
    parser.add_argument('--lang', choices=['pytest', 'java'], default=None,
                        help='Automation language (default: pytest)')
    parser.add_argument('--output-json', action='store_true',
                        help='Also output test cases as JSON')

    args = parser.parse_args()
    output_path = args.output
    parsed = None

    if args.requirement:
        if parse_requirement is None:
            print("[ERROR] parse_requirement module not available")
            sys.exit(1)
        print(f"[*] Parsing requirement: {args.requirement}")
        req_items = parse_requirement(args.requirement)
        print(f"    Found {len(req_items)} requirement items")
        test_cases = generate_from_requirement(req_items)

    elif args.swagger:
        if parse_swagger is None:
            print("[ERROR] parse_swagger module not available")
            sys.exit(1)
        print(f"[*] Parsing Swagger spec: {args.swagger}")
        parsed = parse_swagger(args.swagger)
        endpoints = parsed.get('endpoints', [])
        print(f"    Found {len(endpoints)} endpoints")

        if args.auto_pytest:
            output_dir = output_path or 'generated_tests'
            generate_pytest_automation(parsed, output_dir)
            return
        if args.lang == 'java':
            output_dir = output_path or 'generated_tests'
            generate_java_automation(parsed, output_dir)
            return

        test_cases = generate_from_swagger(parsed)
        
        # Extended: security, performance, API chain cases
        try:
            sec_cases = generate_security_test_cases(parsed.get('endpoints', []))
            perf_cases = generate_performance_test_cases(parsed.get('endpoints', []))
            chain_cases = generate_api_chain_cases(
                parsed.get('api_chains', []), parsed.get('endpoints', [])
            )
            test_cases.extend(sec_cases)
            test_cases.extend(perf_cases)
            test_cases.extend(chain_cases)
        except Exception as e:
            print(f"    [WARN] Extended generation skipped: {e}")

    else:
        parser.print_help()
        sys.exit(1)

    # Batch mode: process multiple swagger specs
    if args.batch:
        import glob
        all_cases = []
        patterns = args.batch if args.batch else []
        if not patterns:
            patterns_input = input('Batch patterns (glob, space-separated): ').split()
            if not patterns_input:
                patterns_input = ['*.json', '*.yaml', '*.yml']
            patterns = patterns_input
        input_dir = Path(args.swagger).parent if args.swagger else Path('.')
        for pattern in patterns:
            for f_path in sorted(input_dir.glob(pattern)):
                try:
                    p = parse_swagger(str(f_path))
                    cases = generate_from_swagger(p)
                    try:
                        sec = generate_security_test_cases(p.get('endpoints',[]))
                        perf = generate_performance_test_cases(p.get('endpoints',[]))
                        chain = generate_api_chain_cases(p.get('api_chains',[]), p.get('endpoints',[]))
                        cases.extend(sec); cases.extend(perf); cases.extend(chain)
                    except: pass
                    print(f'  [{f_path.name}] {len(cases)} cases')
                    all_cases.extend(cases)
                except Exception as e:
                    print(f'  [ERR] {f_path.name}: {e}')
        test_cases = all_cases
        print(f'[*] Batch total: {len(test_cases)} cases from {len(patterns)} pattern(s)')

    # Coverage report
    try:
        source_info = args.swagger or args.requirement or 'unknown'
        source_type = 'swagger' if args.swagger else 'requirement'
        coverage = generate_coverage_report(test_cases, source_info, source_type)
        print(f"[*] Generated {len(test_cases)} test cases")
        print(f"    Coverage by type: {coverage['coverage_by_type']}")
        print(f"    Coverage by priority: {coverage['coverage_by_priority']}")
        print(f"    Risk level: {coverage['risk_level']}")
    except Exception:
        print(f"[*] Generated {len(test_cases)} test cases")
    
    for tc in test_cases[:5]:
        print(f"    [{tc['Priority']}] {tc['TestCaseID']}: {tc['Title'][:50]}")
    if len(test_cases) > 5:
        print(f"    ... and {len(test_cases) - 5} more")

    # Output JSON for debugging
    if args.output_json or not output_path:
        json_path = Path(output_path or 'testcases.json').with_suffix('.json')
        if not args.output:
            json_path = Path('testcases.json')
        json_path.write_text(json.dumps(test_cases, ensure_ascii=False, indent=2), encoding='utf-8')
        print(f"[*] JSON output saved to: {json_path}")

    # Export to file
    if output_path:
        output = Path(output_path)
        if not output.suffix:
            fmt_suffix = {'excel': '.xlsx', 'xmind': '.xmind', 'html': '.html'}
            output = output.with_suffix(fmt_suffix.get(args.format, '.xlsx'))

        fmt = args.format
        if output.suffix == '.xlsx':
            fmt = 'excel'
        elif output.suffix == '.xmind':
            fmt = 'xmind'

        if fmt == 'html':
            try:
                from to_html import generate_report
                generate_report(test_cases, str(output), args.title)
            except ImportError:
                print('[ERROR] to_html module not available')
                sys.exit(1)
        elif fmt == 'excel':
            if save_excel is None:
                print("[ERROR] openpyxl is required for Excel export.")
                print("  Install: pip install openpyxl")
                sys.exit(1)
            save_excel(test_cases, str(output), args.title)
        elif fmt == 'xmind':
            if save_xmind is None:
                print("[ERROR] to_xmind module not available")
                sys.exit(1)
            save_xmind(test_cases, str(output), args.title)

    print("[OK] Done!")


if __name__ == '__main__':
    main()
