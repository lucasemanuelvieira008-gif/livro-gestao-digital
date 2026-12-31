import pytest
from fastapi.testclient import TestClient
from livro import app as A, paginas
import backup

@pytest.fixture
def cli(tmp_path, monkeypatch):
    monkeypatch.setenv("LIVRO_DB", str(tmp_path/"t.db")); monkeypatch.setenv("LIVRO_BACKUP_DIR", str(tmp_path/"backups")); A.FALHAS.clear()
    A.criar_usuario("adm","segredo123","Administrador"); A.criar_usuario("ver","segredo123","Consulta")
    c = TestClient(A.app)
    c.headers["x-csrf"] = c.post("/api/entrar", json={"nome":"adm","senha":"segredo123"}).json()["csrf"]
    return c
def novo(c, s, **d):
    r = c.post("/api/s/"+s, json=d); assert r.status_code == 200, r.text; return r.json()["id"]
def test_doze_paginas(cli):
    assert [p["n"] for p in paginas.PAGINAS] == list(range(1,13))
    with A.db() as c:
        assert c.execute("PRAGMA user_version").fetchone()[0] == 6
        assert c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='anexos'").fetchone()
def test_crud_validacao_filtro_csv(cli):
    assert cli.post("/api/s/maq.cadastro", json={"nome_da_maquina":"Trator"}).status_code == 422
    i = novo(cli,"maq.cadastro",nome_da_maquina="=Trator",tipo="Pneu")
    u = f"/api/s/maq.cadastro/{i}"
    assert cli.put(u+"?versao=1", json={"nome_da_maquina":"Trator","tipo":"X"}).status_code == 200
    assert cli.put(u+"?versao=1", json={"nome_da_maquina":"A","tipo":"X"}).status_code == 409
    assert cli.get("/api/s/maq.cadastro?busca=trat").json()["total"] == 1
    assert "Trator" in cli.get("/api/csv/maq.cadastro").text
    assert cli.delete(u+"?versao=2").status_code == 200
    assert cli.get("/api/s/maq.cadastro").json()["total"] == 0
    with A.db() as c: assert c.execute("SELECT COUNT(*) FROM auditoria").fetchone()[0] == 3
def test_calculos(cli):
    novo(cli,"leite.dia",data="2026-12-01",vacas_em_lactacao="10",vacas_secas="2",bezerros="3",manha_l="60",tarde_l="40",venda_l="100",preco_r_l="2,50")
    r = cli.get("/api/s/leite.dia").json()["itens"][0]["_calc"]
    assert (r["Total de vacas"], r["Total do rebanho"]) == ("12","15")
    m = cli.get("/api/resumo/2?mes=2026-12").json()
    assert (m["Média por vaca (L/dia)"], m["Receita bruta (R$)"]) == ("10.00","250.00")
    novo(cli,"func.salarios",data_do_pagamento="2026-12-05",mes_de_referencia="12/2026",funcionario="Ana",salario_diaria_r="2000",adicionais_r="100",descontos_r="50",adiantamentos_r="300")
    assert cli.get("/api/s/func.salarios").json()["itens"][0]["_calc"]["Líquido (R$)"] == "1750.00"
    novo(cli,"caixa.abertura",saldo_inicial_r="100")
    novo(cli,"caixa.entradas",data="2026-11-01",descricao="a",origem="Leite",valor_r="50")
    assert cli.post("/api/s/caixa.saidas",json={"data":"2026-12-01","descricao":"b","categoria":"c","valor_r":"20"}).status_code == 422
    novo(cli,"caixa.saidas",data="2026-12-01",descricao="b",categoria="c",atividade="Agricultura",valor_r="20")
    m = cli.get("/api/resumo/4?mes=2026-12").json()
    assert (m["Saldo anterior (R$)"], m["Saldo final (R$)"]) == ("150.00","130.00")
    novo(cli,"estoque.mov",data="2026-12-01",insumo="Milho",entrada="10",saida_uso="3",unidade="saco")
    novo(cli,"estoque.conferencia",data="2026-12-02",insumo="milho",contagem_real="6")
    assert cli.get("/api/s/estoque.conferencia").json()["itens"][0]["_calc"]["Diferença"] == "-1"
