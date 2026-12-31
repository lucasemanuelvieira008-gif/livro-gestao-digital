# Prioridade 2 — Cadastro e funcionamento das 12 páginas

**Status: implementada e testada em ambiente automatizado.**

## Implementado e corrigido
- Revisão do cadastro direto inline e dos campos obrigatórios definidos por seção.
- Teste automatizado de inclusão, leitura, edição e exclusão em todas as seções cadastradas nas 12 páginas.
- Competência dos lançamentos de salários/adiantamentos agora é campo obrigatório e usa seletor de mês na interface.
- Atividade nos adiantamentos agora é obrigatória, alinhada à integração com o caixa e folha.
- Condição de venda agora é obrigatória; ao selecionar venda a prazo, o vencimento passa a ser obrigatório também na interface.
- Registro de venda a prazo, obrigação salarial e adiantamento foram exercitados junto com seus vínculos financeiros.
- Corrigido registro duplicado do Service Worker: agora a interface tenta registrá-lo somente em HTTPS ou localhost.

## Testes executados
- `python -m pytest -q`: **20 passed**.
- O teste CRUD percorre todas as seções das 12 páginas e verifica criação, leitura, edição e exclusão.
- Teste adicional verifica regras de campos condicionais e configuração do Service Worker.

## Limites
- Os testes automatizados exercitam a API e o contrato de interface; não substituem navegação manual em Chrome, Edge ou Safari.
- Ainda faltam homologação visual e operacional no Windows/iPhone, além das prioridades de relatórios, anexos, indicadores e segurança de acesso remoto.
