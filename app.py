from queue import Queue
from threading import Thread

from flask import Flask, render_template
from flask_sock import Sock

app = Flask(__name__)
sock = Sock(app)


@app.route('/')
def index():
    return render_template("index.html", screens=list(datas.keys()))


@app.route('/test')
def hello_world():  # put application's code here
    return render_template("test.html")


@app.route('/new')
def new():
    return render_template("new.html")


@app.route('/share/<string:name>')
def share(name):
    return render_template("share.html", name=name)


datas = {}


@sock.route('/share/<string:name>')
def ws_share(ws, name):
    try:
        if name in datas:
            ws.send("ERR")
            return
        ws.send("OK")
        status = datas[name] = []
        while True:
            data = ws.receive()
            for q in status:
                q.put(data)
            if data == "over":
                datas.pop(name)
                break
    except:
        try:
            ws.send("ERR")
        except:
            pass
        try:
            for q in datas[name]:
                q.put("over")
            datas.pop(name)
        except:
            pass
        try:
            ws.close()
        except:
            pass


@app.route('/watch/<string:name>')
def watch(name):
    return render_template("watch.html", name=name)


@sock.route('/watch/<string:name>')
def ws_watch(ws, name):
    if name not in datas:
        ws.send("over")
        return
    q = Queue()
    datas[name].append(q)

    def recv(ws, q):
        try:
            while True:
                if ws.receive() == "exit":
                    q.put("over")
                    break
        except:
            pass

    Thread(target=recv, args=(ws, q)).start()
    while True:
        data = q.get()
        ws.send(data)
        if data == "over":
            if name in datas:
                datas[name].remove(q)
            ws.close()
            return


if __name__ == '__main__':
    app.run("0.0.0.0", 443, True, ssl_context=("server.crt", "server.key"))
