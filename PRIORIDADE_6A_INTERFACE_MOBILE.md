# Prioridade 6A — Interface responsiva para celular

**Status: implementada e testada em navegador Chromium com emulação móvel.**

## Implementado
- Registros em tabelas passam a cartões de leitura no celular, com rótulos por campo.
- Formulários ficam em coluna única em telas estreitas.
- Ações dos registros quebram linha e mantêm alvos de toque maiores.
- Diálogos e histórico permitem rolagem em telas pequenas.
- Tabelas de comparação e vencimentos preservam rolagem horizontal quando necessário.

## Testes executados
- Emulação móvel Chromium em larguras de 320, 375, 390 e 430 px.
- Em todas as larguras, `document.documentElement.scrollWidth` foi igual à largura da viewport; não foi detectado transbordamento horizontal da página.
- Conferência visual em 390 px: registro exibido como cartão, com campos e ações legíveis.
- `python -m pytest -q`: **32 passed**.
- Sintaxe JavaScript validada com `node --check`.

## Limites
- Emulação Chromium não equivale a teste em iPhone físico nem ao Safari real.
- Acesso HTTPS confiável e instalação PWA no iPhone continuam pendentes. O modo de rede HTTP é apenas para teste em Wi-Fi privado.
