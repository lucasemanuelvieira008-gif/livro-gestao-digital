# Prioridade 10 — Biblioteca de indicadores gerenciais

## Implementação
- Biblioteca predefinida por grupo: Produção leiteira, Agricultura, Financeiro, Comercial, Rebanho e saúde, Pessoas, Manutenção e Estoque.
- Cada indicador expõe unidade, direção desejável (maior/menor/informativo), origem dos dados e descrição da fórmula.
- A página 12 apresenta cartões agrupados, resumo de quantidade, estado de cálculo, meta, diferença e avaliação da meta.
- Metas podem ser configuradas usando o formulário existente da seção `ind.manual`, para o mês selecionado.
- Indicadores sem dados suficientes permanecem identificados como indisponíveis/incompletos; não são preenchidos com estimativas.

## Limitações mantidas explicitamente
- Produtividade agrícola ainda não é calculada automaticamente: os registros `agro.produtividade` não possuem data de referência para associação mensal.
- Taxa de prenhez não é calculada: não há diagnóstico de gestação e denominador estruturado de fêmeas aptas.
- Mortalidade não é calculada: os eventos não possuem classificação estruturada de morte.
- Horas extras não são calculadas: falta campo estruturado de horas extras.
- Indicadores cujo resultado depende de registros ainda não preenchidos aparecem como aguardando dados.

## Testes
- 44 testes automatizados aprovados.
- Teste da biblioteca sem dados operacionais.
- Teste de meta para indicador com direção `maior`.
- Teste de metadados (unidade, direção, origem, fórmula e avaliação).
- Compilação Python aprovada.
- `node --check` do JavaScript da interface aprovado.

## Segurança de dados
Esta entrega é um pacote de código, sem banco de dados operacional. Preserve a instalação e o banco atuais; valide a atualização em cópia com backup antes de substituir arquivos em uso.
