"""Inicializa o Livro Digital, cria o primeiro Administrador e inicia o servidor."""
import socket, sqlite3, sys, threading, time, webbrowser, os
from livro.app import db, caminho, senha_hash, criar_usuario
from livro.migrar import migrar


def ler_senha(prompt):
    """Lê a senha pelo input padrão para aceitar digitação e colagem no terminal do Windows.

    A senha ficará visível enquanto é digitada/colada. Isso evita que o getpass
    descarte colagens em alguns consoles do Windows.
    """
    return input(prompt)


def pedir_senha():
    print("AVISO: para permitir colar a senha no terminal do Windows, os caracteres ficarão visíveis durante a digitação/colagem.")
    while True:
        s = ler_senha("Crie a senha (mínimo 8 caracteres): ")
        if len(s) < 8:
            print("Senha curta. Use pelo menos 8 caracteres.")
            continue
        confirma = ler_senha("Repita a senha: ")
        if s != confirma:
            print("As senhas não coincidem. Tente novamente.")
            continue
        return s


def preparar(redefinir=False):
    if caminho().exists():
        c = sqlite3.connect(caminho())
        v = c.execute("PRAGMA user_version").fetchone()[0]
        c.close()
        if v in (1, 3, 4, 5):
            print("Atualizando o banco (com backup):", migrar(caminho())["backup"])
    with db() as c:
        nomes = [r[0] for r in c.execute("SELECT nome FROM usuario")]
    if not nomes:
        print("\nPRIMEIRA CONFIGURAÇÃO: crie o usuário Administrador.")
        nome = ""
        while not nome:
            nome = input("Nome de usuário (não precisa ser e-mail): ").strip()
        criar_usuario(nome, pedir_senha(), "Administrador")
        print(f"\nAdministrador '{nome}' criado com sucesso. Guarde sua senha.\n")
    elif redefinir:
        print("Usuários cadastrados:", ", ".join(nomes))
        nome = input("Informe exatamente o usuário que terá a senha redefinida: ").strip()
        real = next((n for n in nomes if n.casefold() == nome.casefold()), None)
        if not real:
            raise ValueError("Usuário não encontrado. Nenhuma alteração foi feita.")
        nova = pedir_senha()
        with db() as c:
            uid = c.execute("SELECT id FROM usuario WHERE nome=?", (real,)).fetchone()[0]
            c.execute("UPDATE usuario SET senha=? WHERE id=?", (senha_hash(nova), uid))
            c.execute("DELETE FROM sessao WHERE usuario_id=?", (uid,))
            c.execute("INSERT INTO auditoria(usuario,acao,em) VALUES(?,?,?)", (real, "redefinir_senha_local", time.time()))
        print("Senha redefinida com sucesso.")
    else:
        print("Configuração de usuários já existe:", ", ".join(nomes))
        print("Para trocar uma senha, feche o sistema e execute REDEFINIR_SENHA.bat.")


if __name__ == "__main__":
    redefinir = "--senha" in sys.argv
    try:
        preparar(redefinir)
    except Exception as exc:
        print("\nNÃO FOI POSSÍVEL CONFIGURAR O USUÁRIO:", str(exc))
        sys.exit(1)
    if not redefinir:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", 8000)) == 0:
                sys.exit("A porta 8000 já está em uso. Feche as outras janelas pretas do programa e tente de novo.")
        import uvicorn
        https = "--https" in sys.argv
        host = "0.0.0.0" if ("--rede" in sys.argv or https) else "127.0.0.1"
        if https:
            cert = os.path.join(os.path.dirname(__file__), "certificados", "servidor.crt")
            chave = os.path.join(os.path.dirname(__file__), "certificados", "servidor.key")
            if not (os.path.isfile(cert) and os.path.isfile(chave)):
                sys.exit("Certificado ausente. Execute INICIAR_HTTPS.bat primeiro.")
            print("\nHTTPS ativo. No computador, abra https://localhost:8000; no iPhone, use o IPv4 do computador.")
            threading.Timer(2, webbrowser.open, ["https://localhost:8000"]).start()
            uvicorn.run("livro.app:app", host=host, port=8000, ssl_certfile=cert, ssl_keyfile=chave)
        else:
            print("\nAbra http://localhost:8000 - NÃO FECHE esta janela enquanto usar o programa.\n")
            if host == "0.0.0.0":
                print("ATENÇÃO: acesso pela rede local usando HTTP. Não use fora de uma rede privada confiável.")
                print("Não exponha esta porta à internet. Para uso seguro no iPhone/PWA, configure HTTPS.")
            threading.Timer(2, webbrowser.open, ["http://localhost:8000"]).start()
            uvicorn.run("livro.app:app", host=host, port=8000)