def test_permissoes(cli):
    v = TestClient(A.app)
    v.headers["x-csrf"] = v.post("/api/entrar", json={"nome":"ver","senha":"segredo123"}).json()["csrf"]
    assert v.post("/api/s/maq.cadastro", json={}).status_code == 403
    del cli.headers["x-csrf"]; assert cli.post("/api/s/maq.cadastro", json={}).status_code == 403
    assert TestClient(A.app).get("/api/s/maq.cadastro").status_code == 401
def test_backup_restauracao(cli, tmp_path, monkeypatch):
    novo(cli,"maq.cadastro",nome_da_maquina="T",tipo="x")
    backup.copiar(A.caminho(), tmp_path/"b.db"); monkeypatch.setenv("LIVRO_DB", str(tmp_path/"r.db"))
    backup.copiar(tmp_path/"b.db", A.caminho())
    with A.db() as c: assert len(A.ler(c,"maq.cadastro")) == 1

def test_backup_recusa_arquivo_corrompido_sem_tocar_destino(cli, tmp_path):
    import sqlite3
    destino = A.caminho()
    antes = destino.read_bytes()
    ruim = tmp_path / "corrompido.db"
    ruim.write_bytes(b"isto nao e um banco sqlite")
    with pytest.raises((ValueError, sqlite3.DatabaseError)):
        backup.copiar(ruim, destino)
    assert destino.read_bytes() == antes


def test_restauracao_valida_e_preserva_backup_atual(cli, tmp_path, monkeypatch):
    import sqlite3
    from pathlib import Path
    novo(cli, "maq.cadastro", nome_da_maquina="Atual", tipo="Trator")
    atual = A.caminho()
    fonte = tmp_path / "fonte.db"
    backup.copiar(atual, fonte)
    # Remove o registro da cópia de origem, mantendo esquema e usuário.
    with sqlite3.connect(fonte) as c:
        c.execute("DELETE FROM maq_cadastro")
    monkeypatch.setenv("LIVRO_DB", str(tmp_path / "destino.db"))
    destino = A.caminho()
    backup.copiar(atual, destino)
    restaurado = backup.restaurar(fonte)
    assert restaurado == destino
    with sqlite3.connect(destino) as c:
        assert c.execute("SELECT COUNT(*) FROM maq_cadastro").fetchone()[0] == 0
    assert list((tmp_path / "backups").glob("livro-*.zip"))

def test_crud_em_todas_as_secoes_das_12_paginas(cli):
    from datetime import date, timedelta
    hoje = date.today()
    def valor(f):
        tipo = f["type"]
        if tipo == "d": return hoje.isoformat()
        if tipo == "h": return "08:00"
        if tipo == "s": return f["options"][0]
        if tipo in ("n", "i"): return "1"
        if tipo in ("m", "M"): return "1.00"
        return "Teste automatizado"
    total = 0
    for pagina in paginas.PAGINAS:
        for secao in pagina["sections"]:
            chave = secao["key"]
            dados = {f["key"]: valor(f) for f in secao["fields"] if f["required"]}
            if chave in ("func.obrigacoes", "func.adiantamentos"):
                dados["competencia"] = hoje.strftime("%Y-%m")
            if chave == "vendas.entregas":
                dados["condicao_de_venda"] = "A prazo"
                dados["vencimento"] = (hoje + timedelta(days=10)).isoformat()
            criado = cli.post(f"/api/s/{chave}", json=dados)
            assert criado.status_code == 200, f"Página {pagina['n']} / {chave}: {criado.text}"
            rid = criado.json()["id"]
            itens = cli.get(f"/api/s/{chave}").json()["itens"]
            registro = next(x for x in itens if x["_id"] == rid)
            editado = cli.put(f"/api/s/{chave}/{rid}?versao={registro['_versao']}", json=dados)
            assert editado.status_code == 200, f"Edição {chave}: {editado.text}"
            registro = next(x for x in cli.get(f"/api/s/{chave}").json()["itens"] if x["_id"] == rid)
            removido = cli.delete(f"/api/s/{chave}/{rid}?versao={registro['_versao']}")
            assert removido.status_code == 200, f"Exclusão {chave}: {removido.text}"
            assert all(x["_id"] != rid for x in cli.get(f"/api/s/{chave}").json()["itens"])
            total += 1
    assert total == sum(len(p["sections"]) for p in paginas.PAGINAS)

