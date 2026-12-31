# Prioridade 7 — Administração de usuários

**Status: implementada e testada em ambiente automatizado.**

## Implementado
- Tela de gerenciamento de usuários visível somente ao Administrador.
- Cadastro de usuários com senha inicial e perfis Administrador, Operador ou Consulta.
- Alteração de nome e perfil.
- Exclusão de usuários e encerramento de suas sessões.
- Proteção contra nomes duplicados sem diferenciar maiúsculas/minúsculas.
- Proteção contra exclusão ou rebaixamento do último Administrador.
- Um Administrador não pode excluir nem rebaixar a própria conta.
- Auditoria de criação, alteração e exclusão de usuários.
- A API retorna somente identificador, nome e perfil; hashes de senha nunca são expostos.

## Testes executados
- `python -m pytest -q`: **36 passed**.
- Testados perfis, permissões, duplicidade, proteção do último Administrador e autoexclusão/rebaixamento.

## Limites
- Redefinição de senha continua sendo feita pelo utilitário local `REDEFINIR_SENHA.bat`; não existe fluxo de recuperação por e-mail.
- Não há cadastro de múltiplas fazendas; esta versão opera uma propriedade.
