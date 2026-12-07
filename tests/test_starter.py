import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

spec = importlib.util.spec_from_file_location('starter',Path(__file__).resolve().parents[1]/'scripts/starter.py')
s = importlib.util.module_from_spec(spec); spec.loader.exec_module(s)


class LocalAPI(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b'{"data":[{"id":"test-model"}]}')
    def do_POST(self):
        payload=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.send_response(200); self.end_headers()
        if payload.get('stream'):
            for event in [{'choices':[{'delta':{'content':'A saved checkpoint supports recovery.'}}]}, {'choices':[], 'usage':{'prompt_tokens':12,'completion_tokens':7}}]:
                self.wfile.write(('data: '+json.dumps(event)+'\n\n').encode())
            self.wfile.write(b'data: [DONE]\n\n')
        elif payload.get('tools'):
            self.wfile.write(json.dumps({'choices':[{'message':{'role':'assistant','content':None,'tool_calls':[{'id':'one','type':'function','function':{'name':'add_integers','arguments':'{"a":19,"b":23}'}}]}}]}).encode())
        else:
            self.wfile.write(b'{"choices":[{"message":{"role":"assistant","content":"42"}}]}')


class StarterTests(unittest.TestCase):
    def test_existing_directory_preserved(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'keep.txt';p.write_text('untouched')
            with self.assertRaises(ValueError): s.init_root(td)
            self.assertEqual(p.read_text(),'untouched')
    def test_new_root_and_vault(self):
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
            p=Path(td)/'lab';s.init_root(str(p))
            self.assertEqual(s.owned_root(str(p)),p.resolve())
            self.assertTrue((p/'vault/Company/Overview.md').is_file())
    def test_symlink_refused(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'link';p.symlink_to(Path(td)/'missing')
            with self.assertRaises(ValueError): s.init_root(str(p))
    def test_only_loopback_and_no_secrets(self):
        for url in ['https://api.openai.com/v1','http://example.com/v1','http://127.0.0.1.evil/v1','http://user:pass@127.0.0.1/v1','http://127.0.0.1/v1?key=secret','http://localhost/v1']:
            with self.subTest(url=url), self.assertRaises(ValueError): s.local_url(url)
        self.assertEqual(s.local_url('http://127.0.0.1:18080/v1/'),'http://127.0.0.1:18080/v1')
    def test_redirect_refused(self):
        with self.assertRaises(ValueError): s.NoRedirect().redirect_request(None,None,302,'',{},'https://example.com')
    def test_arbitrary_tools_refused(self):
        for call in [{'function':{'name':'shell','arguments':'{}'}},{'function':{'name':'add_integers','arguments':'{"a":true,"b":23}'}},{'function':{'name':'add_integers','arguments':'{"a":19,"b":24}'}}]:
            with self.assertRaises(ValueError): s.tool_result(call)
    def test_pinned_single_generation_command(self):
        command=s.model_command(Path('/tmp/lab'),18080)
        self.assertIn('--revision',command)
        self.assertEqual(command[command.index('--host')+1],'127.0.0.1')
        self.assertEqual(command[command.index('--max-concurrent-requests')+1],'1')
    def test_complete_mock_roundtrip(self):
        server=ThreadingHTTPServer(('127.0.0.1',0),LocalAPI)
        worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
        try:
            out=io.StringIO()
            with contextlib.redirect_stdout(out):s.benchmark(f'http://127.0.0.1:{server.server_port}/v1',2)
            result=json.loads(out.getvalue());self.assertEqual(result['tool_result'],'42');self.assertEqual(len(result['runs']),2)
            self.assertEqual(result['runs'][0]['usage']['completion_tokens'],7)
        finally:server.shutdown();server.server_close();worker.join()


if __name__=='__main__':unittest.main()
