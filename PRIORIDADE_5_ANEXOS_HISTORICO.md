# Prioridade 5 — Anexos e histórico de alterações

**Status: implementada e testada em ambiente automatizado.**

## Implementado
- Upload de anexos PDF, JPG/JPEG, PNG e WEBP, com limite de 10 MB por arquivo.
- Validação de extensão, assinatura básica do conteúdo, tamanho e registro de destino.
- Nome físico aleatório e separado do nome original; não usa o nome enviado pelo usuário como caminho.
- Consulta, download e exclusão de anexos.
- Perfis Consulta podem visualizar/baixar, mas não enviar nem excluir; Administrador e Operador podem gerenciar.
- Histórico visual por registro, com data, usuário, ação e valores anteriores/posteriores.
- Ações de anexar/remover também são registradas na auditoria.
- Banco atualizado para esquema 5, com migração de versões 1, 3 e 4.
- Backup completo agora é ZIP com banco e anexos; restauração valida o banco e faz backup preventivo do estado atual.

## Testes executados
- `python -m pytest -q`: **31 passed**.
- Cobertura de upload, download, exclusão, auditoria, perfil Consulta, recusa de extensão/conteúdo, limite de tamanho, migração 4→5 e backup/restauração de anexos.

## Limites
- Limite de 10 MB é por arquivo; ainda não há cota total por fazenda/usuário.
- Tipos aceitos são deliberadamente restritos; arquivos Office e vídeos não são aceitos como anexos.
- Os testes foram automatizados no ambiente de desenvolvimento, não em homologação Windows.
