from flask import Flask, render_template_string, request, redirect, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.secret_key = "gestor-pro-2026-secreto"
app.config["SQLALCHEMY_DATABASE_URI"] = "postgresql://neondb_owner:npg_rGFtVz1DS7pm@ep-snowy-unit-bo4tro8k-pooler.c-11.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

# ==================== MODELS ====================
class Usuario(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    senha = db.Column(db.String(200), nullable=False)
    tipo = db.Column(db.String(20), default="funcionario")
    ativo = db.Column(db.Boolean, default=True)

class Configuracao(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome_negocio = db.Column(db.String(120), default="Gestor Pro")
    moeda = db.Column(db.String(10), default="Kz")
    meta_venda = db.Column(db.Float, default=0)
    meta_lucro = db.Column(db.Float, default=0)
    valor_caixa_dia = db.Column(db.Float, default=0)
    modo_venda = db.Column(db.String(20), default="retalho")
    usar_fechar_dia = db.Column(db.Boolean, default=True)
    usar_compras = db.Column(db.Boolean, default=True)
    usar_restos = db.Column(db.Boolean, default=True)
    usar_lucro = db.Column(db.Boolean, default=True)
    usar_categorias = db.Column(db.Boolean, default=True)
    usar_ranking = db.Column(db.Boolean, default=True)

# ==================== TEMPLATE ====================
T = r"""<!DOCTYPE html>
<html lang="pt">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{ titulo or "Gestor Pro" }}</title>
<style>
*{box-sizing:border-box;margin:0;padding:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
:root{--bg:#0f172a;--card:#1e293b;--text:#e2e8f0;--muted:#94a3b8;--blue:#38bdf8;--border:#334155}
body{background:var(--bg);color:var(--text);min-height:100vh}
a{color:inherit;text-decoration:none}
.wrap{max-width:900px;margin:0 auto;padding:16px}
.top{background:var(--card);border-bottom:1px solid var(--border);padding:14px 16px;margin-bottom:16px}
.top h1{font-size:1.15rem;color:var(--blue)}
.top .sub{font-size:.8rem;color:var(--muted);margin-top:2px}
.nav{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.nav a{background:#334155;padding:6px 12px;border-radius:16px;font-size:.78rem}
.nav a:hover{background:#0ea5e9;color:#fff}
.card{background:var(--card);border:1px solid var(--border);border-radius:14px;padding:18px;margin-bottom:14px}
.card h2{font-size:1rem;color:var(--blue);margin-bottom:12px}
label{display:block;font-size:.8rem;color:var(--muted);margin:10px 0 4px}
input,select,button,textarea{width:100%;padding:10px 12px;border-radius:10px;border:1px solid var(--border);background:#0f172a;color:var(--text);font-size:14px;margin-bottom:6px}
button{background:linear-gradient(135deg,#0284c7,#0ea5e9);color:#fff;border:none;font-weight:600;cursor:pointer;margin-top:8px}
.flash{background:#14532d;color:#bbf7d0;padding:10px 14px;border-radius:10px;margin-bottom:12px;font-size:.85rem}
.check{display:flex;align-items:center;gap:8px;margin:10px 0}
.check input{width:auto;margin:0}
.login-box{max-width:380px;margin:60px auto}
.muted{color:var(--muted);font-size:.85rem}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{padding:8px;border-bottom:1px solid var(--border);text-align:left}
th{color:var(--blue)}
</style>
</head>
<body>
{% if session.get('user_id') %}
<div class="top">
  <h1>{{ nome_negocio }}</h1>
  <div class="sub">{{ session.get('nome') }} · {{ session.get('tipo') }}</div>
  <div class="nav">
    <a href="/">Início</a>
    {% if session.get('tipo')=='admin' %}<a href="/configuracoes">Configurações</a>{% endif %}
    {% if session.get('tipo')=='admin' %}<a href="/utilizadores">Utilizadores</a>{% endif %}
    <a href="/logout">Sair</a>
  </div>
</div>
{% endif %}
<div class="wrap">
{% with messages = get_flashed_messages() %}
  {% if messages %}{% for m in messages %}<div class="flash">{{ m }}</div>{% endfor %}{% endif %}
{% endwith %}
{{ content|safe }}
</div>
</body>
</html>
"""

def get_config():
    c = Configuracao.query.first()
    if not c:
        c = Configuracao()
        db.session.add(c)
        db.session.commit()
    return c

def is_admin():
    return session.get("tipo") == "admin"

def require_login():
    return "user_id" in session

@app.route("/login", methods=["GET", "POST"])
def login():
    if Usuario.query.count() == 0:
        return redirect("/setup")
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")
        u = Usuario.query.filter_by(email=email, ativo=True).first()
        if u and check_password_hash(u.senha, senha):
            session["user_id"] = u.id
            session["nome"] = u.nome
            session["tipo"] = u.tipo
            flash("Sessão iniciada.")
            return redirect("/")
        flash("Email ou senha incorretos.")
    cfg = get_config()
    content = f"""
    <div class="card login-box">
      <h2>Entrar — {cfg.nome_negocio}</h2>
      <form method="POST">
        <label>Email</label>
        <input type="email" name="email" required>
        <label>Senha</label>
        <input type="password" name="senha" required>
        <button type="submit">Entrar</button>
      </form>
    </div>
    """
    return render_template_string(T, content=content, nome_negocio=cfg.nome_negocio, titulo=cfg.nome_negocio)

@app.route("/setup", methods=["GET", "POST"])
def setup():
    if Usuario.query.count() > 0:
        return redirect("/login")
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")
        if not nome or not email or not senha:
            flash("Preenche todos os campos.")
        else:
            db.session.add(Usuario(nome=nome, email=email, senha=generate_password_hash(senha), tipo="admin"))
            get_config()
            db.session.commit()
            flash("Administrador criado. Faz login.")
            return redirect("/login")
    content = """
    <div class="card login-box">
      <h2>Configuração inicial</h2>
      <p class="muted" style="margin-bottom:12px">Cria a conta do administrador deste negócio.</p>
      <form method="POST">
        <label>Nome</label>
        <input name="nome" required>
        <label>Email</label>
        <input type="email" name="email" required>
        <label>Senha</label>
        <input type="password" name="senha" required minlength="4">
        <button type="submit">Criar administrador</button>
      </form>
    </div>
    """
    return render_template_string(T, content=content, nome_negocio="Gestor Pro", titulo="Setup")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route("/")
def index():
    if not require_login():
        return redirect("/login")
    cfg = get_config()
    content = f"""
    <div class="card">
      <h2>Bem-vindo, {session.get('nome')}!</h2>
      <p class="muted" style="margin:8px 0 14px">Sistema <b>{cfg.nome_negocio}</b> — base pronta.</p>
      {"<p><a href='/configuracoes'>→ Ir às Configurações</a></p>" if is_admin() else ""}
    </div>
    <div class="card">
      <h2>Configuração atual</h2>
      <table>
        <tr><th>Campo</th><th>Valor</th></tr>
        <tr><td>Nome</td><td>{cfg.nome_negocio}</td></tr>
        <tr><td>Moeda</td><td>{cfg.moeda}</td></tr>
        <tr><td>Meta vendas</td><td>{cfg.meta_venda}</td></tr>
        <tr><td>Meta lucro</td><td>{cfg.meta_lucro}</td></tr>
        <tr><td>Caixa ao fechar dia</td><td>{cfg.valor_caixa_dia}</td></tr>
        <tr><td>Modo venda</td><td>{cfg.modo_venda}</td></tr>
        <tr><td>Fechar dia</td><td>{"Sim" if cfg.usar_fechar_dia else "Não"}</td></tr>
        <tr><td>Compras</td><td>{"Sim" if cfg.usar_compras else "Não"}</td></tr>
        <tr><td>Restos</td><td>{"Sim" if cfg.usar_restos else "Não"}</td></tr>
        <tr><td>Lucro</td><td>{"Sim" if cfg.usar_lucro else "Não"}</td></tr>
      </table>
    </div>
    """
    return render_template_string(T, content=content, nome_negocio=cfg.nome_negocio, titulo=cfg.nome_negocio)

@app.route("/configuracoes", methods=["GET", "POST"])
def configuracoes():
    if not require_login() or not is_admin():
        return redirect("/")
    c = get_config()
    if request.method == "POST":
        c.nome_negocio = request.form.get("nome_negocio", c.nome_negocio).strip() or c.nome_negocio
        c.moeda = request.form.get("moeda", "Kz").strip() or "Kz"
        c.meta_venda = float(request.form.get("meta_venda") or 0)
        c.meta_lucro = float(request.form.get("meta_lucro") or 0)
        c.valor_caixa_dia = float(request.form.get("valor_caixa_dia") or 0)
        c.modo_venda = request.form.get("modo_venda", "retalho")
        c.usar_fechar_dia = "usar_fechar_dia" in request.form
        c.usar_compras = "usar_compras" in request.form
        c.usar_restos = "usar_restos" in request.form
        c.usar_lucro = "usar_lucro" in request.form
        c.usar_categorias = "usar_categorias" in request.form
        c.usar_ranking = "usar_ranking" in request.form
        db.session.commit()
        flash("Configurações guardadas.")
        return redirect("/configuracoes")

    def chk(v):
        return "checked" if v else ""

    content = f"""
    <div class="card">
      <h2>Configurações do negócio</h2>
      <form method="POST">
        <label>Nome do estabelecimento</label>
        <input name="nome_negocio" value="{c.nome_negocio}" required>
        <label>Moeda</label>
        <input name="moeda" value="{c.moeda}">
        <label>Meta de vendas (0 = sem meta)</label>
        <input type="number" step="0.01" name="meta_venda" value="{c.meta_venda}">
        <label>Meta de lucro (0 = sem meta)</label>
        <input type="number" step="0.01" name="meta_lucro" value="{c.meta_lucro}">
        <label>Valor caixa ao finalizar dia (0 = não desconta)</label>
        <input type="number" step="0.01" name="valor_caixa_dia" value="{c.valor_caixa_dia}">
        <label>Modo de venda</label>
        <select name="modo_venda">
          <option value="retalho" {"selected" if c.modo_venda=="retalho" else ""}>Retalho</option>
          <option value="grosso" {"selected" if c.modo_venda=="grosso" else ""}>Grosso</option>
          <option value="ambos" {"selected" if c.modo_venda=="ambos" else ""}>Ambos</option>
        </select>
        <div class="check"><input type="checkbox" name="usar_fechar_dia" {chk(c.usar_fechar_dia)}> Fechar dia</div>
        <div class="check"><input type="checkbox" name="usar_compras" {chk(c.usar_compras)}> Compras</div>
        <div class="check"><input type="checkbox" name="usar_restos" {chk(c.usar_restos)}> Restos</div>
        <div class="check"><input type="checkbox" name="usar_lucro" {chk(c.usar_lucro)}> Lucro</div>
        <div class="check"><input type="checkbox" name="usar_categorias" {chk(c.usar_categorias)}> Categorias</div>
        <div class="check"><input type="checkbox" name="usar_ranking" {chk(c.usar_ranking)}> Ranking</div>
        <button type="submit">Guardar</button>
      </form>
    </div>
    """
    return render_template_string(T, content=content, nome_negocio=c.nome_negocio, titulo="Configurações")

@app.route("/utilizadores", methods=["GET", "POST"])
def utilizadores():
    if not require_login() or not is_admin():
        return redirect("/")
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")
        if not nome or not email or not senha:
            flash("Preenche todos os campos.")
        elif Usuario.query.filter_by(email=email).first():
            flash("Email já existe.")
        else:
            db.session.add(Usuario(nome=nome, email=email, senha=generate_password_hash(senha), tipo="funcionario"))
            db.session.commit()
            flash("Funcionário criado.")
            return redirect("/utilizadores")
    linhas = "".join(
        f"<tr><td>{u.nome}</td><td>{u.email}</td><td>{u.tipo}</td></tr>"
        for u in Usuario.query.order_by(Usuario.id).all()
    )
    content = f"""
    <div class="card">
      <h2>Criar funcionário</h2>
      <form method="POST">
        <label>Nome</label><input name="nome" required>
        <label>Email</label><input type="email" name="email" required>
        <label>Senha</label><input type="password" name="senha" required>
        <button type="submit">Criar</button>
      </form>
    </div>
    <div class="card">
      <h2>Lista</h2>
      <table><tr><th>Nome</th><th>Email</th><th>Tipo</th></tr>{linhas}</table>
    </div>
    """
    cfg = get_config()
    return render_template_string(T, content=content, nome_negocio=cfg.nome_negocio, titulo="Utilizadores")

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=5002, debug=True)