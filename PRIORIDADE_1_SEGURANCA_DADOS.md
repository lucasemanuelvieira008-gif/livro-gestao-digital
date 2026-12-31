# Prioridade 1 — Proteção e recuperação dos dados

**Status: implementada e testada em ambiente automatizado.**

## Implementado
- Validação de integridade SQLite antes de aceitar um arquivo como backup/restauração.
- Validação da versão do esquema e de tabelas essenciais para restauração de banco atual (versão 5).
- Cópia por arquivo temporário e substituição atômica, reduzindo o risco de deixar um backup/destino parcialmente escrito.
- Restauração recusa arquivos vazios, corrompidos, incompatíveis ou sem usuário.
- Antes de restaurar, cria backup completo do banco atualmente configurado e dos anexos (ZIP).
- Nomes de backup não colidem quando mais de um backup é criado no mesmo segundo.
- Compatibilidade preservada com cópias de bancos legados versões 1 e 3 usadas pelo processo de migração.
- Testes de recusa de arquivo corrompido, preservação do banco de destino e restauração com backup preventivo.

## Testes executados
- `python -m pytest -q`: **18 passed**.
- A suíte cobre os testes anteriores e dois novos testes de proteção/restauração.

## Limites
- Testes executados no ambiente Linux/Python desta execução; ainda não equivalem a homologação no Windows.
- A restauração deve ser feita com o servidor parado, conforme instrução operacional.
- Esta prioridade não representa auditoria integral de segurança da aplicação nem habilita acesso seguro pela internet/iPhone.