def test_campos_condicionais_e_entrada_de_competencia_na_interface():
    from pathlib import Path
    html = (Path(A.RAIZ) / "static" / "index.html").read_text(encoding="utf-8")
    assert "f.key==='competencia'?'month'" in html
    assert "venc.required=cond.value==='A prazo'" in html
    assert "navigator.serviceWorker.register('/sw.js')" in html
    assert "if('serviceWorker' in navigator && (location.protocol==='https:' || location.hostname==='localhost'))" in html
    assert "if('serviceWorker'in navigator)navigator.serviceWorker.register('/sw.js')" not in html
    assert paginas.SECOES["func.adiantamentos"]["fields"][-2]["required"] is True
    assert paginas.SECOES["func.adiantamentos"]["fields"][-1]["required"] is True
    cond = next(f for f in paginas.SECOES["vendas.entregas"]["fields"] if f["key"] == "condicao_de_venda")
    assert cond["required"] is True

def test_dre_e_custo_de_mao_de_obra_descontam_adiantamento(cli):
    from datetime import date
    mes = date.today().strftime("%Y-%m")
    novo(cli, "func.obrigacoes", data_de_vencimento=date.today().isoformat(), competencia=mes,
         funcionario="Ana", atividade="Pecuária leiteira", salario_diaria_r="2000",
         adicionais_r="100", descontos_r="50")
    novo(cli, "func.adiantamentos", data=date.today().isoformat(), funcionario="Ana",
         valor_r="300", competencia=mes, atividade="Pecuária leiteira")
    dre = cli.get(f"/api/resumo/11?mes={mes}").json()
    assert dre["Despesas operacionais (competência)"] == "2050.00"
    indicadores = cli.get(f"/api/indicadores?mes={mes}").json()
    mao_obra = next(x for x in indicadores if x["indicador"] == "Custo de mão de obra")
    assert mao_obra["resultado"] == "2050.00"
    assert dre["Caixa: Saídas (R$)"] == "300.00"


def test_estoque_minimo_compara_unidade_separadamente(cli):
    from datetime import date
    hoje = date.today().isoformat(); mes = date.today().strftime("%Y-%m")
    novo(cli, "estoque.mov", data=hoje, insumo="Milho", entrada="3", saida_uso="0", unidade="kg")
    novo(cli, "estoque.mov", data=hoje, insumo="Milho", entrada="20", saida_uso="0", unidade="saco")
    novo(cli, "estoque.conferencia", data=hoje, insumo="Milho", unidade="kg", estoque_minimo="5")
    novo(cli, "estoque.conferencia", data=hoje, insumo="Milho", unidade="saco", estoque_minimo="15")
    indicadores = cli.get(f"/api/indicadores?mes={mes}").json()
    abaixo = next(x for x in indicadores if x["indicador"] == "Itens abaixo do mínimo")
    assert abaixo["resultado"] == "1.00"


def test_resumo_caixa_aceita_saida_legada_sem_atividade():
    from livro.calculos import resumo
    dados = {"caixa.abertura": [], "caixa.entradas": [],
             "caixa.saidas": [{"data": "2026-12-01", "valor_r": "10.00"}]}
    r = resumo(11, "2026-12", dados)
    assert r["Saídas (R$)"] == 10
    assert r["Pago no caixa: Sem atividade"] == 10

