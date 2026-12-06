#!/usr/bin/env python3
"""Faux serveur OpenAI pour tester bench2.py sans modèle : réponses connues selon la question. Usage : fake_server.py PORT"""
import json, sys, re, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        self.send_response(200); self.send_header('Content-Length', '2'); self.end_headers(); self.wfile.write(b'ok')
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        q = b['messages'][-1]['content']
        if isinstance(q, list): q = ' '.join(p.get('text', '') for p in q if isinstance(p, dict))
        if 'multiple choice' in q or 'choix multiple' in q: ans = 'Step by step... The answer is (A).' if 'Question:' in q else 'Étape par étape... La réponse est (B).'
        elif 'boxed' in q: ans = 'So the result is \\boxed{70}.'
        elif 'python code block' in q:
            m = re.search(r'def (\w+)\(', q); ans = '```python\ndef ' + (m.group(1) if m else 'f') + '(*a, **k):\n    return None\n```'
        else: ans = 'Voici une réponse courte sans virgule.'
        time.sleep(0.05)
        out = {'choices': [{'message': {'role': 'assistant', 'content': ans, 'reasoning_content': 'je réfléchis'}, 'finish_reason': 'stop'}],
               'usage': {'prompt_tokens': len(q) // 4, 'completion_tokens': 42}}
        d = json.dumps(out).encode(); self.send_response(200); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(d))); self.end_headers(); self.wfile.write(d)
ThreadingHTTPServer(('127.0.0.1', int(sys.argv[1])), H).serve_forever()
