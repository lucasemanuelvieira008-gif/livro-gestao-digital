"""python -m livro.migrar  (com o servidor parado). Tudo em uma transação; qualquer diferença desfaz a migração."""
import json, sqlite3, time
from decimal import Decimal
from pathlib import Path
from .paginas import SECOES
from . import repo
PASTA = Path(__file__).parent
def script(c, nome):
    for comando in (PASTA/nome).read_text(encoding="utf-8").split(";\n"):
        if comando.strip(): c.execute(comando)
def igual(f, a, b):
    return Decimal(a) == Decimal(b) if f["type"] in ("n","i","m","M") else a == b
def preservadas(c):
    return {t: [tuple(r) for r in c.execute(f"SELECT * FROM {t} ORDER BY 1")] for t in ("usuario","sessao","auditoria","sync_historico","registro")}
def converter(c):
    antes = preservadas(c)
    script(c, "002_setores.sql"); script(c, "003_financeiro.sql"); script(c, "004_integracao.sql")
    contagem = {}
    for r in c.execute("SELECT * FROM registro").fetchall():
        sec, d = r["secao"], json.loads(r["dados"])
        campos = {f["key"]: f for f in SECOES[sec]["fields"]}
        if set(d) - set(campos): raise ValueError(f"Campo desconhecido no registro {r['id']}")
        meta = {k: r[k] for k in ("farm_id","external_id","origem","revisao","sync_status","versao","criado_por","criado_em","excluido_em")}
        repo.inserir(c, sec, r["id"], d, **meta)
        n = c.execute(f"SELECT * FROM {repo.q(repo.tabela(sec))} WHERE id=?", (r["id"],)).fetchone()
        novo = repo.registro(sec, n)
        lido = {k: v for k, v in novo.items() if k[0] != "_"}
        if set(lido) != set(d) or any(not igual(campos[k], d[k], lido[k]) for k in d) or any(n["meta_"+k] != v for k, v in meta.items()):
            raise ValueError(f"Divergência no registro {r['id']}")
        contagem[sec] = contagem.get(sec, 0) + 1
    for sec, total in contagem.items():
        if c.execute(f"SELECT COUNT(*) FROM {repo.q(repo.tabela(sec))}").fetchone()[0] != total: raise ValueError("Contagem diferente em "+sec)
    if preservadas(c) != antes: raise ValueError("Tabelas preservadas foram alteradas")
    if c.execute("PRAGMA foreign_key_check").fetchall(): raise ValueError("Chave estrangeira inválida")
    c.execute("ALTER TABLE registro RENAME TO registro_legado")
    return contagem, {t: len(v) for t, v in antes.items()}
def integrar(c):
    tabelas = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
    def foto():
        out = {}
        for t in tabelas:
            cur = c.execute(f'SELECT * FROM "{t}" ORDER BY rowid'); out[t] = [tuple(r) for r in cur]
        return out
    antes = foto(); script(c, "004_integracao.sql"); depois = foto()
    for t, linhas in antes.items():
        # colunas novas entram no fim e vazias; o restante deve ser idêntico
        if len(linhas) != len(depois[t]) or any(b[:len(a)] != a or any(x is not None for x in b[len(a):]) for a, b in zip(linhas, depois[t])):
            raise ValueError("Dados alterados em "+t)
    if c.execute("PRAGMA foreign_key_check").fetchall(): raise ValueError("Chave estrangeira inválida")
    return {}, {t: len(v) for t, v in antes.items()}
def migrar(caminho):
    from backup import copiar
    caminho = Path(caminho)
    c = sqlite3.connect(caminho, isolation_level=None); c.row_factory = sqlite3.Row
    try:
        versao = c.execute("PRAGMA user_version").fetchone()[0]
        if versao == 6:
            return {"backup": None, "integridade": c.execute("PRAGMA integrity_check").fetchone()[0], "preservado": {}, "por_secao": {}, "mensagem": "Nada a migrar; banco já está na versão 6."}
        if versao not in (1, 3, 4, 5): raise SystemExit("Versão de banco não suportada para migração.")
        copia = caminho.with_name(f"{caminho.stem}-antes-migracao-{time.strftime('%Y%m%d-%H%M%S')}.db")
        copiar(caminho, copia)
        c.execute("BEGIN IMMEDIATE")
        try:
            if versao == 1:
                contagem, preservado = converter(c)
                script(c, "005_anexos.sql")
            elif versao == 3:
                contagem, preservado = integrar(c)
                script(c, "005_anexos.sql")
            elif versao == 4:
                contagem, preservado = {}, {"tabelas_preservadas": "sem alterações"}
                script(c, "005_anexos.sql")
            else:
                contagem, preservado = {}, {"tabelas_preservadas": "sem alterações"}
            # Snapshot das tabelas e colunas antigas: 006 só acrescenta colunas opcionais.
            tabelas = ("rebanho_eventos", "agro_produtividade", "func_jornada")
            antes = {}
            if versao == 5:
                for tabela in tabelas:
                    cols = [r[1] for r in c.execute(f'PRAGMA table_info("{tabela}")')]
                    antes[tabela] = (cols, [tuple(r) for r in c.execute(f'SELECT * FROM "{tabela}" ORDER BY rowid')])
            script(c, "006_indicadores.sql")
            for tabela, (cols, linhas) in antes.items():
                atuais = [r[1] for r in c.execute(f'PRAGMA table_info("{tabela}")')]
                if atuais[:len(cols)] != cols:
                    raise ValueError("Colunas antigas alteradas em " + tabela)
                depois = [tuple(r) for r in c.execute(f'SELECT * FROM "{tabela}" ORDER BY rowid')]
                if len(linhas) != len(depois) or any(b[:len(cols)] != a or any(x is not None for x in b[len(cols):]) for a,b in zip(linhas,depois)):
                    raise ValueError("Dados existentes alterados em " + tabela)
            if c.execute("PRAGMA foreign_key_check").fetchall(): raise ValueError("Chave estrangeira inválida")
            if c.execute("PRAGMA integrity_check").fetchone()[0] != "ok": raise ValueError("Falha no integrity_check")
            c.execute("COMMIT")
        except BaseException:
            c.execute("ROLLBACK"); raise
        return {"backup": str(copia), "integridade": c.execute("PRAGMA integrity_check").fetchone()[0], "preservado": preservado, "por_secao": contagem}
    finally: c.close()

if __name__ == "__main__":
    from .app import caminho
    print(json.dumps(migrar(caminho()), indent=2, ensure_ascii=False))
