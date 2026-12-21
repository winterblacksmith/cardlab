"""One local table. Bind loopback only."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
from app.blackjack import Table,total
from app.advisor import analysis
from app.native import river

table=Table()


def controller(data):
    global table
    action=data.get('action')
    if action=='river':
        pot,call=data.get('pot',90),data.get('call',30)
        if type(pot) is not int or type(call) is not int or not 1<=call<=pot<=1000000:
            raise ValueError('Invalid pot or call')
        weight=float(data['weight'])
        if not 0<=weight<=100:
            raise ValueError('Bad range')
        weights=None if data['uniform'] else {('Ks','Kd'):weight,('Qs','Qd'):100-weight}
        return river(['As','Ah'],'Kc 7d 4h 2s 9c'.split(),pot,call,weights)
    if action=='reset':
        table=Table()
    elif action=='deal':
        table.deal(data.get('bet',1))
    elif action:
        table.act(action)
    view=table.view()
    return dict(view,total=total(view['player']),analysis=analysis(view))


class Handler(BaseHTTPRequestHandler):
    def reply(self,body,kind='application/json',status=200):
        self.send_response(status)
        self.send_header('Content-Type',kind)
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path!='/':
            return self.send_error(404)
        from page import page
        self.reply(page().encode(),'text/html; charset=utf-8')

    def do_POST(self):
        if (self.path!='/api' or self.headers.get('Content-Type')!='application/json'
                or self.headers.get('Host')!='127.0.0.1:8765'):
            return self.send_error(403)
        try:
            size=int(self.headers['Content-Length'])
            if not 0<size<2048:
                raise ValueError()
            body=json.dumps(controller(json.loads(self.rfile.read(size)))).encode()
            self.reply(body)
        except (ValueError,TypeError,KeyError,AttributeError):
            self.reply(b'{"error":"Invalid move"}',status=400)


if __name__=='__main__':
    print('http://127.0.0.1:8765',flush=True)
    HTTPServer(('127.0.0.1',8765),Handler).serve_forever()
