#!/usr/bin/env python3
"""Export Swagger/OpenAPI spec to Postman Collection v2.1."""

import json, os, sys, re
from pathlib import Path
from urllib.parse import urlparse

try:
    import yaml
except ImportError:
    yaml = None


def load_spec(file_path):
    path = Path(file_path)
    text = path.read_text(encoding='utf-8')
    suffix = path.suffix.lower()
    if suffix == '.json':
        return json.loads(text)
    elif suffix in ('.yaml', '.yml'):
        if yaml is None:
            raise ImportError('PyYAML required. pip install pyyaml')
        return yaml.safe_load(text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        if yaml:
            return yaml.safe_load(text)
        raise ValueError(f'Unsupported format: {suffix}')


def build_url(path_, method, spec, parameters):
    servers = spec.get('servers', [{'url': 'http://localhost'}])
    base_url = servers[0].get('url', 'http://localhost') if servers else 'http://localhost'
    parsed = urlparse(base_url)
    scheme = parsed.scheme or 'https'
    host = parsed.hostname or 'localhost'
    port = parsed.port
    base_path = parsed.path.rstrip('/') if parsed.path else ''
    full_path = base_path + path_ if base_path else path_
    host_parts = [host]
    if port:
        host_parts.append(str(port))
    path_parts = [p.replace('{', ':').replace('}', '') for p in full_path.split('/') if p]
    query_params = []
    for p in parameters:
        if p.get('in') == 'query':
            val = p.get('schema', {}).get('example', '') or p.get('example', '')
            query_params.append({
                'key': p['name'], 'value': str(val),
                'description': p.get('description', ''),
                'disabled': not p.get('required', False)
            })
    sep = ':'
    raw_url = scheme + '://' + sep.join(host_parts)
    if base_path:
        raw_url += '/'
    raw_url += '/'.join(path_parts)
    url_obj = {'raw': raw_url, 'protocol': scheme, 'host': host_parts, 'path': path_parts}
    if query_params:
        url_obj['query'] = query_params
    if port:
        url_obj['port'] = str(port)
    return url_obj


def gen_example(schema, spec, depth=0):
    if depth > 3 or not schema:
        return None
    if '$ref' in schema:
        parts = schema['$ref'].lstrip('#/').split('/')
        cur = spec
        for p in parts:
            if isinstance(cur, dict):
                cur = cur.get(p, {})
        return gen_example(cur, spec, depth)
    t = schema.get('type', 'object')
    if schema.get('example'):
        return schema['example']
    if t == 'object':
        result = {}
        for k, v in schema.get('properties', {}).items():
            val = gen_example(v, spec, depth + 1)
            if val is not None:
                result[k] = val
        return result if result else {'id': 1, 'name': 'example'}
    if t == 'array':
        item = schema.get('items', {})
        ex = gen_example(item, spec, depth + 1)
        return [ex] if ex else []
    if t == 'string':
        enum = schema.get('enum', [])
        if enum:
            return enum[0]
        fmt = schema.get('format', '')
        if fmt == 'email':
            return 'user@example.com'
        if fmt in ('uri', 'url'):
            return 'https://example.com'
        if fmt == 'date':
            return '2024-01-01'
        if fmt == 'date-time':
            return '2024-01-01T00:00:00Z'
        if fmt == 'password':
            return '********'
        return schema.get('default', 'example')
    if t in ('integer', 'number'):
        return schema.get('default', 1)
    if t == 'boolean':
        return schema.get('default', True)
    return None


def build_body(operation, spec):
    body = operation.get('requestBody', {})
    if not body:
        return None
    content = body.get('content', {})
    if not content:
        return None
    media_type = 'application/json'
    if media_type not in content and content:
        media_type = list(content.keys())[0]
    media_obj = content.get(media_type, {})
    schema = media_obj.get('schema', {})
    example = gen_example(schema, spec)
    return {
        'mode': 'raw',
        'raw': json.dumps(example or {}, ensure_ascii=False, indent=2),
        'options': {'raw': {'language': 'json'}}
    }


def convert(spec):
    info = spec.get('info', {})
    title = info.get('title', 'API')
    version = info.get('version', '1.0')
    collection = {
        'info': {
            'name': title + ' v' + version,
            'description': info.get('description', ''),
            'version': version,
            'schema': 'https://schema.getpostman.com/json/collection/v2.1.0/collection.json'
        },
        'item': [],
    }
    # Auth
    schemes = spec.get('components', {}).get('securitySchemes', {})
    for name, scheme in schemes.items():
        if scheme.get('type') == 'http' and scheme.get('scheme') == 'bearer':
            collection['auth'] = {
                'type': 'bearer',
                'bearer': [{'key': 'token', 'value': '{{auth_token}}', 'type': 'string'}]
            }
            break
        elif scheme.get('type') == 'apiKey':
            collection['auth'] = {
                'type': 'apikey',
                'apikey': [{'key': scheme.get('name', 'api_key'), 'value': '{{api_key}}', 'in': scheme.get('in', 'header')}]
            }
            break
    # Group by tag
    tagged = {}
    untagged = []
    for path_, item in spec.get('paths', {}).items():
        if not item:
            continue
        for method in ('get', 'post', 'put', 'delete', 'patch', 'options', 'head'):
            op = item.get(method)
            if not op:
                continue
            all_params = item.get('parameters', []) + op.get('parameters', [])
            tags = op.get('tags', [])
            if tags:
                for tag in tags:
                    tagged.setdefault(tag, []).append((path_, method.upper(), op, all_params))
            else:
                untagged.append((path_, method.upper(), op, all_params))
    # Build tag folders
    for tag in sorted(tagged.keys()):
        folder = {'name': tag, 'item': []}
        for path_, method, op, params in tagged[tag]:
            summary = op.get('summary', '') or op.get('operationId', '') or (method + ' ' + path_)
            url_obj = build_url(path_, method, spec, params)
            headers = []
            if collection.get('auth'):
                headers.append({'key': 'Authorization', 'value': 'Bearer {{auth_token}}', 'type': 'text'})
            body = build_body(op, spec)
            if body:
                headers.append({'key': 'Content-Type', 'value': 'application/json', 'type': 'text'})
            item = {
                'name': summary,
                'request': {
                    'method': method,
                    'header': headers,
                    'url': url_obj,
                    'description': op.get('description', '')
                }
            }
            if body:
                item['request']['body'] = body
            folder['item'].append(item)
        if folder['item']:
            collection['item'].append(folder)
    # Untagged items
    for path_, method, op, params in untagged:
        summary = op.get('summary', '') or op.get('operationId', '') or (method + ' ' + path_)
        url_obj = build_url(path_, method, spec, params)
        headers = []
        body = build_body(op, spec)
        item = {
            'name': summary,
            'request': {'method': method, 'header': headers, 'url': url_obj}
        }
        if body:
            item['request']['body'] = body
            item['request']['header'].append({'key': 'Content-Type', 'value': 'application/json', 'type': 'text'})
        collection['item'].append(item)
    # Variables
    collection['variable'] = [
        {'key': 'auth_token', 'value': '', 'type': 'string'},
        {'key': 'base_url', 'value': spec.get('servers', [{'url': 'http://localhost'}])[0].get('url', 'http://localhost'), 'type': 'string'}
    ]
    return collection


def save(swagger_file, output_path):
    spec = load_spec(swagger_file)
    collection = convert(spec)
    if not output_path.endswith('.json'):
        output_path += '.json'
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(collection, f, ensure_ascii=False, indent=2)
    folders = sum(1 for i in collection.get('item', []) if 'item' in i)
    items = sum(len(i.get('item', [])) for i in collection.get('item', []) if 'item' in i)
    root_items = sum(1 for i in collection.get('item', []) if 'request' in i)
    print(f'[OK] Postman Collection: {output_path}')
    print(f'     Endpoints: {items + root_items}, Folders: {folders}')


def main():
    if len(sys.argv) < 3:
        print('Usage: to_postman.py <swagger_file> <output_path>')
        sys.exit(1)
    save(sys.argv[1], sys.argv[2])


if __name__ == '__main__':
    main()
