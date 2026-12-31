# Prioridade 8 — Instalação, migração e operação

**Status: implementada e testada em ambiente automatizado; execução dos BATs no Windows físico ainda pendente.**

## Implementado
- Inicializador verifica FastAPI, Uvicorn, OpenPyXL, ReportLab, python-multipart e cryptography; instala requirements quando algum módulo estiver ausente.
- Script de redefinição de senha verifica as mesmas dependências.
- Script de backup usa caminho configurável por `LIVRO_BACKUP_DIR`, permitindo isolar testes e operação.
- `.gitignore` exclui ambiente virtual, bancos, backups, anexos, certificados e caches do pacote de código.
- Backup completo ZIP e restauração foram exercitados com anexos.
- Migrações 1→5, 3→5 e 4→5 foram cobertas por testes; banco novo é inicializado no esquema 5.
- README atualizado com procedimentos de inicialização, backup, restauração e HTTPS.

## Testes executados
- `python -m pytest -q`: **37 passed**.
- `python -m compileall -q .` sem erros.
- `node --check` do JavaScript da interface sem erros.
- Verificação estática dos arquivos BAT e dependências.

## Limites
- Os arquivos `.bat` foram revisados, mas não executados em uma instalação Windows real nesta sessão.
- Ainda é necessário testar instalação limpa, atualização de um banco real e restauração em Windows antes de declarar homologação final.
