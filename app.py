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
    meta_lucro = db.Column(db.Float, default=0)
    tipo_venda = db.Column(db.String(20), default="retalho")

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

class Compra(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    descricao = db.Column(db.String(200))
    valor = db.Column(db.Float)
    data = db.Column(db.DateTime, default=datetime.utcnow)

class Resto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    descricao = db.Column(db.String(200))
    valor = db.Column(db.Float)
    data = db.Column(db.DateTime, default=datetime.utcnow)

class Caixa(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    valor = db.Column(db.Float, default=0)

class FechamentoDia(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    data = db.Column(db.Date)
    total_bruto = db.Column(db.Float)
    total_lucro = db.Column(db.Float)
    qtd_vendas = db.Column(db.Integer)
    nota = db.Column(db.Text)

# ---------- TEMPLATE ----------
TEMPLATE = """
<!DOCTYPE html>
<html lang="pt">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{{ config.nome_negocio or 'Gestor Pro' }}</title>
    <style>
        :root { --bg:#0b1120; --card:#1e293b; --accent:#6366f1; --text:#f1f5f9; --muted:#94a3b8; --green:#10b981; --red:#ef4444; --border:#334155; }
        body.light { --bg:#f8fafc; --card:#ffffff; --text:#0f172a; --muted:#64748b; --border:#e2e8f0; }
        * { box-sizing: border-box; }
        body { font-family: system-ui, sans-serif; background: var(--bg); color: var(--text); margin: 0; }
        .container { max-width: 1200px; margin: 0 auto; padding: 24px; }
        .nav { display: flex; gap: 16px; margin-bottom: 24px; flex-wrap: wrap; align-items: center; }
        .nav a { color: var(--muted); text-decoration: none; font-weight: 500; }
        .nav a:hover { color: var(--text); }
        .card { background: var(--card); border-radius: 16px; padding: 24px; margin-bottom: 20px; border: 1px solid var(--border); box-shadow: 0 4px 12px rgba(0,0,0,.15); }
        .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 16px; }
        input, select, button { width: 100%; padding: 12px 16px; margin: 6px 0; border-radius: 10px; border: 1px solid var(--border); background: var(--bg); color: var(--text); }
        button { background: var(--accent); border: none; color: white; font-weight: 600; cursor: pointer; box-shadow: 0 2px 6px rgba(99,102,241,.4); }
        button:hover { opacity: .9; }
        button.danger { background: var(--red); box-shadow: 0 2px 6px rgba(239,68,68,.4); }
        .verde { color: var(--green); font-weight: 700; }
        .vermelho { color: var(--red); font-weight: 700; }
        table { width: 100%; border-collapse: collapse; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid var(--border); }
        th { color: var(--muted); }
        a { color: #818cf8; }
        .indicador { padding: 16px; border-radius: 12px; text-align: center; font-size: 1.15em; font-weight: 700; margin-bottom: 20px; }
    </style>
</head>
<body id="body">
<div class="container">
    {% if session.user_id %}
    <div class="nav">
        <a href="/">Dashboard</a>
        <a href="/venda">Venda</a>
        <a href="/produtos">Produtos</a>
        <a href="/estoque">Estoque</a>
        <a href="/historico">Histórico</a>
        <a href="/relatorio">Relatório</a>
        <a href="/ranking">Ranking</a>
        <a href="/mensal">Mensal</a>
        <a href="/compras">Compras</a>
        <a href="/restos">Restos</a>
        <a href="/caixa">Caixa</a>
        <a href="/utilizadores">Utilizadores</a>
        <a href="/configuracoes">Definições</a>
        <a href="#" onclick="toggleDark();return false;">Modo</a>
        <a href="/logout">Sair</a>
    </div>
    {% endif %}
    {% with messages = get_flashed_messages() %}
        {% if messages %}<div class="card">{{ messages[0] }}</div>{% endif %}
    {% endwith %}
    {{ content|safe }}
</div>
<script>
function toggleDark() {
    document.getElementById('body').classList.toggle('light');
    localStorage.setItem('light', document.getElementById('body').classList.contains('light'));
}
if (localStorage.getItem('light') === 'true') document.getElementById('body').classList.add('light');
</script>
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

def get_caixa():
    c = Caixa.query.first()
    if not c:
        c = Caixa(valor=0)
        db.session.add(c)
        db.session.commit()
    return c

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
    <div class="card" style="max-width:420px;margin:80px auto;">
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
            novo = Usuario(nome=request.form["nome"], email=request.form["email"], senha=generate_password_hash(request.form["senha"]), tipo=tipo)
            db.session.add(novo)
            db.session.commit()
            flash("Conta criada!")
            return redirect("/login")
    content = """
    <div class="card" style="max-width:420px;margin:80px auto;">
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
    inicio_mes = hoje.replace(day=1)
    vendas_hoje = Venda.query.filter(db.func.date(Venda.data) == hoje).all()
    vendas_mes = Venda.query.filter(Venda.data >= inicio_mes).all()
    total_hoje = sum(v.valor_total for v in vendas_hoje)
    lucro_hoje = sum(v.lucro for v in vendas_hoje)
    total_mes = sum(v.valor_total for v in vendas_mes)
    ultima = Venda.query.order_by(Venda.data.desc()).first()
    parado = True
    tempo = "Sem vendas hoje"
    if ultima and ultima.data.date() == hoje:
        minutos = int((datetime.utcnow() - ultima.data).total_seconds() / 60)
        parado = minutos > 30
        tempo = f"{minutos} min sem venda" if minutos > 0 else "A vender agora"
    cor = "vermelho" if parado else "verde"
    valor_estoque = sum((p.preco_compra or 0) * p.quantidade for p in Produto.query.all())
    content = f"""
    <div class="indicador {cor}">{tempo}</div>
    <div class="grid">
        <div class="card"><h3>Vendas Hoje</h3><p style="font-size:1.7em;font-weight:700;">{total_hoje:.2f} {conf.moeda}</p></div>
        <div class="card"><h3>Lucro Hoje</h3><p style="font-size:1.7em;font-weight:700;">{lucro_hoje:.2f} {conf.moeda}</p></div>
        <div class="card"><h3>Vendas do Mês</h3><p style="font-size:1.7em;font-weight:700;">{total_mes:.2f} {conf.moeda}</p></div>
        <div class="card"><h3>Valor em Estoque</h3><p style="font-size:1.7em;font-weight:700;">{valor_estoque:.2f} {conf.moeda}</p></div>
        <div class="card"><h3>Caixa</h3><p style="font-size:1.7em;font-weight:700;">{get_caixa().valor:.2f} {conf.moeda}</p></div>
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
        <div class="card" style="text-align:center;">
            <h3>{p.nome}</h3>
            <p>Venda: {p.preco_venda:.2f} {conf.moeda}</p>
            <p>Estoque: {p.quantidade}</p>
            <p>Lucro/un: {margem:.2f} {conf.moeda}</p>
            <form method="POST" action="/vender/{p.id}">
                <input type="number" name="qtd" value="1" min="1" max="{p.quantidade or 999}">
                <button>Vender</button>
            </form>
        </div>
        """
    return render_template_string(TEMPLATE, content=f'<div class="grid">{cards}</div>', config=conf)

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
    db.session.add(Venda(produto_id=p.id, quantidade=qtd, valor_total=p.preco_venda*qtd, lucro=lucro, usuario_id=session["user_id"]))
    p.quantidade -= qtd
    db.session.commit()
    return redirect("/venda")

@app.route("/produtos", methods=["GET", "POST"])
def produtos():
    if "user_id" not in session or session.get("tipo") != "admin":
        return redirect("/")
    if request.method == "POST":
        db.session.add(Produto(nome=request.form["nome"], preco_venda=float(request.form["preco_venda"]), preco_compra=float(request.form.get("preco_compra", 0)), quantidade=int(request.form.get("quantidade", 0))))
        db.session.commit()
        return redirect("/produtos")
    lista = Produto.query.all()
    conf = get_config()
    rows = ""
    for p in lista:
        margem = p.preco_venda - p.preco_compra
        lucro_total = margem * p.quantidade
        rows += f"<tr><td>{p.nome}</td><td>{p.preco_venda:.2f}</td><td>{p.preco_compra:.2f}</td><td>{margem:.2f}</td><td>{lucro_total:.2f}</td><td>{p.quantidade}</td><td><a href='/editar-produto/{p.id}'>Editar</a> <a href='/eliminar-produto/{p.id}' style='color:var(--red)'>Eliminar</a></td></tr>"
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
        <table><tr><th>Nome</th><th>Venda</th><th>Compra</th><th>Lucro/un</th><th>Lucro total</th><th>Estoque</th><th></th></tr>{rows}</table>
    </div>
    """
    return render_template_string(TEMPLATE, content=content, config=conf)

@app.route("/editar-produto/<int:pid>", methods=["GET", "POST"])
def editar_produto(pid):
    if session.get("tipo") != "admin":
        return redirect("/")
    p = Produto.query.get_or_404(pid)
    if request.method == "POST":
        p.nome = request.form["nome"]
        p.preco_venda = float(request.form["preco_venda"])
        p.preco_compra = float(request.form.get("preco_compra", 0))
        p.quantidade = int(request.form.get("quantidade", 0))
        db.session.commit()
        return redirect("/produtos")
    content = f"""
    <div class="card" style="max-width:520px;">
        <h2>Editar Produto</h2>
        <form method="POST">
            <input name="nome" value="{p.nome}" required>
            <input name="preco_venda" type="number" step="0.01" value="{p.preco_venda}" required>
            <input name="preco_compra" type="number" step="0.01" value="{p.preco_compra}">
            <input name="quantidade" type="number" value="{p.quantidade}">
            <button>Guardar</button>
        </form>
    </div>
    """
    return render_template_string(TEMPLATE, content=content, config=get_config())

@app.route("/eliminar-produto/<int:pid>")
def eliminar_produto(pid):
    if session.get("tipo") != "admin":
        return redirect("/")
    db.session.delete(Produto.query.get_or_404(pid))
    db.session.commit()
    return redirect("/produtos")

@app.route("/estoque")
def estoque():
    if "user_id" not in session:
        return redirect("/login")
    produtos = Produto.query.order_by(Produto.nome).all()
    rows = ""
    for p in produtos:
        rows += f"""<tr><td>{p.nome}</td><td>{p.quantidade}</td>
        <td>
            <form method="POST" action="/ajustar-estoque/{p.id}" style="display:inline"><input type="hidden" name="acao" value="mais"><button style="width:auto;padding:6px 12px">+</button></form>
            <form method="POST" action="/ajustar-estoque/{p.id}" style="display:inline"><input type="hidden" name="acao" value="menos"><button class="danger" style="width:auto;padding:6px 12px">-</button></form>
        </td></tr>"""
    content = f"""
    <div class="card">
        <h2>Estoque</h2>
        <table><tr><th>Produto</th><th>Quantidade</th><th></th></tr>{rows}</table>
    </div>
    """
    return render_template_string(TEMPLATE, content=content, config=get_config())

@app.route("/ajustar-estoque/<int:pid>", methods=["POST"])
def ajustar_estoque(pid):
    if "user_id" not in session:
        return redirect("/login")
    p = Produto.query.get_or_404(pid)
    if request.form["acao"] == "mais":
        p.quantidade += 1
    else:
        p.quantidade = max(0, p.quantidade - 1)
    db.session.commit()
    return redirect("/estoque")

@app.route("/historico")
def historico():
    if "user_id" not in session:
        return redirect("/login")
    vendas = Venda.query.order_by(Venda.data.desc()).limit(100).all()
    rows = "".join(f"<tr><td>{v.data.strftime('%d/%m/%Y %H:%M')}</td><td>{v.produto.nome}</td><td>{v.quantidade}</td><td>{v.valor_total:.2f}</td></tr>" for v in vendas)
    limpar = '<form method="POST" action="/limpar-historico"><button class="danger">Limpar Histórico</button></form>' if session.get("tipo") == "admin" else ""
    content = f"""
    <div class="card">
        <h2>Histórico</h2>
        {limpar}
        <table><tr><th>Data</th><th>Produto</th><th>Qtd</th><th>Valor</th></tr>{rows}</table>
    </div>
    """
    return render_template_string(TEMPLATE, content=content, config=get_config())

@app.route("/limpar-historico", methods=["POST"])
def limpar_historico():
    if session.get("tipo") != "admin":
        return redirect("/")
    Venda.query.delete()
    db.session.commit()
    return redirect("/historico")

@app.route("/relatorio")
def relatorio():
    if "user_id" not in session:
        return redirect("/login")
    fechamentos = FechamentoDia.query.order_by(FechamentoDia.data.desc()).all()
    rows = "".join(f"<tr><td>{f.data.strftime('%d/%m/%Y')}</td><td>{f.total_bruto:.2f}</td><td>{f.total_lucro:.2f}</td><td>{f.qtd_vendas}</td></tr>" for f in fechamentos)
    content = f"""
    <div class="card">
        <h2>Relatório</h2>
        <form method="POST" action="/finalizar-dia">
            <textarea name="nota" placeholder="Nota do dia"></textarea>
            <button>Finalizar Dia</button>
        </form>
        <table><tr><th>Data</th><th>Bruto</th><th>Lucro</th><th>Vendas</th></tr>{rows}</table>
    </div>
    """
    return render_template_string(TEMPLATE, content=content, config=get_config())

@app.route("/finalizar-dia", methods=["POST"])
def finalizar_dia():
    if "user_id" not in session:
        return redirect("/login")
    hoje = date.today()
    vendas = Venda.query.filter(db.func.date(Venda.data) == hoje).all()
    bruto = sum(v.valor_total for v in vendas)
    lucro = sum(v.lucro for v in vendas)
    db.session.add(FechamentoDia(data=hoje, total_bruto=bruto, total_lucro=lucro, qtd_vendas=len(vendas), nota=request.form.get("nota", "")))
    db.session.commit()
    flash("Dia finalizado.")
    return redirect("/relatorio")

@app.route("/ranking")
def ranking():
    if "user_id" not in session:
        return redirect("/login")
    vendas = Venda.query.filter(db.func.date(Venda.data) == date.today()).all()
    por = {}
    for v in vendas:
        n = v.produto.nome
        por[n] = por.get(n, 0) + v.valor_total
    rank = sorted(por.items(), key=lambda x: x[1], reverse=True)
    rows = "".join(f"<tr><td>{i}</td><td>{n}</td><td>{v:.2f}</td></tr>" for i, (n, v) in enumerate(rank, 1))
    content = f"""
    <div class="card">
        <h2>Ranking de Hoje</h2>
        <table><tr><th>#</th><th>Produto</th><th>Valor</th></tr>{rows}</table>
    </div>
    """
    return render_template_string(TEMPLATE, content=content, config=get_config())

@app.route("/mensal")
def mensal():
    if "user_id" not in session:
        return redirect("/login")
    hoje = date.today()
    inicio = hoje.replace(day=1)
    vendas = Venda.query.filter(Venda.data >= inicio).all()
    total = sum(v.valor_total for v in vendas)
    lucro = sum(v.lucro for v in vendas)
    content = f"""
    <div class="card">
        <h2>Mensal</h2>
        <p>Total vendido: <b>{total:.2f}</b></p>
        <p>Lucro: <b>{lucro:.2f}</b></p>
    </div>
    """
    return render_template_string(TEMPLATE, content=content, config=get_config())

@app.route("/compras", methods=["GET", "POST"])
def compras():
    if "user_id" not in session or session.get("tipo") != "admin":
        return redirect("/")
    if request.method == "POST":
        db.session.add(Compra(descricao=request.form["descricao"], valor=float(request.form["valor"])))
        db.session.commit()
        return redirect("/compras")
    items = Compra.query.order_by(Compra.data.desc()).all()
    total = sum(c.valor for c in items)
    rows = "".join(f"<tr><td>{c.descricao}</td><td>{c.valor:.2f}</td><td>{c.data.strftime('%d/%m/%Y')}</td></tr>" for c in items)
    content = f"""
    <div class="card">
        <h2>Compras</h2>
        <p>Total: {total:.2f}</p>
        <form method="POST">
            <input name="descricao" placeholder="Descrição" required>
            <input name="valor" type="number" step="0.01" required>
            <button>Registar</button>
        </form>
        <table><tr><th>Descrição</th><th>Valor</th><th>Data</th></tr>{rows}</table>
        <form method="POST" action="/limpar-compras"><button class="danger">Limpar Compras</button></form>
    </div>
    """
    return render_template_string(TEMPLATE, content=content, config=get_config())

@app.route("/limpar-compras", methods=["POST"])
def limpar_compras():
    if session.get("tipo") != "admin":
        return redirect("/")
    Compra.query.delete()
    db.session.commit()
    return redirect("/compras")

@app.route("/restos", methods=["GET", "POST"])
def restos():
    if "user_id" not in session or session.get("tipo") != "admin":
        return redirect("/")
    if request.method == "POST":
        db.session.add(Resto(descricao=request.form["descricao"], valor=float(request.form["valor"])))
        db.session.commit()
        return redirect("/restos")
    items = Resto.query.order_by(Resto.data.desc()).all()
    total = sum(r.valor for r in items)
    rows = "".join(f"<tr><td>{r.descricao}</td><td>{r.valor:.2f}</td><td>{r.data.strftime('%d/%m/%Y')}</td></tr>" for r in items)
    content = f"""
    <div class="card">
        <h2>Restos</h2>
        <p>Total: {total:.2f}</p>
        <form method="POST">
            <input name="descricao" placeholder="Descrição" required>
            <input name="valor" type="number" step="0.01" required>
            <button>Registar</button>
        </form>
        <table><tr><th>Descrição</th><th>Valor</th><th>Data</th></tr>{rows}</table>
        <form method="POST" action="/limpar-restos"><button class="danger">Limpar Restos</button></form>
    </div>
    """
    return render_template_string(TEMPLATE, content=content, config=get_config())

@app.route("/limpar-restos", methods=["POST"])
def limpar_restos():
    if session.get("tipo") != "admin":
        return redirect("/")
    Resto.query.delete()
    db.session.commit()
    return redirect("/restos")

@app.route("/caixa", methods=["GET", "POST"])
def caixa():
    if "user_id" not in session or session.get("tipo") != "admin":
        return redirect("/")
    c = get_caixa()
    conf = get_config()
    if request.method == "POST":
        c.valor = float(request.form["valor"])
        db.session.commit()
        return redirect("/caixa")
    content = f"""
    <div class="card" style="max-width:420px;">
        <h2>Caixa</h2>
        <p style="font-size:2em;font-weight:700;">{c.valor:.2f} {conf.moeda}</p>
        <form method="POST">
            <input name="valor" type="number" step="0.01" value="{c.valor}">
            <button>Alterar</button>
        </form>
    </div>
    """
    return render_template_string(TEMPLATE, content=content, config=conf)

@app.route("/utilizadores", methods=["GET", "POST"])
def utilizadores():
    if "user_id" not in session or session.get("tipo") != "admin":
        return redirect("/")
    if request.method == "POST":
        if not Usuario.query.filter_by(email=request.form["email"]).first():
            db.session.add(Usuario(nome=request.form["nome"], email=request.form["email"], senha=generate_password_hash(request.form["senha"]), tipo="funcionario"))
            db.session.commit()
        return redirect("/utilizadores")
    users = Usuario.query.all()
    rows = "".join(f"<tr><td>{u.nome}</td><td>{u.email}</td><td>{u.tipo}</td><td><a href='/redefinir/{u.id}'>Redefinir</a></td></tr>" for u in users)
    content = f"""
    <div class="card">
        <h2>Novo Funcionário</h2>
        <form method="POST">
            <input name="nome" placeholder="Nome" required>
            <input name="email" type="email" placeholder="Email" required>
            <input name="senha" placeholder="Senha" required>
            <button>Criar</button>
        </form>
    </div>
    <div class="card"><table><tr><th>Nome</th><th>Email</th><th>Tipo</th><th></th></tr>{rows}</table></div>
    """
    return render_template_string(TEMPLATE, content=content, config=get_config())

@app.route("/redefinir/<int:uid>", methods=["GET", "POST"])
def redefinir(uid):
    if session.get("tipo") != "admin":
        return redirect("/")
    user = Usuario.query.get_or_404(uid)
    if request.method == "POST":
        user.senha = generate_password_hash(request.form["senha"])
        db.session.commit()
        return redirect("/utilizadores")
    content = f"""
    <div class="card" style="max-width:420px;">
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
    if session.get("tipo") != "admin":
        return redirect("/")
    conf = get_config()
    if request.method == "POST":
        conf.nome_negocio = request.form["nome_negocio"]
        conf.moeda = request.form["moeda"]
        conf.meta_venda = float(request.form.get("meta_venda", 0))
        conf.meta_lucro = float(request.form.get("meta_lucro", 0))
        conf.tipo_venda = request.form.get("tipo_venda", "retalho")
        db.session.commit()
        flash("Definições guardadas.")
        return redirect("/configuracoes")
    content = f"""
    <div class="card" style="max-width:520px;">
        <h2>Definições</h2>
        <form method="POST">
            <label>Nome do negócio</label>
            <input name="nome_negocio" value="{conf.nome_negocio}">
            <label>Moeda</label>
            <input name="moeda" value="{conf.moeda}">
            <label>Meta de venda diária</label>
            <input name="meta_venda" type="number" step="0.01" value="{conf.meta_venda}">
            <label>Meta de lucro diária</label>
            <input name="meta_lucro" type="number" step="0.01" value="{conf.meta_lucro}">
            <label>Tipo de venda</label>
            <select name="tipo_venda">
                <option value="retalho" {"selected" if conf.tipo_venda == "retalho" else ""}>Retalho</option>
                <option value="grosso" {"selected" if conf.tipo_venda == "grosso" else ""}>Grosso</option>
            </select>
            <button>Guardar</button>
        </form>
    </div>
    """
    return render_template_string(TEMPLATE, content=content, config=conf)

with app.app_context():
    db.create_all()
    try:
        db.session.execute(db.text("ALTER TABLE configuracao ADD COLUMN IF NOT EXISTS meta_lucro FLOAT DEFAULT 0"))
        db.session.execute(db.text("ALTER TABLE configuracao ADD COLUMN IF NOT EXISTS tipo_venda VARCHAR(20) DEFAULT 'retalho'"))
        db.session.commit()
    except Exception as e:
        print(e)
        db.session.rollback()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)