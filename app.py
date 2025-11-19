from flask import Flask, render_template, request, redirect, url_for, session, flash
from pam import pam
import vici
import json

app = Flask(__name__)
app.secret_key = "CHANGE_ME"

def is_logged():
    return "user" in session

def login_required(fn):
    def wrapper(*a, **k):
        if not is_logged():
            return redirect(url_for("login"))
        return fn(*a, **k)
    wrapper.__name__ = fn.__name__
    return wrapper

def client():
    return vici.Session()

##########################################
# AUTHENTIFICATION
##########################################
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = request.form["username"]
        p = request.form["password"]
        if pam().authenticate(u, p):
            session["user"] = u
            return redirect(url_for("index"))
        flash("Identifiants invalides", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

##########################################
# DASHBOARD
##########################################
@app.route("/")
@login_required
def index():
    s = client()
    conns = s.list_conns()
    sas = s.list_sas()
    secrets = s.list_secrets()
    return render_template("index.html", conns=conns, sas=sas, secrets=secrets)

##########################################
# CRUD CONNEXIONS
##########################################
@app.route("/edit/<name>", methods=["GET", "POST"])
@login_required
def edit(name):
    s = client()

    if request.method == "POST":
        cfg = {
            name: {
                "local_addrs": [request.form["local"]],
                "remote_addrs": [request.form["remote"]],
                "local": {"id": request.form["local_id"]},
                "remote": {"id": request.form["remote_id"]},
                "proposals": [request.form["ike_proposals"]],
                "children": {
                    request.form["child_name"]: {
                        "local_ts": ["0.0.0.0/0"],
                        "remote_ts": ["0.0.0.0/0"],
                        "esp_proposals": [request.form["esp_proposals"]]
                    }
                }
            }
        }
        s.load_conn(cfg)
        flash("Connexion enregistrée", "success")
        return redirect(url_for("index"))

    conns = client().list_conns()
    current = conns.get(name, {})

    return render_template("edit.html", name=name, conn=current)

##########################################
# DELETE
##########################################
@app.route("/delete/<name>")
@login_required
def delete(name):
    s = client()
    s.unload_conn({"name": name})
    flash("Connexion supprimée", "info")
    return redirect(url_for("index"))

##########################################
# START / STOP
##########################################
@app.route("/start/<name>")
@login_required
def start(name):
    s = client()
    s.initiate({"ike": name})
    flash("Connexion démarrée", "success")
    return redirect(url_for("index"))

@app.route("/stop/<name>")
@login_required
def stop(name):
    s = client()
    s.terminate({"ike": name})
    flash("Connexion stoppée", "warning")
    return redirect(url_for("index"))

##########################################
# SECRETS (PSK)
##########################################
@app.route("/secrets", methods=["GET","POST"])
@login_required
def secrets():
    s = client()

    if request.method == "POST":
        cfg = {
            request.form["name"]: {
                "id": [request.form["local_id"]],
                "secret": request.form["secret"]
            }
        }
        s.load_secret(cfg)
        flash("Secret ajouté", "success")
        return redirect(url_for("secrets"))

    return render_template("secrets.html", secrets=s.list_secrets())

@app.route("/secret/delete/<name>")
@login_required
def secret_delete(name):
    s = client()
    s.unload_secret({"name": name})
    flash("Secret supprimé", "info")
    return redirect(url_for("secrets"))

##########################################

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=True)