def test_resumo_leite_media_diaria_por_vaca_e_preco_ponderado(cli):
    novo(cli, "leite.dia", data="2026-12-01", vacas_em_lactacao="10", manha_l="50", tarde_l="50",
         venda_l="90", preco_r_l="2.00", consumo_proprio_l="10")
    novo(cli, "leite.dia", data="2026-12-02", vacas_em_lactacao="20", manha_l="60", tarde_l="60",
         venda_l="100", preco_r_l="3.00", consumo_proprio_l="20")
    r = cli.get("/api/resumo/2?mes=2026-12").json()
    assert r["Produção total (L)"] == "220.00"
    assert r["Média diária (L)"] == "110.00"
    assert r["Média por vaca (L/dia)"] == "7.33"
    assert r["Preço médio (R$/L)"] == "2.53"
    assert r["Receita bruta (R$)"] == "480.00"

def test_exportacao_integral_xlsx_e_pdf_autenticada(cli):
    from io import BytesIO
    from openpyxl import load_workbook
    novo(cli, "leite.dia", data="2026-12-01", vacas_em_lactacao="10", manha_l="50", tarde_l="40")
    novo(cli, "maq.cadastro", nome_da_maquina="=SUM(1,1)", tipo="Teste")
    x = cli.get("/api/xlsx")
    assert x.status_code == 200
    assert "spreadsheetml" in x.headers["content-type"]
    wb = load_workbook(BytesIO(x.content), read_only=True)
    assert len(wb.sheetnames) == 51
    assert "Leia-me" in wb.sheetnames
    assert any(name.startswith("P2_") for name in wb.sheetnames)
    assert any(cell.value == "'=SUM(1,1)" for ws in wb.worksheets for row in ws.iter_rows() for cell in row)
    p = cli.get("/api/pdf")
    assert p.status_code == 200
    assert p.headers["content-type"] == "application/pdf"
    assert p.content.startswith(b"%PDF-")
    assert len(p.content) > 2000


