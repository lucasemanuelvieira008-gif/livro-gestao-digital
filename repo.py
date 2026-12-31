"""Acesso às tabelas por setor. Dinheiro em centavos (INTEGER); medidas em TEXT decimal exato."""
import time
from decimal import Decimal
from .paginas import SECOES
def tabela(sec): return sec.replace(".", "_")
def q(nome): return '"' + nome + '"'
def para_banco(f, v):
    if v in (None, ""): return None
    if f["type"] in ("m","M"): return int((Decimal(v)*100).to_integral_exact())
    return int(Decimal(v)) if f["type"] == "i" else v
def do_banco(f, v):
    if f["type"] in ("m","M"): return f"{Decimal(v)/100:.2f}"
    return str(v)
def registro(sec, r):
    d = {f["key"]: do_banco(f, r[f["key"]]) for f in SECOES[sec]["fields"] if r[f["key"]] is not None}
    return dict(d, _id=r["id"], _versao=r["meta_versao"], _criado=r["meta_criado_em"])
def ler(c, sec):
    return [registro(sec, r) for r in c.execute(f"SELECT * FROM {q(tabela(sec))} WHERE meta_excluido_em IS NULL ORDER BY meta_criado_em, rowid")]
def inserir(c, sec, rid, d, **meta):
    cols = {"id": rid, **{f["key"]: para_banco(f, d.get(f["key"])) for f in SECOES[sec]["fields"]}}
    cols.update({"meta_"+k: v for k, v in meta.items()})
    c.execute(f"INSERT INTO {q(tabela(sec))} ({','.join(map(q, cols))}) VALUES ({','.join('?'*len(cols))})", list(cols.values()))
def atualizar(c, sec, rid, d):
    fs = SECOES[sec]["fields"]
    c.execute(f"UPDATE {q(tabela(sec))} SET {','.join(q(f['key'])+'=?' for f in fs)}, meta_versao=meta_versao+1 WHERE id=?",
              [para_banco(f, d.get(f["key"])) for f in fs] + [rid])
def apagar(c, sec, rid):
    c.execute(f"UPDATE {q(tabela(sec))} SET meta_excluido_em=?, meta_versao=meta_versao+1 WHERE id=?", (time.time(), rid))
