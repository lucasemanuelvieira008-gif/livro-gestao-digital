# Relatório de migração (ensaio com dados sintéticos)
Banco criado pelo código da etapa 1 e migrado para a versão 3. Nenhum banco da fazenda foi migrado.

- Integridade: ok
- Registros convertidos: 48 em 48 seções (inclui 1 excluído logicamente)
- Linhas preservadas e conferidas sem alteração: {'usuario': 1, 'sessao': 1, 'auditoria': 49, 'sync_historico': 0, 'registro': 48}
- Login com a senha anterior após migrar: funcionou

## Como migrar
1. Pare o servidor. 2. `python -m livro.migrar`. 3. Guarde o relatório exibido e o arquivo `*-antes-migracao-*.db`.

A migração roda em uma transação e confere cada campo, identificador e metadado; qualquer diferença desfaz tudo.
A tabela antiga permanece como `registro_legado`.

## Recuperação
Com o servidor parado, `python backup.py restaurar ARQUIVO-antes-migracao.db`; depois use o código da etapa 1 ou migre de novo.
Lançamentos feitos após a migração não estão nesse backup.

## Limite
Cada setor tem sua tabela, mas nomes (funcionário, comprador, insumo) continuam como texto, sem chave estrangeira.
