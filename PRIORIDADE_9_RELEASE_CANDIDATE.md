# Prioridade 9 — Regressão final e pacote de homologação

**Status: FEITA E TESTADA em ambiente automatizado. Produto classificado como Release Candidate 1.0.0, não como produção homologada.**

## Verificações
- Suíte completa: 37/37 aprovados.
- Compilação Python: aprovada.
- Sintaxe JavaScript: aprovada.
- Testes CRUD de todas as seções, cálculos, migrações, permissões, anexos, relatórios, backup/restauração e certificados: aprovados.
- Emulação móvel Chromium (320–430 px): aprovada sem overflow horizontal.
- TLS local com CA confiável no ambiente de teste: handshake e resposta HTTP 200.
- Interface de gerenciamento de usuários exercitada no navegador com dados simulados.
- Pacote extraído em diretório limpo: suíte 37/37 aprovada; banco novo inicializado no esquema 5.
- Pacote não inclui banco de dados, anexos, backups, certificados privados ou ambiente virtual.

## Pendências para versão final
1. Executar os BATs no Windows real.
2. Atualizar uma cópia da instalação anterior do usuário e validar os dados migrados.
3. Instalar a CA no iPhone e testar Safari real, download e Tela de Início.
4. Fazer backup e restauração de teste no Windows.
5. Corrigir e repetir qualquer falha encontrada.

A versão final de produção somente será declarada após aprovação do checklist físico.
