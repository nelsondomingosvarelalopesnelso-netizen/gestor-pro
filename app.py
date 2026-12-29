from flask import Flask, render_template_string, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, date, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
import os

app = Flask(__name__)
app.secret_key = "gestor-pro-2026"
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///gestor.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

# ---------- MODELOS ----------
class Usuario(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    senha = db.Column(db.String(200), nullable=False)
    tipo = db.Column(db.String(20), default="funcionario")

class Configuracao(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome_negocio = db.Column(db.String(100), default="Gestor Pro")
    moeda = db.Column(db.String(10), default="Kz")
    meta_venda = db.Column(db.Float, default=0)

class Produto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    preco_venda = db.Column(db.Float, nullable=False)
    preco_compra = db.Column(db.Float, default=0)
    quantidade = db.Column(db.Integer, default=0)

class Venda(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    produto_id = db.Column(db.Integer, db.ForeignKey("produto.id"))
    quantidade = db.Column(db.Integer)
    valor_total = db.Column(db.Float)
    lucro = db.Column(db.Float, default=0)
    data = db.Column(db.DateTime, default=datetime.utcnow)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuario.id"))
    produto = db.relationship("Produto")

# ---------- TEMPLATE BASE ----------
TEMPLATE = """
<!DOCTYPE html>
<html lang="pt">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{{ config.nome_negocio or 'Gestor Pro' }}</title>
    <style>
        body { font-family: system-ui, sans-serif; background: #0f172a; color: #e2e8f0; margin: 0; }
        .container { max-width: 1100px; margin: 0 auto; padding: 20px; }
        .card { background: #1e293b; border-radius: 12px; padding: 20px; margin-bottom: 16px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 16px; }
        .produto { background: #334155; border-radius: 10px; padding: 16px; text-align: center; }
        input, select, button { width: 100%; padding: 10px; margin: 6px 0; border-radius: 8px; border: none; }
        button { background: #3b82f6; color: white; cursor: pointer; }
        button.danger { background: #ef4444; }
        .verde { color: #22c55e; font-weight: bold; }
        .vermelho { color: #ef4444; font-weight: bold; }
        .nav a { color: #93c5fd; margin-right: 16px; text-decoration: none; }
        .indicador { padding: 12px; border-radius: 8px; text-align: center; font-size: 1.2em; margin-bottom: 16px; }
    </style>
</head>
<body>
<div class="container">
    {% if session.user_id %}
    <div class="nav">
        <a href="/">Dashboard</a>
        <a href="/venda">Venda</a>
        <a href="/produtos">Produtos</a>
        <a href="/utilizadores">Utilizadores</a>
        <a href="/configuracoes">Definições</a>
        <a href="/logout">Sair</a>
    </div>
    {% endif %}
    {% with messages = get_flashed_messages() %}
        {% if messages %}<div class="card">{{ messages[0] }}</div>{% endif %}
    {% endwith %}
    {{ content|safe }}
</div>
</body>
</html>
"""

def get_config():
    conf = Configuracao.query.first()
    if not conf:
        conf = Configuracao()
        db.session.add(conf)
        db.session.commit()
    return conf

# ---------- ROTAS ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = Usuario.query.filter_by(email=request.form["email"]).first()
        if user and check_password_hash(user.senha, request.form["senha"]):
            session["user_id"] = user.id
            session["tipo"] = user.tipo
            return redirect("/")
        flash("Email ou senha incorretos.")
    content = """
    <div class="card" style="max-width:400px;margin:80px auto;">
        <h2>Entrar</h2>
        <form method="POST">
            <input type="email" name="email" placeholder="Email" required>
            <input type="password" name="senha" placeholder="Senha" required>
            <button>Entrar</button>
        </form>
        <p><a href="/registrar">Criar conta</a></p>
    </div>
    """
    return render_template_string(TEMPLATE, content=content, config=get_config())

@app.route("/registrar", methods=["GET", "POST"])
def registrar():
    if request.method == "POST":
        if Usuario.query.filter_by(email=request.form["email"]).first():
            flash("Email já cadastrado.")
        else:
            tipo = "admin" if Usuario.query.count() == 0 else "funcionario"
            novo = Usuario(
                nome=request.form["nome"],
                email=request.form["email"],
                senha=generate_password_hash(request.form["senha"]),
                tipo=tipo
            )
            db.session.add(novo)
            db.session.commit()
            flash("Conta criada!")
            return redirect("/login")
    content = """
    <div class="card" style="max-width:400px;margin:80px auto;">
        <h2>Criar Conta</h2>
        <form method="POST">
            <input type="text" name="nome" placeholder="Nome" required>
            <input type="email" name="email" placeholder="Email" required>
            <input type="password" name="senha" placeholder="Senha" required>
            <button>Registrar</button>
        </form>
        <p><a href="/login">Já tenho conta</a></p>
    </div>
    """
    return render_template_string(TEMPLATE, content=content, config=get_config())

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route("/")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")
    conf = get_config()
    hoje = date.today()
    vendas_hoje = Venda.query.filter(db.func.date(Venda.data) == hoje).all()
    total_venda = sum(v.valor_total for v in vendas_hoje)
    total_lucro = sum(v.lucro for v in vendas_hoje)
    ultima = Venda.query.order_by(Venda.data.desc()).first()
    parado = True
    tempo = "Sem vendas hoje"
    if ultima and ultima.data.date() == hoje:
        diff = datetime.utcnow() - ultima.data
        minutos = int(diff.total_seconds() / 60)
        parado = minutos > 30
        tempo = f"{minutos} minutos sem venda" if minutos > 0 else "A vender agora"
    cor = "vermelho" if parado else "verde"
    content = f"""
    <div class="indicador {cor}">
        {tempo}
    </div>
    <div class="grid">
        <div class="card"><h3>Vendas Hoje</h3><p>{total_venda:.2f} {conf.moeda}</p></div>
        <div class="card"><h3>Lucro Hoje</h3><p>{total_lucro:.2f} {conf.moeda}</p></div>
        <div class="card"><h3>Nº de Vendas</h3><p>{len(vendas_hoje)}</p></div>
    </div>
    """
    return render_template_string(TEMPLATE, content=content, config=conf)

@app.route("/venda")
def venda():
    if "user_id" not in session:
        return redirect("/login")
    produtos = Produto.query.all()
    conf = get_config()
    cards = ""
    for p in produtos:
        margem = p.preco_venda - p.preco_compra
        cards += f"""
        <div class="produto">
            <h3>{p.nome}</h3>
            <p>Venda: {p.preco_venda:.2f} {conf.moeda}</p>
            <p>Estoque: {p.quantidade}</p>
            <p>Lucro/un: {margem:.2f} {conf.moeda}</p>
            <form method="POST" action="/vender/{p.id}">
                <input type="number" name="qtd" value="1" min="1" max="{p.quantidade}">
                <button>Vender</button>
            </form>
        </div>
        """
    content = f"<div class='grid'>{cards}</div>"
    return render_template_string(TEMPLATE, content=content, config=conf)

@app.route("/vender/<int:pid>", methods=["POST"])
def vender(pid):
    if "user_id" not in session:
        return redirect("/login")
    p = Produto.query.get_or_404(pid)
    qtd = int(request.form["qtd"])
    if qtd > p.quantidade:
        flash("Estoque insuficiente.")
        return redirect("/venda")
    lucro = (p.preco_venda - p.preco_compra) * qtd
    venda = Venda(produto_id=p.id, quantidade=qtd, valor_total=p.preco_venda*qtd, lucro=lucro, usuario_id=session["user_id"])
    p.quantidade -= qtd
    db.session.add(venda)
    db.session.commit()
    return redirect("/venda")

@app.route("/produtos", methods=["GET", "POST"])
def produtos():
    if "user_id" not in session or session.get("tipo") != "admin":
        return redirect("/")
    if request.method == "POST":
        p = Produto(
            nome=request.form["nome"],
            preco_venda=float(request.form["preco_venda"]),
            preco_compra=float(request.form.get("preco_compra", 0)),
            quantidade=int(request.form.get("quantidade", 0))
        )
        db.session.add(p)
        db.session.commit()
        return redirect("/produtos")
    lista = Produto.query.all()
    conf = get_config()
    rows = ""
    for p in lista:
        margem = p.preco_venda - p.preco_compra
        rows += f"<tr><td>{p.nome}</td><td>{p.preco_venda:.2f}</td><td>{p.preco_compra:.2f}</td><td>{margem:.2f}</td><td>{p.quantidade}</td></tr>"
    content = f"""
    <div class="card">
        <h2>Novo Produto</h2>
        <form method="POST">
            <input name="nome" placeholder="Nome" required>
            <input name="preco_venda" placeholder="Preço de venda" type="number" step="0.01" required>
            <input name="preco_compra" placeholder="Preço de compra" type="number" step="0.01">
            <input name="quantidade" placeholder="Quantidade" type="number">
            <button>Adicionar</button>
        </form>
    </div>
    <div class="card">
        <table style="width:100%"><tr><th>Nome</th><th>Venda</th><th>Compra</th><th>Lucro</th><th>Estoque</th></tr>{rows}</table>
    </div>
    """
    return render_template_string(TEMPLATE, content=content, config=conf)

@app.route("/utilizadores", methods=["GET", "POST"])
def utilizadores():
    if "user_id" not in session or session.get("tipo") != "admin":
        return redirect("/")
    if request.method == "POST":
        email = request.form["email"]
        if Usuario.query.filter_by(email=email).first():
            flash("Email já existe.")
        else:
            u = Usuario(nome=request.form["nome"], email=email, senha=generate_password_hash(request.form["senha"]), tipo="funcionario")
            db.session.add(u)
            db.session.commit()
        return redirect("/utilizadores")
    users = Usuario.query.all()
    rows = "".join(f"<tr><td>{u.nome}</td><td>{u.email}</td><td>{u.tipo}</td><td><a href='/redefinir/{u.id}'>Redefinir senha</a></td></tr>" for u in users)
    content = f"""
    <div class="card">
        <h2>Novo Funcionário</h2>
        <form method="POST">
            <input name="nome" placeholder="Nome" required>
            <input name="email" placeholder="Email" type="email" required>
            <input name="senha" placeholder="Senha" required>
            <button>Criar</button>
        </form>
    </div>
    <div class="card"><table style="width:100%"><tr><th>Nome</th><th>Email</th><th>Tipo</th><th></th></tr>{rows}</table></div>
    """
    return render_template_string(TEMPLATE, content=content, config=get_config())

@app.route("/redefinir/<int:uid>", methods=["GET", "POST"])
def redefinir(uid):
    if "user_id" not in session or session.get("tipo") != "admin":
        return redirect("/")
    user = Usuario.query.get_or_404(uid)
    if request.method == "POST":
        user.senha = generate_password_hash(request.form["senha"])
        db.session.commit()
        flash("Senha redefinida.")
        return redirect("/utilizadores")
    content = f"""
    <div class="card" style="max-width:400px;">
        <h2>Redefinir senha de {user.nome}</h2>
        <form method="POST">
            <input name="senha" placeholder="Nova senha" required>
            <button>Guardar</button>
        </form>
    </div>
    """
    return render_template_string(TEMPLATE, content=content, config=get_config())

@app.route("/configuracoes", methods=["GET", "POST"])
def configuracoes():
    if "user_id" not in session or session.get("tipo") != "admin":
        return redirect("/")
    conf = get_config()
    if request.method == "POST":
        conf.nome_negocio = request.form["nome_negocio"]
        conf.moeda = request.form["moeda"]
        conf.meta_venda = float(request.form.get("meta_venda", 0))
        db.session.commit()
        flash("Definições guardadas.")
        return redirect("/configuracoes")
    content = f"""
    <div class="card" style="max-width:500px;">
        <h2>Definições</h2>
        <form method="POST">
            <label>Nome do negócio</label>
            <input name="nome_negocio" value="{conf.nome_negocio}">
            <label>Moeda (ex: Kz, €, R$, $)</label>
            <input name="moeda" value="{conf.moeda}">
            <label>Meta de venda diária</label>
            <input name="meta_venda" type="number" step="0.01" value="{conf.meta_venda}">
            <button>Guardar</button>
        </form>
    </div>
    """
    return render_template_string(TEMPLATE, content=content, config=conf)

# Cria as tabelas ao arrancar (funciona com gunicorn)
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)