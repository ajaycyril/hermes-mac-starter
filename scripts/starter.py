#!/usr/bin/env python3
"""Small, dependency-free preparation and acceptance tools. Never an agent router."""
import argparse
import ipaddress
import json
import os
from pathlib import Path
import platform
import shlex
import shutil
import socket
import subprocess
import sys
import time
import urllib.parse
import urllib.request

REPO = Path(__file__).resolve().parents[1]
MARKER = '.hermes-mac-starter'


def owned_root(value):
    path = Path(value).expanduser().resolve()
    if not (path / MARKER).is_file():
        raise ValueError('Root has no starter marker. Run init in a NEW directory first.')
    return path


def init_root(value):
    path = Path(value).expanduser()
    if path.is_symlink() or path.exists():
        raise ValueError('Refusing to modify an existing path. Choose a new directory.')
    path.mkdir(parents=True, mode=0o700)
    (path / MARKER).write_text('hermes-mac-starter-v1\n')
    for name in ['hermes', 'models', 'logs', 'results', 'vault/Personal', 'vault/Content', 'vault/Company', 'vault/Research']:
        (path / name).mkdir(parents=True, exist_ok=True)
    for name in ['Personal', 'Content', 'Company', 'Research']:
        (path / 'vault' / name / 'Overview.md').write_text(
            f'# {name}\n\n## Objective\n\n## Sources\n\n## Decisions\n\n## Next action\n')
    print(f'Prepared {path}. No runtime installed and no service started.')


def command_output(argv):
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=5).stdout.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return 'unavailable'


def doctor(port):
    with socket.socket() as probe:
        occupied = probe.connect_ex(('127.0.0.1', port)) == 0
    result = {'os': platform.system(), 'architecture': platform.machine(),
              'free_disk_gib': round(shutil.disk_usage(Path.home()).free / 2**30, 1),
              'chosen_port': port, 'port_in_use': occupied,
              'hermes': bool(shutil.which('hermes')), 'splash': bool(shutil.which('splash'))}
    if platform.system() == 'Darwin':
        result.update(chip=command_output(['sysctl','-n','machdep.cpu.brand_string']),
                      memory_bytes=command_output(['sysctl','-n','hw.memsize']),
                      swap=command_output(['sysctl','vm.swapusage']),
                      thermal=command_output(['pmset','-g','therm']))
    print(json.dumps(result, indent=2))


def local_url(value):
    parsed = urllib.parse.urlsplit(value)
    if parsed.scheme != 'http' or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError('Use a credential-free http://127.0.0.1:PORT/v1 endpoint.')
    try:
        if not ipaddress.ip_address(parsed.hostname or '').is_loopback:
            raise ValueError('Endpoint must be a literal loopback IP.')
    except ValueError:
        raise ValueError('Endpoint must be a literal loopback IP, not a hostname or public URL.')
    return value.rstrip('/')


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('Redirect refused: the benchmark is local-only.')


def request(base, route, payload=None):
    url = local_url(base) + route
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={'Content-Type':'application/json'})
    # Ignore environment proxy settings; never relay local test prompts through a proxy.
    return urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect()).open(req, timeout=180)


def tool_result(call):
    fn = call.get('function', {})
    if fn.get('name') != 'add_integers':
        raise ValueError('Unexpected tool name; nothing executed.')
    args = json.loads(fn['arguments'])
    if set(args) != {'a','b'} or any(type(v) is not int for v in args.values()):
        raise ValueError('Expected exactly two integer arguments.')
    if args != {'a':19,'b':23}:
        raise ValueError('Tool arguments did not match the acceptance task.')
    return str(args['a'] + args['b'])


