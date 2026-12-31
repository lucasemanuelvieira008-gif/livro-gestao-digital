import csv, hashlib, hmac, io, json, os, secrets, sqlite3, sys, time, uuid, re
from contextlib import contextmanager
from datetime import date, time as hora
from decimal import Decimal, InvalidOperation
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request, Response, UploadFile, File
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from .paginas import PAGINAS, SECOES
from . import calculos, financeiro, repo, integracao, gerencial, relatorios
from .migrar import script

RAIZ = Path(__file__).resolve().parent.parent
def caminho(): return Path(os.environ.get("LIVRO_DB", RAIZ/"dados"/"livro.db"))
@contextmanager
def db():
    caminho().parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(caminho(), timeout=10); c.row_factory = sqlite3.Row
    try:
        with c:
            v = c.execute("PRAGMA user_version").fetchone()[0]
            if v == 0:
                c.executescript((RAIZ/"livro"/"001_inicial.sql").read_text(encoding="utf-8"))
                script(c, "002_setores.sql"); script(c, "003_financeiro.sql"); script(c, "004_integracao.sql")
                c.execute("ALTER TABLE registro RENAME TO registro_legado")
                script(c, "005_anexos.sql")
                script(c, "006_indicadores.sql")
            elif v == 5:
                script(c, "006_indicadores.sql")
            elif v != 6: raise RuntimeError("Banco de versão anterior: pare o servidor e execute python -m livro.migrar")
            c.execute("PRAGMA foreign_keys=ON")
            yield c
    finally: c.close()
