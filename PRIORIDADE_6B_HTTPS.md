# Prioridade 6B — HTTPS na rede local

**Status: implementação concluída; handshake HTTPS testado localmente; instalação e confiança no iPhone real ainda precisam de homologação no dispositivo.**

## Implementado
- Geração de uma autoridade certificadora local (CA) com chave privada protegida por senha.
- Geração de certificado do servidor com SAN para IPv4 informado, localhost, 127.0.0.1 e hostname do computador.
- `INICIAR_HTTPS.bat` orienta a criação do certificado e inicia o FastAPI/Uvicorn com TLS.
- Cookie de sessão mantém atributos HttpOnly e SameSite=Strict e recebe Secure quando a conexão é HTTPS.
- README contém procedimento para instalar o certificado público da CA no iPhone e habilitar confiança total.

## Testes executados
- Certificado gerado e validado por teste automatizado; CA privada não pode ser carregada sem senha.
- Regeração do certificado para outro IP mantém a mesma CA.
- Teste real de handshake TLS com Uvicorn e validação do certificado usando a CA local: HTTP 200.
- Testes de segurança de login, limite de três sessões, bloqueio após tentativas incorretas e atributos de cookie.
- Suíte completa: **34 passed**.

## Homologação ainda necessária
- Executar `INICIAR_HTTPS.bat` no Windows do usuário.
- Instalar `certificados\\ca.crt` no iPhone e habilitar confiança total.
- Testar login, gravação, anexos, download, exportação e instalação na tela inicial no Safari real.

O acesso HTTPS local está preparado, mas a homologação iPhone não será declarada concluída até o teste físico.