def benchmark(base, repetitions):
    with request(base, '/models') as response:
        models = json.load(response)['data']
    if not models:
        raise ValueError('Endpoint returned no models.')
    if len(models) != 1:
        raise ValueError('Expected one served model; select a single-model endpoint.')
    model = models[0]['id']
    records = []
    for index in range(repetitions):
        start = time.monotonic(); first = None; usage = {}; chunks = []
        payload = {'model':model, 'messages':[{'role':'user','content':'In 60 words, explain why a project checkpoint helps an assistant resume work.'}],
                   'max_tokens':128, 'stream':True, 'stream_options':{'include_usage':True}}
        with request(base, '/chat/completions', payload) as response:
            for raw in response:
                if time.monotonic() - start > 180:
                    raise TimeoutError('Stream exceeded the 180-second test budget.')
                if not raw.startswith(b'data:'):
                    continue
                body = raw[5:].strip()
                if body == b'[DONE]':
                    break
                event = json.loads(body)
                if event.get('usage'):
                    usage = event['usage']
                for choice in event.get('choices', []):
                    content = choice.get('delta', {}).get('content')
                    if content:
                        first = first if first is not None else time.monotonic() - start
                        chunks.append(content)
        elapsed = time.monotonic() - start
        if not chunks:
            raise ValueError('No visible answer received; benchmark failed.')
        records.append({'run':index+1, 'elapsed_seconds':round(elapsed,3),
                        'first_visible_text_seconds':round(first,3), 'usage':usage})
    messages = [{'role':'user','content':'Use add_integers with a=19 and b=23, then report only the returned number.'}]
    tool = {'type':'function','function':{'name':'add_integers','description':'Add two integers.',
            'parameters':{'type':'object','properties':{'a':{'type':'integer'},'b':{'type':'integer'}},'required':['a','b'],'additionalProperties':False}}}
    start = time.monotonic()
    with request(base, '/chat/completions', {'model':model,'messages':messages,'tools':[tool],
                 'tool_choice':{'type':'function','function':{'name':'add_integers'}},'max_tokens':128}) as response:
        reply = json.load(response)['choices'][0]['message']
    calls = reply.get('tool_calls', [])
    if len(calls) != 1:
        raise ValueError('Expected exactly one structured tool call.')
    answer = tool_result(calls[0])
    messages += [reply, {'role':'tool','tool_call_id':calls[0]['id'],'content':answer}]
    with request(base, '/chat/completions', {'model':model,'messages':messages,'max_tokens':32}) as response:
        final = json.load(response)['choices'][0]['message'].get('content','').strip()
    if final != '42':
        raise ValueError('Tool continuation did not return exactly 42.')
    print(json.dumps({'model':model,'endpoint':base,'runs':records,'forced_tool_roundtrip_seconds':round(time.monotonic()-start,3),
                      'tool_result':final,'notes':'First run is not necessarily a cold load. Later runs may reuse cache. Forced tool test validates plumbing, not autonomous tool choice. No cloud requests.'},indent=2))


def model_command(root, port):
    pins = json.loads((REPO / 'versions.json').read_text())
    return ['splash','serve','--model',pins['target']['repo']+':'+pins['target']['quant'],
            '--revision',pins['target']['revision'],'--draft-model',pins['draft']['repo'],
            '--draft-revision',pins['draft']['revision'],'--host','127.0.0.1','--port',str(port),
            '--max-memory','8G','--max-context','64K','--max-concurrent-requests','1',
            '--idle-release','60s','--persistent-cache','--max-cache-disk','4G',
            '--max-cache-disk-writes','16G','--default-reasoning-effort','none','--thinking-token-budget','256','--weights','auto','--allow-idle-sleep']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', default=str(Path.home() / 'HermesLab'))
    sub = parser.add_subparsers(dest='action', required=True)
    sub.add_parser('init')
    d = sub.add_parser('doctor'); d.add_argument('--port', type=int, default=18080)
    m = sub.add_parser('model-command'); m.add_argument('--port', type=int, default=18080)
    b = sub.add_parser('benchmark'); b.add_argument('--url',default='http://127.0.0.1:18080/v1'); b.add_argument('--runs',type=int,choices=range(1,6),default=3)
    args = parser.parse_args()
    if args.action == 'init': init_root(args.root)
    elif args.action == 'doctor': doctor(args.port)
    elif args.action == 'model-command':
        root = owned_root(args.root)
        cache = os.environ.get('HF_HOME', str(root/'models'/'huggingface'))
        print('HF_HOME='+shlex.quote(cache)+' '+shlex.join(model_command(root,args.port)))
        print('# Run the command above in its own terminal. Ctrl+C stops only that server.')
    elif args.action == 'benchmark': benchmark(local_url(args.url), args.runs)


if __name__ == '__main__':
    try: main()
    except (ValueError, KeyError, TimeoutError, OSError) as error:
        print(f'ERROR: {error}', file=sys.stderr); sys.exit(1)