def test_exportacoes_exigem_login(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    monkeypatch.setenv("LIVRO_DB", str(tmp_path/"sem_sessao.db")); monkeypatch.setenv("LIVRO_BACKUP_DIR", str(tmp_path/"backups"))
    A.criar_usuario("adm_export", "segredo123", "Administrador")
    c = TestClient(A.app)
    assert c.get("/api/xlsx").status_code == 401
    assert c.get("/api/pdf").status_code == 401

def test_anexos_pdf_listar_baixar_excluir_e_auditar(cli):
    rid = novo(cli, "maq.cadastro", nome_da_maquina="Trator", tipo="Pneu")
    payload = b"%PDF-1.4\n% teste de anexo\n%%EOF"
    envio = cli.post(f"/api/anexos/maq.cadastro/{rid}", files={"arquivo": ("../../nota.pdf", payload, "application/pdf")})
    assert envio.status_code == 200, envio.text
    aid = envio.json()["id"]
    lista = cli.get(f"/api/anexos/maq.cadastro/{rid}").json()
    assert len(lista) == 1 and lista[0]["nome_original"] == "nota.pdf"
    baixado = cli.get(f"/api/anexo/{aid}")
    assert baixado.status_code == 200 and baixado.content == payload
    hist = cli.get(f"/api/historico/{rid}").json()
    assert any(x["acao"] == "anexar" for x in hist)
    assert cli.delete(f"/api/anexo/{aid}").status_code == 200
    assert cli.get(f"/api/anexo/{aid}").status_code == 404
    assert any(x["acao"] == "remover_anexo" for x in cli.get(f"/api/historico/{rid}").json())


def test_anexos_recusam_extensao_e_conteudo_incorretos(cli):
    rid = novo(cli, "maq.cadastro", nome_da_maquina="Trator", tipo="Pneu")
    ext = cli.post(f"/api/anexos/maq.cadastro/{rid}", files={"arquivo": ("arquivo.exe", b"MZ", "application/octet-stream")})
    assert ext.status_code == 415
    conteudo = cli.post(f"/api/anexos/maq.cadastro/{rid}", files={"arquivo": ("falso.pdf", b"nao e pdf", "application/pdf")})
    assert conteudo.status_code == 415


def test_migracao_banco_versao_4_para_5_preserva_dados(tmp_path):
    import sqlite3
    banco = tmp_path / "v4.db"
    c = sqlite3.connect(banco, isolation_level=None)
    c.executescript((A.RAIZ / "livro" / "001_inicial.sql").read_text(encoding="utf-8"))
    A.script(c, "002_setores.sql"); A.script(c, "003_financeiro.sql"); A.script(c, "004_integracao.sql")
    c.execute("INSERT INTO maq_cadastro(id,nome_da_maquina,tipo) VALUES('abc','Trator','Pneu')")
    c.close()
    resultado = __import__("livro.migrar", fromlist=["migrar"]).migrar(banco)
    c = sqlite3.connect(banco)
    assert c.execute("PRAGMA user_version").fetchone()[0] == 6
    assert c.execute("SELECT nome_da_maquina FROM maq_cadastro WHERE id='abc'").fetchone()[0] == "Trator"
    assert c.execute("SELECT COUNT(*) FROM anexos").fetchone()[0] == 0
    c.close()
    assert resultado["integridade"] == "ok"

def test_anexos_limite_de_tamanho_e_perfil_consulta(cli):
    from fastapi.testclient import TestClient
    rid = novo(cli, "maq.cadastro", nome_da_maquina="Trator", tipo="Pneu")
    payload = b"%PDF-1.4\n" + (b"x" * (10*1024*1024))
    grande = cli.post(f"/api/anexos/maq.cadastro/{rid}", files={"arquivo": ("grande.pdf", payload, "application/pdf")})
    assert grande.status_code == 413
    pequeno = cli.post(f"/api/anexos/maq.cadastro/{rid}", files={"arquivo": ("nota.pdf", b"%PDF-1.4\n%%EOF", "application/pdf")})
    aid = pequeno.json()["id"]
    consulta = TestClient(A.app)
    csrf = consulta.post("/api/entrar", json={"nome":"ver", "senha":"segredo123"}).json()["csrf"]
    consulta.headers["x-csrf"] = csrf
    assert consulta.get(f"/api/historico/{rid}").status_code == 200
    assert consulta.get(f"/api/anexos/maq.cadastro/{rid}").status_code == 200
    assert consulta.post(f"/api/anexos/maq.cadastro/{rid}", files={"arquivo": ("outro.pdf", b"%PDF-1.4", "application/pdf")}).status_code == 403
    assert consulta.delete(f"/api/anexo/{aid}").status_code == 403

def test_backup_zip_inclui_e_restaura_anexos(cli, tmp_path, monkeypatch):
    import backup as B
    import sqlite3
    rid = novo(cli, "maq.cadastro", nome_da_maquina="Trator", tipo="Pneu")
    conteudo = b"%PDF-1.4\nbackup anexo\n%%EOF"
    envio = cli.post(f"/api/anexos/maq.cadastro/{rid}", files={"arquivo": ("nota.pdf", conteudo, "application/pdf")})
    assert envio.status_code == 200
    arquivo_backup = B.criar()
    assert arquivo_backup.suffix == ".zip"
    monkeypatch.setenv("LIVRO_DB", str(tmp_path / "restaurado.db"))
    B.restaurar(arquivo_backup)
    with sqlite3.connect(tmp_path / "restaurado.db") as c:
        meta = c.execute("SELECT nome_armazenado FROM anexos").fetchone()
    assert meta is not None
    assert (tmp_path / "anexos" / meta[0]).read_bytes() == conteudo

def test_interface_tem_layout_mobile_e_rotulos_responsivos():
    from pathlib import Path
    html = (Path(A.RAIZ) / "static" / "index.html").read_text(encoding="utf-8")
    assert 'name="viewport" content="width=device-width,initial-scale=1"' in html
    assert ".tab table.registros td:before{content:attr(data-label)" in html
    assert 'data-label="${esc(f.label)}"' in html
    assert "@media(max-width:600px)" in html
    assert "grid-template-columns:1fr" in html

def test_sessoes_limite_bloqueio_login_e_cookie_seguro(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    monkeypatch.setenv("LIVRO_DB", str(tmp_path/"seguranca.db")); monkeypatch.setenv("LIVRO_BACKUP_DIR", str(tmp_path/"backups")); A.FALHAS.clear()
    for nome in ("u1", "u2", "u3", "u4"):
        A.criar_usuario(nome, "senhaSegura123", "Administrador")
    c = TestClient(A.app, base_url="https://testserver")
    r = c.post("/api/entrar", json={"nome":"u1", "senha":"senhaSegura123"})
    assert r.status_code == 200
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "secure" in cookie and "samesite=strict" in cookie
    for nome in ("u2", "u3"):
        assert TestClient(A.app).post("/api/entrar", json={"nome":nome,"senha":"senhaSegura123"}).status_code == 200
    assert TestClient(A.app).post("/api/entrar", json={"nome":"u4","senha":"senhaSegura123"}).status_code == 409
    for _ in range(5):
        assert TestClient(A.app).post("/api/entrar", json={"nome":"u4","senha":"errada"}).status_code == 401
    assert TestClient(A.app).post("/api/entrar", json={"nome":"u4","senha":"senhaSegura123"}).status_code == 429


def test_certificado_local_tem_san_ip_e_chave_ca_protegida(tmp_path, monkeypatch):
    import certificado_local as cert
    from cryptography import x509
    from cryptography.hazmat.primitives import serialization
    monkeypatch.setattr(cert, "BASE", tmp_path/"certificados")
    monkeypatch.setattr(cert, "getpass", lambda prompt: "SenhaMuitoSegura123")
    cert.gerar("192.168.1.50")
    ca = x509.load_pem_x509_certificate((cert.BASE/"ca.crt").read_bytes())
    servidor = x509.load_pem_x509_certificate((cert.BASE/"servidor.crt").read_bytes())
    sans = servidor.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    assert x509.IPAddress(__import__("ipaddress").ip_address("192.168.1.50")) in sans
    assert servidor.issuer == ca.subject
    with pytest.raises(TypeError):
        serialization.load_pem_private_key((cert.BASE/"ca.key").read_bytes(), password=None)
    cert.gerar("192.168.1.51")
    ca2 = x509.load_pem_x509_certificate((cert.BASE/"ca.crt").read_bytes())
    assert ca.fingerprint(__import__("cryptography.hazmat.primitives.hashes", fromlist=["SHA256"]).SHA256()) == ca2.fingerprint(__import__("cryptography.hazmat.primitives.hashes", fromlist=["SHA256"]).SHA256())

def test_administrador_gerencia_usuarios_e_protege_ultimo_admin(cli):
    lista = cli.get("/api/usuarios").json()
    admin = next(u for u in lista if u["nome"] == "adm")
    assert cli.put(f"/api/usuarios/{admin['id']}", json={"nome":"adm","perfil":"Consulta"}).status_code == 409
    criado = cli.post("/api/usuarios", json={"nome":"operador1","senha":"senha1234","perfil":"Operador"})
    assert criado.status_code == 200
    uid = criado.json()["id"]
    assert cli.put(f"/api/usuarios/{uid}", json={"nome":"operador_campo","perfil":"Consulta"}).status_code == 200
    atual = next(u for u in cli.get("/api/usuarios").json() if u["id"] == uid)
    assert atual["nome"] == "operador_campo" and atual["perfil"] == "Consulta"
    assert cli.delete(f"/api/usuarios/{uid}").status_code == 200
    assert cli.put(f"/api/usuarios/{admin['id']}", json={"nome":"adm","perfil":"Operador"}).status_code == 409
    assert cli.delete(f"/api/usuarios/{admin['id']}").status_code == 409


def test_operador_nao_pode_gerenciar_usuarios(cli):
    from fastapi.testclient import TestClient
    A.criar_usuario("op", "senha1234", "Operador")
    c = TestClient(A.app)
    c.headers["x-csrf"] = c.post("/api/entrar", json={"nome":"op","senha":"senha1234"}).json()["csrf"]
    assert c.get("/api/usuarios").status_code == 403
    assert c.post("/api/usuarios", json={"nome":"novo","senha":"senha1234","perfil":"Consulta"}).status_code == 403

def test_scripts_windows_verificam_todas_as_dependencias():
    from pathlib import Path
    base = Path(A.RAIZ)
    modulos = ("fastapi", "uvicorn", "openpyxl", "reportlab", "multipart", "cryptography")
    for nome in ("INICIAR.bat", "REDEFINIR_SENHA.bat"):
        conteudo = (base/nome).read_text(encoding="utf-8")
        assert all(m in conteudo for m in modulos)
    assert (base/"INICIAR_HTTPS.bat").is_file()
    assert (base/"certificado_local.py").is_file()
    assert (base/".gitignore").is_file()

def test_interface_de_cadastro_reutiliza_fluxo_modal_em_todas_as_secoes():
    from pathlib import Path
    html = (Path(A.RAIZ) / "static" / "index.html").read_text(encoding="utf-8")
    assert '<dialog id="dlg"></dialog>' in html
    assert 'data-add="${s.key}"' in html
    assert "window.openRecordForm= function(k,i)" in html
    assert "d.showModal()" in html
    assert "Salvar informação" in html
    assert "await api(url,i?'PUT':'POST',dados)" in html
    assert "d.close();await abrir(atual)" in html
    assert "document.querySelectorAll('[data-add]')" in html
    assert "i:'number'" in html and "m:'number'" in html
    assert len(paginas.SECOES) == 49
    assert sum(len(p["sections"]) for p in paginas.PAGINAS) == 50  # evento compartilhado nas páginas 2 e 10

def test_biblioteca_indicadores_predefinida_com_metadados_e_status(cli):
    from datetime import date
    mes = date.today().strftime('%Y-%m')
    # A biblioteca deve estar disponível mesmo sem registros operacionais.
    r = cli.get(f'/api/indicadores?mes={mes}')
    assert r.status_code == 200
    itens = r.json()
    nomes = {(x['grupo'], x['indicador']) for x in itens}
    assert ('Produção leiteira', 'Produção total') in nomes
    assert ('Financeiro', 'Resultado operacional') in nomes
    assert ('Agricultura', 'Produtividade') in nomes
    assert ('Rebanho e saúde', 'Taxa de prenhez (%)') in nomes
    assert all({'unidade','direcao','fonte','formula','avaliacao'} <= set(x) for x in itens)
    prod = next(x for x in itens if x['indicador'] == 'Produção total')
    assert prod['estado'] == 'Indisponível'
    assert prod['avaliacao'] == 'Aguardando dados'


def test_meta_de_indicador_avalia_direcao_correta(cli):
    from datetime import date
    mes = date.today().strftime('%Y-%m')
    novo(cli, 'leite.dia', data=date.today().isoformat(), vacas_em_lactacao='10', manha_l='50', tarde_l='50')
    novo(cli, 'ind.manual', data=date.today().isoformat(), grupo='Produção leiteira',
         indicador='Produção total', resultado='', meta='120', observacoes='Meta mensal de teste')
    r = cli.get(f'/api/indicadores?mes={mes}').json()
    prod = next(x for x in r if x['indicador'] == 'Produção total')
    assert prod['resultado'] == '100.00'
    assert prod['meta'] == '120'
    assert prod['avaliacao'] == 'Abaixo da meta'
    assert prod['direcao'] == 'maior'


def test_interface_indicadores_em_biblioteca_visual_com_acao_meta():
    from pathlib import Path
    html = (Path(A.RAIZ) / 'static' / 'index.html').read_text(encoding='utf-8')
    assert 'Biblioteca de indicadores da fazenda' in html
    assert 'Configurar indicador / meta' in html
    assert 'Fórmula e origem dos dados' in html
    assert 'indicadores-grid' in html
