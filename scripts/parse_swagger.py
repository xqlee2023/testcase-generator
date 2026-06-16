#!/usr/bin/env python3
"""
Parse Swagger/OpenAPI specifications and extract API endpoint information
for test case generation.

Supports: OpenAPI 2.0 (Swagger), OpenAPI 3.0, OpenAPI 3.1
Input formats: JSON, YAML

Output: A list of API endpoint items, each containing:
  - path: API path
  - method: HTTP method
  - operation_id: Operation ID
  - summary: Endpoint summary
  - parameters: List of parameters
  - request_body: Request body schema info
  - responses: Response codes and schemas
  - tags: Tags for grouping
  - security: Security requirements
"""

import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import urljoin
from collections import defaultdict

try:
    import yaml
except ImportError:
    yaml = None


def _load_spec(file_path: str) -> dict:
    """Load and parse an OpenAPI/Swagger spec file."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Spec file not found: {file_path}")

    text = path.read_text(encoding='utf-8')
    suffix = path.suffix.lower()

    if suffix in ('.json',):
        return json.loads(text)
    elif suffix in ('.yaml', '.yml'):
        if yaml is None:
            raise ImportError(
                "PyYAML is required to parse YAML files. "
                "Install it with: pip install pyyaml"
            )
        return yaml.safe_load(text)
    else:
        # Try JSON first, then YAML
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            if yaml:
                result = yaml.safe_load(text)
                if result:
                    return result
            raise ValueError(f"Unsupported file format: {suffix}")


def _resolve_ref(ref: str, spec: dict) -> dict:
    """Resolve a JSON Reference ($ref) within the spec."""
    if not ref.startswith('#/'):
        return {'$ref': ref}
    parts = ref.lstrip('#/').split('/')
    current = spec
    for part in parts:
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return {'$ref': ref}
    if isinstance(current, dict) and '$ref' in current:
        return _resolve_ref(current['$ref'], spec)
    return current if isinstance(current, dict) else {'value': current}


def _resolve_schema(schema: dict, spec: dict, visited: set = None) -> dict:
    """Resolve a schema, following $ref references."""
    if visited is None:
        visited = set()
    if not isinstance(schema, dict):
        return schema
    if '$ref' in schema:
        ref_str = schema['$ref']
        if ref_str in visited:
            return {'type': 'object', 'description': f'(circular ref: {ref_str})'}
        visited.add(ref_str)
        resolved = _resolve_ref(ref_str, spec)
        return _resolve_schema(resolved, spec, visited)
    return schema


def _extract_parameters(params: list, spec: dict) -> list[dict]:
    """Extract parameter information from OpenAPI parameter list."""
    result = []
    if not params:
        return result
    for param in params:
        if '$ref' in param:
            param = _resolve_ref(param['$ref'], spec)
        schema = _resolve_schema(param.get('schema', {}), spec)
        result.append({
            'name': param.get('name', ''),
            'in': param.get('in', ''),
            'required': param.get('required', False),
            'description': param.get('description', ''),
            'type': schema.get('type', param.get('type', 'string')),
            'schema': schema if schema.get('type') else param.get('type', 'string'),
        })
    return result


def _extract_request_body(body: dict, spec: dict) -> dict:
    """Extract request body information."""
    if not body:
        return {}
    if '$ref' in body:
        body = _resolve_ref(body['$ref'], spec)

    content = body.get('content', {})
    schema_info = {}
    for media_type, media_type_obj in content.items():
        schema = _resolve_schema(media_type_obj.get('schema', {}), spec)
        schema_info[media_type] = schema if schema else {}

    return {
        'required': body.get('required', False),
        'description': body.get('description', ''),
        'content': schema_info,
    }


def _extract_responses(responses: dict, spec: dict) -> dict:
    """Extract response information."""
    result = {}
    if not responses:
        return result
    for status_code, response in responses.items():
        if '$ref' in response:
            response = _resolve_ref(response['$ref'], spec)
        content = response.get('content', {})
        schema_info = {}
        for media_type, media_type_obj in content.items():
            schema = _resolve_schema(media_type_obj.get('schema', {}), spec)
            schema_info[media_type] = schema if schema else {}

        result[status_code] = {
            'description': response.get('description', ''),
            'content': schema_info,
        }
    return result


def _extract_security(security: list, spec: dict) -> list[dict]:
    """Extract security requirements."""
    result = []
    if not security:
        return result
    for req in security:
        for scheme_name, scopes in req.items():
            result.append({
                'scheme': scheme_name,
                'scopes': scopes,
            })
    return result

# ── API Intelligence: Resource, CRUD, Dependency, Chain Detection ──

_CRUD_METHOD_MAP = {
    'POST': 'create',
    'GET': 'query',
    'GET_BY_ID': 'get',
    'PUT': 'update',
    'PATCH': 'partial_update',
    'DELETE': 'delete',
}

_AUTH_PATH_PATTERNS = [
    'login', 'signin', 'auth', 'token', 'oauth', 'authorize',
    'register', 'signup', 'logout', 'signout', 'refresh',
    '登录', '注册', '授权',
]


def _extract_resource_name(path: str) -> str:
    clean = re.sub(r'\{[^}]+\}', '', path)
    segments = [s for s in clean.split('/') if s and not s.startswith('{')]
    if not segments:
        return 'root'
    resource_segments = [
        s for s in segments
        if s.lower() not in ('api', 'rest', 'service', 'public')
        and not re.match(r'^v\d+$', s)
    ]
    return resource_segments[0] if resource_segments else (segments[-1] if segments else 'root')


def _is_auth_endpoint(method: str, path: str, summary: str, tags: list) -> bool:
    text = f"{path} {method} {' '.join(tags)} {summary}".lower()
    return any(p in text for p in _AUTH_PATH_PATTERNS)


def _detect_crud_flows(endpoints: list) -> dict:
    for ep in endpoints:
        ep['resource'] = _extract_resource_name(ep['path'])
        ep['is_auth'] = _is_auth_endpoint(
            ep['method'], ep['path'], ep.get('summary', ''), ep.get('tags', [])
        )
    groups = defaultdict(lambda: {'operations': defaultdict(list)})
    for ep in endpoints:
        groups[ep['resource']]['operations'][ep['method']].append(ep)
    results = {}
    for resource, group in sorted(groups.items()):
        ops = set(group['operations'].keys())
        crud_present = set()
        for method, crud_op in _CRUD_METHOD_MAP.items():
            if method in ops:
                crud_present.add(crud_op)
        if 'GET' in ops:
            has_single = any('{' in ep['path'] for ep in group['operations']['GET'])
            has_list = any('{' not in ep['path'] for ep in group['operations']['GET'])
            if has_single: crud_present.add('get')
            if has_list: crud_present.add('query')
        all_crud = {'create', 'query', 'get', 'update', 'partial_update', 'delete'}
        missing = sorted(all_crud - crud_present)
        results[resource] = {
            'methods': sorted(ops),
            'crud_coverage': sorted(crud_present),
            'has_full_crud': len(crud_present) >= 4,
            'missing_ops': missing,
            'endpoint_count': sum(len(v) for v in group['operations'].values()),
            'resource_name': resource,
        }
    return results


def _detect_api_dependencies(endpoints: list) -> list:
    deps = []
    auth_eps = [ep for ep in endpoints if ep.get('is_auth')]
    protected_eps = [ep for ep in endpoints if not ep.get('is_auth') and ep.get('security')]
    if auth_eps:
        for prot in protected_eps[:5]:
            deps.append({
                'from': f"{auth_eps[0]['method']} {auth_eps[0]['path']}",
                'to': f"{prot['method']} {prot['path']}",
                'type': 'auth_required',
            })
    # Path-parameter parent dependency
    resources_by_path = {}
    for ep in endpoints:
        base = re.sub(r'\{[^}]+\}', '', ep['path']).rstrip('/')
        parent = '/'.join(base.split('/')[:-1]) if '/' in base else ''
        if parent:
            resources_by_path.setdefault(parent, set()).add(ep.get('resource', ''))
    return deps


def _build_api_chains(endpoints: list, resource_groups: dict, auth_endpoints: list) -> list:
    chains = []
    for resource, info in resource_groups.items():
        if info['endpoint_count'] < 2:
            continue
        operations = info['crud_coverage']
        order = ['create', 'query', 'get', 'update', 'delete']
        chain_steps = [op for op in order if op in operations]
        if len(chain_steps) >= 2:
            chains.append({
                'name': f"{resource}_lifecycle",
                'resource': resource,
                'steps': chain_steps,
                'type': 'crud_lifecycle',
            })
    # Cross-resource dependency chains
    resources = list(resource_groups.keys())
    if len(resources) >= 2:
        chains.append({
            'name': 'cross_resource_flow',
            'resource': ' > '.join(resources[:3]),
            'steps': ['auth'] + [f"{r}_operation" for r in resources[:3]],
            'type': 'cross_resource',
        })
    return chains


def _compute_coverage_score(resource_groups: dict, endpoints: list) -> dict:
    total = len(endpoints)
    resources = len(resource_groups)
    full_crud = sum(1 for r in resource_groups.values() if r['has_full_crud'])
    gaps = [
        {'resource': r, 'missing': info['missing_ops'], 'existing_count': info['endpoint_count']}
        for r, info in resource_groups.items() if info['missing_ops']
    ]
    return {
        'total_endpoints': total,
        'total_resources': resources,
        'resources_with_full_crud': full_crud,
        'coverage_percentage': round((full_crud / max(resources, 1)) * 100, 1),
        'gaps': gaps,
    }


def parse_swagger(file_path: str) -> dict:
    """
    Parse a Swagger/OpenAPI specification file and return structured API information.

    Args:
        file_path: Path to the spec file (.json, .yaml, .yml)

    Returns:
        Dict with keys:
          - info: API info (title, version, description)
          - servers: List of server URLs
          - endpoints: List of parsed endpoint dicts
          - schemas: Dict of component schemas (simplified)
    """
    spec = _load_spec(file_path)

    # Get API info
    info = spec.get('info', {})
    api_info = {
        'title': info.get('title', ''),
        'version': info.get('version', ''),
        'description': info.get('description', ''),
    }

    # Get servers/base URL
    servers = []
    if 'servers' in spec:
        # OpenAPI 3.x
        for s in spec.get('servers', []):
            servers.append(s.get('url', ''))
    elif 'host' in spec:
        # Swagger 2.0
        host = spec.get('host', '')
        base_path = spec.get('basePath', '')
        scheme = (spec.get('schemes', ['https'])[0])
        servers.append(f"{scheme}://{host}{base_path}")

    # Get all paths
    paths = spec.get('paths', {})
    endpoints = []

    for path, path_item in paths.items():
        if not path_item:
            continue
        for method in ('get', 'post', 'put', 'delete', 'patch', 'options', 'head'):
            operation = path_item.get(method)
            if not operation:
                continue
            if '$ref' in operation:
                operation = _resolve_ref(operation['$ref'], spec)

            # Get shared path parameters
            path_params = path_item.get('parameters', [])

            endpoint = {
                'path': path,
                'method': method.upper(),
                'operation_id': operation.get('operationId', ''),
                'summary': operation.get('summary', ''),
                'description': operation.get('description', ''),
                'tags': operation.get('tags', []),
                'deprecated': operation.get('deprecated', False),
                'parameters': _extract_parameters(
                    path_params + operation.get('parameters', []), spec
                ),
                'request_body': _extract_request_body(
                    operation.get('requestBody', {}), spec
                ),
                'responses': _extract_responses(
                    operation.get('responses', {}), spec
                ),
                'security': _extract_security(
                    operation.get('security', spec.get('security', [])), spec
                ),
            }
            endpoints.append(endpoint)

    # API Intelligence
    resource_groups = _detect_crud_flows(endpoints)
    api_dependencies = _detect_api_dependencies(endpoints)
    auth_eps = [ep for ep in endpoints if ep.get('is_auth')]
    api_chains = _build_api_chains(endpoints, resource_groups, auth_eps)
    coverage_score = _compute_coverage_score(resource_groups, endpoints)

    # Get schemas
    schemas = {}
    if 'components' in spec and 'schemas' in spec['components']:
        schemas = spec['components']['schemas']
    elif 'definitions' in spec:
        schemas = spec['definitions']

    return {
        'info': api_info,
        'servers': servers,
        'resource_groups': resource_groups,
        'api_dependencies': api_dependencies,
        'api_chains': api_chains,
        'coverage_score': coverage_score,
        'endpoints': endpoints,
        'schemas': schemas,
    }


def main():
    if len(sys.argv) < 2:
        print("Usage: parse_swagger.py <spec_file> [--json] [--tags TAG1,TAG2]")
        sys.exit(1)

    file_path = sys.argv[1]
    result = parse_swagger(file_path)

    # Filter by tags if requested
    tag_filter = None
    for arg in sys.argv[2:]:
        if arg.startswith('--tags='):
            tag_filter = arg.split('=', 1)[1].split(',')
            break
        elif arg == '--tags' and len(sys.argv) > sys.argv.index(arg) + 1:
            idx = sys.argv.index(arg)
            tag_filter = sys.argv[idx + 1].split(',')

    if tag_filter:
        result['endpoints'] = [
            ep for ep in result['endpoints']
            if any(t in ep['tags'] for t in tag_filter)
        ]

    if '--json' in sys.argv:
        print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
    else:
        api = result['info']
        print(f"API: {api['title']} v{api['version']}")
        print(f"Server(s): {', '.join(result['servers'])}")
        print(f"Endpoints: {len(result['endpoints'])}")
        for ep in result['endpoints']:
            tags_str = ', '.join(ep['tags']) if ep['tags'] else 'untagged'
            params_count = len(ep['parameters'])
            print(f"  [{ep['method']}] {ep['path']}  ({tags_str})")
            if ep.get('summary'):
                print(f"    -> {ep['summary']}")
            if params_count:
                print(f"    params: {params_count}, request_body: {'yes' if ep['request_body'] else 'no'}")


if __name__ == '__main__':
    main()
