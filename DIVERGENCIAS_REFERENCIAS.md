# Divergências e informações ausentes
Situação: **aguardando aprovação**. Nenhuma estrutura foi alterada.

## A. Divergências
| ID | Divergência | Decisão proposta |
|---|---|---|
| D01 | Pág. 2: a imagem traz destino do leite e 6 quadros; o XLSX tem descarte, média/vaca e total aproveitável | Seguir a imagem e acrescentar os campos do XLSX |
| D02 | Pág. 3: PDF tem 3 tabelas; XLSX tem registro unificado e produtividade/receita | Seguir o PDF e acrescentar etapa e o quadro de produtividade |
| D03 | Pág. 4: tabelas separadas (Verde, XLSX) ou tabela única com Tipo (outra imagem); "Saldo do dia", "do período" e "final" | Tela e impressão separadas, como Verde; incluir observações; chamar de "Saldo final" |
| D04 | Pág. 5: imagem começa por receber; PDF e XLSX por pagar, com menos campos | Seguir a imagem; manter categoria, origem e pendências e acordos |
| D05 | Pág. 5: no PDF, as seções 2 e 3 estão sobrepostas | Não reproduzir o defeito |
| D06 | Pág. 6: imagem tem 6 quadros; PDF e XLSX têm 4 | Seguir a imagem e manter providência, responsável e jornada/escala |
| D07 | Págs. 7–10: XLSX tem mais colunas e tabelas que os PDFs | Unir os campos; os extras aparecem na tela e na exportação |
| D08 | Págs. 11 e 12: três imagens diferentes entre si, mais o XLSX | "Resumos" como base; comparativo do XLSX; plano de ação de "Indicadores e Finanças" |
| D09 | Pág. 11 ("Resumos"): "Investimentos" está nas despesas e também em quadro próprio | Mostrar a linha, sem somá-la às despesas operacionais |
| D10 | Pág. 6 (XLSX): líquido = salário **+ adiantamentos** − descontos | **Erro.** Usar salário + adicionais − descontos − adiantamentos, sem repetir o adiantamento em "descontos" |
| D11 | Pág. 11 (XLSX): entradas de caixa = receitas, mesmo não recebidas | Receitas e despesas pela data da venda ou compra; fluxo de caixa pela data do dinheiro |
| D12 | Pág. 5: situação Parcial (XLSX) sem campo para o valor pago | Registrar baixas com data e valor |
| D13 | Pág. 7 (XLSX): contagem em branco gera diferença como se fosse zero | Calcular só após informar a contagem |
| D14 | Cadastro de máquinas é pedido, mas não há campos nas fontes | Aprovar campos mínimos: nome e tipo/identificação |
| D15 | Imagens têm erros de numeração (dia 5 repetido e 6 ausente na pág. 2; linhas nas págs. 5 e 6), "Ano" duplicado na pág. 12 Verde e texto "instalaines" | Corrigir no software |
| D16 | PDFs têm visual simples; imagens têm ilustrações | Usar o visual ilustrado nas 12 páginas |
| D17 | Quadro de saúde da pág. 2 repete os eventos da pág. 10 | Um único registro, visível nas duas |

## B. Informações ausentes
- PDFs das páginas 1, 2, 4, 11 e 12; qualquer imagem da página 1.
- Imagens ilustradas das páginas 3 e 7–10.
- Arquivos originais das ilustrações, ícones e fontes. Proposta: redesenhar em estilo semelhante.
- Regra de custo por litro e por atividade. Proposta: marcar cada despesa com uma atividade (**campo novo, requer aprovação**) e dividir o custo do leite pelos litros produzidos.
- Fórmulas de taxa de mastite, taxa de prenhez, inadimplência, concentração de clientes e % de alimento produzido. Até definição, preenchimento manual.
- Fonte para satisfação da equipe, tarefas concluídas e treinamentos: preenchimento manual.
- Significado de "total do rebanho": lactação + secas, ou também novilhas e bezerros?
- Peso da saca e conversão entre kg, saca e tonelada.
- Número de fazendas e de usuários.

## C. Regras de cálculo propostas
| Cálculo | Origem |
|---|---|
| Total diário de leite | manhã + tarde |
| Média diária | produção do mês ÷ dias com registro (zero conta) |
| Média por vaca | litros ÷ soma das vacas em lactação de cada dia |
| Receita bruta do leite | soma das vendas de leite do mês |
| Preço médio | receita do leite ÷ litros faturados |
| Saldo do caixa | anterior + entradas − saídas |
| Saldo de estoque | entradas − saídas |
| Diferença de inventário | contagem − saldo |
| Resultado operacional | receitas − despesas operacionais |
| Resultado final | operacional − investimentos |

Se venda + consumo + outros + descarte for diferente da produção do dia, o sistema avisa, sem bloquear o registro.
