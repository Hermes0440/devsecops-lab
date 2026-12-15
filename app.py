"""
devsecops-lab: Bilerek açık bırakılmış küçük bir eğitim uygulaması.

UYARI: Bu uygulamada kasıtlı güvenlik açıkları var. Yalnızca kendi
bilgisayarınızda veya GitHub Actions içinde çalıştırın; internete açık
bir sunucuya koymayın.

Açıkların yerini burada söylemiyoruz: her adımda bir güvenlik aracı
onları bulacak, siz de düzelteceksiniz.
"""
import os
import secrets
import sqlite3

from flask import Flask, render_template_string, request

SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

app = Flask(__name__)
app.config["SECRET_KEY"] = SECRET_KEY

DB_YOLU = "kullanicilar.db"

ANA_SAYFA = """
<!doctype html>
<title>devsecops-lab</title>
<h1>devsecops-lab</h1>
<h2>Giriş</h2>
<form method="post" action="/giris">
  <input name="kullanici" placeholder="kullanıcı adı">
  <input name="parola" type="password" placeholder="parola">
  <button>Giriş yap</button>
</form>
<h2>Arama</h2>
<form method="get" action="/ara">
  <input name="q" placeholder="aranacak kelime">
  <button>Ara</button>
</form>
"""


def veritabani_hazirla():
    conn = sqlite3.connect(DB_YOLU)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT, password TEXT)"
    )
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        conn.execute("INSERT INTO users (username, password) VALUES ('admin', 'Yonetici2026')")
        conn.execute("INSERT INTO users (username, password) VALUES ('ayse', 'Ayse1234')")
    conn.commit()
    conn.close()


@app.route("/")
def ana_sayfa():
    return ANA_SAYFA


@app.route("/giris", methods=["POST"])
def giris():
    kullanici = request.form.get("kullanici", "")
    parola = request.form.get("parola", "")
    conn = sqlite3.connect(DB_YOLU)
    sorgu = f"SELECT username FROM users WHERE username = '{kullanici}' AND password = '{parola}'"
    satir = conn.execute(sorgu).fetchone()
    conn.close()
    if satir:
        return f"<p>Hoş geldin, {satir[0]}.</p>"
    return "<p>Kullanıcı adı veya parola hatalı.</p>", 401


@app.route("/ara")
def ara():
    q = request.args.get("q", "")
    return render_template_string("<p>Aradığınız kelime: " + q + "</p>")


if __name__ == "__main__":
    veritabani_hazirla()
    app.run(host="0.0.0.0", port=5000, debug=True)
