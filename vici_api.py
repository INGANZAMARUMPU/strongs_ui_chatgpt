from flask import Flask, render_template, request, redirect, session
from flask_sock import Sock
from auth import authenticate
import vici_api as vici
import json, time

app = Flask(__name__)
app.secret_key = "CHANGE_ME_SUPER_SECRET"
sock = Sock(app)

def require_login(f):
    def wrapper(*args, **kwargs):
        if "user" not in session:
            return redirect("/login")
        return f(*args, **kwargs)
    wrapper.__name__ = f.__name__
    return wrapper

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        if authenticate(request.form["username"], request.form["password"]):
            session["user"] = request.form["username"]
            return redirect("/")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route("/")
@require_login
def dashboard():
    return render_template("dashboard.html",
        conns=vici.list_connections()
    )

@app.route("/edit/<name>")
@require_login
def edit(name):
    return render_template("edit.html",
        name=name,
        conf=vici.load_connection(name)
    )

@app.route("/create", methods=["POST"])
@require_login
def create():
    vici.save_connection(
        request.form["name"],
        {
            "local": request.form["local"],
            "remote": request.form["remote"],
            "local_addr": request.form["local_addr"],
            "remote_addr": request.form["remote_addr"],
            "psk": request.form["psk"]
        }
    )
    return redirect("/")

@app.route("/delete/<name>")
@require_login
def delete(name):
    vici.delete_connection(name)
    return redirect("/")

@app.route("/action/<name>/<cmd>")
@require_login
def action(name, cmd):
    if cmd == "up":
        vici.up(name)
    else:
        vici.down(name)
    return redirect("/")

# Websocket de monitoring temps réel
@sock.route('/ws')
def ws_status(ws):
    while True:
        status = json.dumps(vici.get_status())
        ws.send(status)
        time.sleep(2)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