def senha_hash(s, salt=None):
    salt = salt or secrets.token_hex(16)
    return salt + "$" + hashlib.scrypt(s.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()
def criar_usuario(nome, senha, perfil):
    if perfil not in ("Administrador","Operador","Consulta") or len(senha) < 8:
        raise ValueError("Perfil inválido ou senha com menos de 8 caracteres")
    with db() as c: c.execute("INSERT INTO usuario(nome,senha,perfil) VALUES(?,?,?)", (nome, senha_hash(senha), perfil))

app = FastAPI(title="Livro de Gestão Digital")
app.mount("/static", StaticFiles(directory=RAIZ/"static"), name="static")
FALHAS = {}
@app.exception_handler(sqlite3.IntegrityError)
def duplicado(req, exc):
    return JSONResponse({"detail": "Registro duplicado ou inválido; nada foi gravado"}, status_code=409)
def usuario(req: Request, c, escrever=False):
    s = c.execute("SELECT s.*,u.nome,u.perfil FROM sessao s JOIN usuario u ON u.id=s.usuario_id WHERE token=? AND visto>?",
                  (req.cookies.get("sessao",""), time.time()-43200)).fetchone()
    if not s: raise HTTPException(401, "Entre novamente")
    if escrever:
        if not hmac.compare_digest(req.headers.get("x-csrf",""), s["csrf"]): raise HTTPException(403, "CSRF inválido")
        if s["perfil"] == "Consulta": raise HTTPException(403, "Perfil somente de consulta")
    c.execute("UPDATE sessao SET visto=? WHERE token=?", (time.time(), s["token"]))
    return s
@app.get("/")
def inicio(): return FileResponse(RAIZ/"static"/"index.html")
@app.get("/sw.js")
def sw(): return FileResponse(RAIZ/"static"/"sw.js", media_type="text/javascript")
@app.post("/api/entrar")
async def entrar(req: Request, res: Response):
    d = await req.json(); nome = str(d.get("nome","")).strip()
    qtd, quando = FALHAS.get(nome, (0, 0))
    if qtd >= 5 and time.time()-quando < 900: raise HTTPException(429, "Aguarde 15 minutos")
    with db() as c:
        u = c.execute("SELECT * FROM usuario WHERE nome=? COLLATE NOCASE", (nome,)).fetchone()
        if not u or not hmac.compare_digest(senha_hash(str(d.get("senha","")), u["senha"].split("$")[0]), u["senha"]):
            FALHAS[nome] = (qtd+1, time.time()); raise HTTPException(401, "Usuário ou senha incorretos")
        c.execute("DELETE FROM sessao WHERE visto<? OR usuario_id=?", (time.time()-43200, u["id"]))
        if c.execute("SELECT COUNT(*) FROM sessao").fetchone()[0] >= 3: raise HTTPException(409, "Já há 3 usuários conectados")
        t, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(24)
        c.execute("INSERT INTO sessao VALUES(?,?,?,?)", (t, u["id"], csrf, time.time()))
    FALHAS.pop(nome, None)
    res.set_cookie("sessao", t, httponly=True, samesite="strict", secure=req.url.scheme=="https")
    return {"nome": nome, "perfil": u["perfil"], "csrf": csrf}
@app.post("/api/sair")
def sair(req: Request):
    with db() as c:
        s = usuario(req, c)
        c.execute("DELETE FROM sessao WHERE token=?", (s["token"],))
    return {}
@app.get("/api/paginas")
def paginas(req: Request):
    with db() as c: s = usuario(req, c)
    return {"paginas": PAGINAS, "usuario": {"id": s["usuario_id"], "nome": s["nome"], "perfil": s["perfil"], "csrf": s["csrf"]}}

def validar(sec, d):
    if sec not in SECOES: raise HTTPException(404, "Seção inexistente")
    out = {}
    for f in SECOES[sec]["fields"]:
        v = str(d.get(f["key"]) if d.get(f["key"]) is not None else "").strip()
        t = f["type"]
        try:
            if not v:
                if f["required"]: raise ValueError
                continue
            if t == "d": date.fromisoformat(v)
            elif t == "h": hora.fromisoformat(v)
            elif t == "s" and v not in f["options"]: raise ValueError
            elif t in "nimM" and t != "s":
                x = Decimal(v.replace(",", "."))
                if not x.is_finite() or (x < 0 and t != "M") or abs(x) > 10**10 or (t == "i" and x % 1): raise ValueError
                v = str(x.quantize(Decimal("0.01")) if t in "mM" else x)
            elif len(v) > 4000: raise ValueError
        except (ValueError, InvalidOperation): raise HTTPException(422, f"Confira o campo: {f['label']}")
        out[f["key"]] = v
    return out
ler = repo.ler
def auditar(c, s, acao, rid, antes, depois):
    c.execute("INSERT INTO auditoria(usuario,acao,registro_id,antes,depois,em) VALUES(?,?,?,?,?,?)",
              (s["nome"], acao, rid, antes, depois, time.time()))
def enfeitar(c, sec, rows):
    saldo = calculos.saldos_estoque(rows) if sec == "estoque.mov" else {}
    mov = ler(c, "estoque.mov") if sec == "estoque.conferencia" else []
    for r in rows:
        r["_calc"] = calculos.linha(sec, r)
        if saldo: r["_calc"]["Saldo"] = saldo[r["_id"]]
        if sec == "estoque.conferencia":
            igual = lambda m: m["insumo"].lower() == r["insumo"].lower() and m["data"] <= r["data"] and (not r.get("unidade") or m["unidade"].lower() == r["unidade"].lower())
            anotado = sum((calculos.n(m,"entrada")-calculos.n(m,"saida_uso") for m in mov if igual(m)), Decimal(0))
            r["_calc"] = {"Saldo anotado": anotado}
            if r.get("contagem_real"): r["_calc"]["Diferença"] = Decimal(r["contagem_real"]) - anotado
        if sec in ("vendas.entregas","func.obrigacoes"): r["_calc"].update(integracao.detalhes(c, sec, r))
        r["_calc"] = {k: str(v) for k, v in r["_calc"].items()}
    return rows
@app.get("/api/s/{sec}")
def listar(sec: str, req: Request, mes: str = "", busca: str = "", pagina: int = 1):
    if sec not in SECOES: raise HTTPException(404)
    with db() as c:
        usuario(req, c); rows = enfeitar(c, sec, ler(c, sec))
    dcampo = next((f["key"] for f in SECOES[sec]["fields"] if f["type"] == "d" and f["required"]), None)
    if mes and dcampo: rows = [r for r in rows if r[dcampo].startswith(mes)]
    if busca: rows = [r for r in rows if any(busca.lower() in str(v).lower() for k, v in r.items() if k[0] != "_")]
    if dcampo: rows.sort(key=lambda r: r[dcampo], reverse=True)
    return {"total": len(rows), "itens": rows[(max(pagina,1)-1)*50:max(pagina,1)*50]}
@app.post("/api/s/{sec}")
async def criar(sec: str, req: Request):
    corpo = await req.json(); rid = str(uuid.uuid4())
    with db() as c:
        s = usuario(req, c, True)
        d = validar(sec, corpo); integracao.validar(sec, d, True); j = json.dumps(d, ensure_ascii=False)
        confirmar = req.query_params.get("confirmar") == "1"
        if sec == "contas.receber" and not confirmar and any(
                integracao.gerado(c, t["_id"]) and t.get("data_da_venda") == d.get("data_da_venda") and t["valor_r"] == d["valor_r"]
                and integracao.nome(t["cliente_comprador"]) == integracao.nome(d["cliente_comprador"]) for t in ler(c, sec)):
            raise HTTPException(409, "DUPLICIDADE: esta venda já gerou uma conta a receber")
        unico = sec in ("cadastro.fazenda", "caixa.abertura")
        if unico and ler(c, sec): raise HTTPException(409, "Já existe um registro; edite o atual")
        if sec == "leite.dia" and any(r["data"] == d["data"] for r in ler(c, sec)):
            raise HTTPException(409, "Este dia já foi registrado; edite o registro")
        if sec in financeiro.TITULOS:
            d = financeiro.situacao(c, sec, d, rid); j = json.dumps(d, ensure_ascii=False)
        repo.inserir(c, sec, rid, d, criado_por=s["nome"], criado_em=time.time())
        auditar(c, s, "criar", rid, None, j)
        if sec in integracao.ORIGENS: integracao.sincronizar(c, s, sec, rid, True, confirmar, auditar)
    return {"id": rid}
def alterar(c, s, sec, rid, versao, novo):
    r = next((r for r in ler(c, sec) if r["_id"] == rid), None) if sec in SECOES else None
    if not r: raise HTTPException(404, "Registro não encontrado")
    if r["_versao"] != versao: raise HTTPException(409, "Outra pessoa alterou este registro; recarregue")
    if c.execute("SELECT 1 FROM baixa WHERE caixa_id=?", (rid,)).fetchone():
        raise HTTPException(409, "Lançamento gerado por baixa: use o estorno na conta")
    if integracao.gerado(c, rid): raise HTTPException(409, "Registro gerado automaticamente: altere a venda, o salário ou o adiantamento de origem")
    antes = json.dumps({k: v for k, v in r.items() if k[0] != "_"}, ensure_ascii=False)
    if novo is None:
        if sec in financeiro.TITULOS and financeiro.pago(c, rid): raise HTTPException(409, "Estorne as baixas antes de excluir")
        integracao.antes_de_excluir(c, s, sec, rid); repo.apagar(c, sec, rid)
        if sec == "func.adiantamentos": integracao.ressincronizar(c, s)
    else:
        if sec in financeiro.TITULOS: novo = financeiro.situacao(c, sec, novo, rid, r)
        repo.atualizar(c, sec, rid, novo); novo = json.dumps(novo, ensure_ascii=False)
    auditar(c, s, "excluir" if novo is None else "editar", rid, antes, novo)
    if novo is not None and sec in integracao.ORIGENS: integracao.sincronizar(c, s, sec, rid, False, False, auditar)
@app.put("/api/s/{sec}/{rid}")
async def editar(sec: str, rid: str, versao: int, req: Request):
    corpo = await req.json()
    with db() as c:
        s = usuario(req, c, True)
        d = validar(sec, corpo); integracao.validar(sec, d, False)
        if sec == "leite.dia" and any(r["data"] == d["data"] and r["_id"] != rid for r in ler(c, sec)):
            raise HTTPException(409, "Já há registro nesse dia")
        alterar(c, s, sec, rid, versao, d)
    return {}
@app.delete("/api/s/{sec}/{rid}")
def excluir(sec: str, rid: str, versao: int, req: Request):
    with db() as c: alterar(c, usuario(req, c, True), sec, rid, versao, None)
    return {}
def exigir_admin(req, c, escrever=False):
    s = usuario(req, c, escrever)
    if s["perfil"] != "Administrador": raise HTTPException(403, "Somente o Administrador pode gerenciar usuários")
    return s

@app.get("/api/usuarios")
def listar_usuarios(req: Request):
    with db() as c:
        exigir_admin(req, c)
        return [dict(r) for r in c.execute("SELECT id,nome,perfil FROM usuario ORDER BY nome COLLATE NOCASE")]

@app.post("/api/usuarios")
async def adicionar_usuario(req: Request):
    d = await req.json(); nome = str(d.get("nome", "")).strip(); senha = str(d.get("senha", "")); perfil = d.get("perfil")
    if not 2 <= len(nome) <= 40 or perfil not in ("Administrador", "Operador", "Consulta") or len(senha) < 8:
        raise HTTPException(422, "Informe nome (2 a 40 caracteres), senha com 8 caracteres e perfil válido")
    with db() as c:
        s = exigir_admin(req, c, True)
        if c.execute("SELECT 1 FROM usuario WHERE nome=? COLLATE NOCASE", (nome,)).fetchone(): raise HTTPException(409, "Já existe usuário com esse nome")
        cur = c.execute("INSERT INTO usuario(nome,senha,perfil) VALUES(?,?,?)", (nome, senha_hash(senha), perfil))
        auditar(c, s, "criar_usuario", str(cur.lastrowid), None, json.dumps({"nome":nome,"perfil":perfil},ensure_ascii=False))
        return {"id":cur.lastrowid}

@app.put("/api/usuarios/{uid}")
async def editar_usuario(uid: int, req: Request):
    d = await req.json(); nome = str(d.get("nome", "")).strip(); perfil = d.get("perfil")
    if not 2 <= len(nome) <= 40 or perfil not in ("Administrador", "Operador", "Consulta"):
        raise HTTPException(422, "Nome ou perfil inválido")
    with db() as c:
        s = exigir_admin(req, c, True)
        alvo = c.execute("SELECT id,nome,perfil FROM usuario WHERE id=?", (uid,)).fetchone()
        if not alvo: raise HTTPException(404, "Usuário não encontrado")
        if uid == s["usuario_id"] and perfil != "Administrador": raise HTTPException(409, "Não rebaixe sua própria conta; outro Administrador pode alterar seu perfil")
        if c.execute("SELECT 1 FROM usuario WHERE nome=? COLLATE NOCASE AND id<>?", (nome,uid)).fetchone(): raise HTTPException(409, "Já existe usuário com esse nome")
        if alvo["perfil"] == "Administrador" and perfil != "Administrador" and c.execute("SELECT COUNT(*) FROM usuario WHERE perfil='Administrador'").fetchone()[0] <= 1:
            raise HTTPException(409, "Não é possível remover o último Administrador")
        antes = json.dumps({"nome":alvo["nome"],"perfil":alvo["perfil"]},ensure_ascii=False)
        c.execute("UPDATE usuario SET nome=?,perfil=? WHERE id=?", (nome,perfil,uid))
        auditar(c, s, "editar_usuario", str(uid), antes, json.dumps({"nome":nome,"perfil":perfil},ensure_ascii=False))
    return {}

@app.delete("/api/usuarios/{uid}")
def excluir_usuario(uid: int, req: Request):
    with db() as c:
        s = exigir_admin(req, c, True)
        alvo = c.execute("SELECT id,nome,perfil FROM usuario WHERE id=?", (uid,)).fetchone()
        if not alvo: raise HTTPException(404, "Usuário não encontrado")
        if uid == s["usuario_id"]: raise HTTPException(409, "Não é possível excluir o usuário conectado")
        if alvo["perfil"] == "Administrador" and c.execute("SELECT COUNT(*) FROM usuario WHERE perfil='Administrador'").fetchone()[0] <= 1:
            raise HTTPException(409, "Não é possível excluir o último Administrador")
        c.execute("DELETE FROM sessao WHERE usuario_id=?", (uid,))
        c.execute("DELETE FROM usuario WHERE id=?", (uid,))
        auditar(c, s, "excluir_usuario", str(uid), json.dumps({"nome":alvo["nome"],"perfil":alvo["perfil"]},ensure_ascii=False), None)
    return {}

@app.get("/api/historico/{rid}")
def historico(rid: str, req: Request):
    with db() as c:
        usuario(req, c)
        rows = c.execute("SELECT usuario,acao,antes,depois,em FROM auditoria WHERE registro_id=? ORDER BY id DESC LIMIT 100", (rid,)).fetchall()
    def decodificar(v):
        if not v: return None
        try: return json.loads(v)
        except (TypeError, ValueError): return v
    return [{"usuario": r["usuario"], "acao": r["acao"], "antes": decodificar(r["antes"]),
             "depois": decodificar(r["depois"]), "em": r["em"]} for r in rows]

@app.get("/api/resumo/{n}")
def resumo(n: int, mes: str, req: Request):
    with db() as c:
        usuario(req, c)
        out = financeiro.resumo(c, mes) if n == 5 else gerencial.resumo(c, mes) if n == 11 else calculos.resumo(n, mes, {k: ler(c, k) for k in ("leite.dia","caixa.abertura","caixa.entradas","caixa.saidas","vendas.entregas")})
    return {k: v if isinstance(v, str) else f"{v:.2f}" for k, v in out.items()}
@app.get("/api/csv/{sec}")
def exportar(sec: str, req: Request):
    if sec not in SECOES: raise HTTPException(404)
    with db() as c:
        usuario(req, c); rows = ler(c, sec)
    out = io.StringIO(); w = csv.writer(out, delimiter=";")
    campos = SECOES[sec]["fields"]; w.writerow([f["label"] for f in campos])
    for r in rows:
        linha = []
        for f in campos:
            v = r.get(f["key"], "")
            if f["type"] in ("t","l") and v[:1] in "=+-@" and v: v = "'" + v
            elif f["type"] in ("n","m","M"): v = v.replace(".", ",")
            linha.append(v)
        w.writerow(linha)
    return Response("\ufeff"+out.getvalue(), media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="{sec}.csv"'})

MAX_ANEXO = 10 * 1024 * 1024
TIPOS_ANEXO = {".pdf": ("application/pdf", lambda b: b.startswith(b"%PDF-")),
               ".png": ("image/png", lambda b: b.startswith(b"\x89PNG\r\n\x1a\n")),
               ".jpg": ("image/jpeg", lambda b: b.startswith(b"\xff\xd8\xff")),
               ".jpeg": ("image/jpeg", lambda b: b.startswith(b"\xff\xd8\xff")),
               ".webp": ("image/webp", lambda b: len(b) >= 12 and b[:4] == b"RIFF" and b[8:12] == b"WEBP")}

def pasta_anexos():
    p = caminho().parent / "anexos"; p.mkdir(parents=True, exist_ok=True); return p

@app.get("/api/anexos/{sec}/{rid}")
def listar_anexos(sec: str, rid: str, req: Request):
    if sec not in SECOES: raise HTTPException(404, "Seção inexistente")
    with db() as c:
        usuario(req, c)
        rows = c.execute("SELECT id,nome_original,mime,tamanho,enviado_por,enviado_em FROM anexos WHERE secao=? AND registro_id=? ORDER BY enviado_em DESC", (sec,rid)).fetchall()
    return [dict(r) for r in rows]

@app.post("/api/anexos/{sec}/{rid}")
async def enviar_anexo(sec: str, rid: str, req: Request, arquivo: UploadFile = File(...)):
    if sec not in SECOES: raise HTTPException(404, "Seção inexistente")
    with db() as c:
        s = usuario(req, c, True)
        if not any(r["_id"] == rid for r in ler(c, sec)): raise HTTPException(404, "Registro não encontrado")
        nome = (arquivo.filename or "arquivo").replace("\\", "/").split("/")[-1]
        nome = re.sub(r"[\x00-\x1f\x7f]", "", nome).strip()[:180] or "arquivo"
        ext = os.path.splitext(nome)[1].lower()
        if ext not in TIPOS_ANEXO: raise HTTPException(415, "Formato não permitido. Use PDF, PNG, JPG ou WEBP.")
        conteudo = await arquivo.read(MAX_ANEXO + 1)
        if not conteudo: raise HTTPException(422, "Arquivo vazio")
        if len(conteudo) > MAX_ANEXO: raise HTTPException(413, "Arquivo maior que 10 MB")
        mime, assinatura = TIPOS_ANEXO[ext]
        if not assinatura(conteudo): raise HTTPException(415, "O conteúdo do arquivo não corresponde à extensão informada")
        aid = str(uuid.uuid4()); armazenado = aid + ext; pasta = pasta_anexos()
        destino = pasta / armazenado; temporario = pasta / (armazenado + ".tmp")
        try:
            temporario.write_bytes(conteudo); os.replace(temporario, destino)
            c.execute("INSERT INTO anexos VALUES(?,?,?,?,?,?,?,?,?)", (aid,sec,rid,nome,armazenado,mime,len(conteudo),s["nome"],time.time()))
            auditar(c, s, "anexar", rid, None, json.dumps({"anexo_id":aid,"nome":nome,"tamanho":len(conteudo)},ensure_ascii=False))
        except Exception:
            temporario.unlink(missing_ok=True); destino.unlink(missing_ok=True); raise
    return {"id":aid,"nome":nome,"tamanho":len(conteudo)}

@app.get("/api/anexo/{aid}")
def baixar_anexo(aid: str, req: Request):
    with db() as c:
        usuario(req, c)
        r = c.execute("SELECT * FROM anexos WHERE id=?", (aid,)).fetchone()
    if not r: raise HTTPException(404, "Anexo não encontrado")
    arquivo = pasta_anexos() / r["nome_armazenado"]
    if not arquivo.is_file(): raise HTTPException(404, "Arquivo físico não encontrado")
    return FileResponse(arquivo, media_type=r["mime"], filename=r["nome_original"], headers={"X-Content-Type-Options":"nosniff"})

@app.delete("/api/anexo/{aid}")
def excluir_anexo(aid: str, req: Request):
    with db() as c:
        s = usuario(req, c, True)
        r = c.execute("SELECT * FROM anexos WHERE id=?", (aid,)).fetchone()
        if not r: raise HTTPException(404, "Anexo não encontrado")
        c.execute("DELETE FROM anexos WHERE id=?", (aid,))
        auditar(c, s, "remover_anexo", r["registro_id"], json.dumps({"anexo_id":aid,"nome":r["nome_original"]},ensure_ascii=False), None)
    (pasta_anexos() / r["nome_armazenado"]).unlink(missing_ok=True)
    return {}

@app.get("/api/xlsx")
def exportar_xlsx(req: Request):
    with db() as c:
        usuario(req, c)
        dados = {sec: enfeitar(c, sec, ler(c, sec)) for sec in SECOES}
    arquivo = relatorios.xlsx(PAGINAS, SECOES, dados)
    nome = f"livro-gestao-{date.today().isoformat()}.xlsx"
    return Response(arquivo, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f'attachment; filename="{nome}"'})

@app.get("/api/pdf")
def exportar_pdf(req: Request):
    with db() as c:
        usuario(req, c)
        dados = {sec: enfeitar(c, sec, ler(c, sec)) for sec in SECOES}
    arquivo = relatorios.pdf(PAGINAS, SECOES, dados)
    nome = f"livro-gestao-{date.today().isoformat()}.pdf"
    return Response(arquivo, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{nome}"'})

def mes_valido(mes):
    try: date.fromisoformat(mes+"-01")
    except ValueError: raise HTTPException(422, "Mês inválido")
    return mes
@app.get("/api/comparativo")
def comparativo(mes: str, req: Request):
    with db() as c:
        usuario(req, c); return gerencial.comparativo(c, mes_valido(mes))
@app.get("/api/indicadores")
def indicadores(mes: str, req: Request):
    with db() as c:
        usuario(req, c); return gerencial.indicadores(c, mes_valido(mes))
@app.get("/api/extrato")
def extrato(nome: str, req: Request):
    with db() as c:
        usuario(req, c); return integracao.extrato(c, nome)
@app.get("/api/vencimentos")
def vencimentos(req: Request):
    with db() as c:
        usuario(req, c); return financeiro.vencimentos(c)
@app.get("/api/baixas/{tid}")
def baixas(tid: str, req: Request):
    with db() as c:
        usuario(req, c); return financeiro.baixas(c, tid)
@app.post("/api/baixas/{sec}/{tid}")
async def baixar(sec: str, tid: str, req: Request):
    d = await req.json()
    with db() as c:
        s = usuario(req, c, True)
        if sec not in financeiro.TITULOS: raise HTTPException(404)
        try:
            chave = str(uuid.UUID(d["chave"])); data = date.fromisoformat(d["data"]).isoformat()
            valor = Decimal(str(d["valor"]).replace(",", "."))
            if not valor.is_finite() or valor != valor.quantize(Decimal("0.01")): raise ValueError
        except (KeyError, ValueError, InvalidOperation): raise HTTPException(422, "Confira data e valor")
        return financeiro.dar_baixa(c, s, sec, tid, chave, data, valor, str(d.get("forma") or "Outros")[:40], d.get("confirmar") is True, auditar)
@app.post("/api/estornar/{bid}")
def estornar(bid: str, req: Request):
    with db() as c:
        s = usuario(req, c, True)
        if s["perfil"] != "Administrador": raise HTTPException(403, "Somente o Administrador estorna")
        financeiro.estornar(c, s, bid, auditar)
    return {}

if __name__ == "__main__":
    from getpass import getpass
    criar_usuario(input("Usuário: "), getpass("Senha (mín. 8): "), input("Perfil (Administrador/Operador/Consulta): "))
    print("Usuário criado.")
