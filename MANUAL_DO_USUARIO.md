# Manual do usuário — Livro de Gestão Digital

## 1. Primeira instalação
1. Instale Python 3.10 ou superior no Windows, marcando **Add Python to PATH**.
2. Extraia o ZIP do Livro de Gestão Digital.
3. Execute `INICIAR.bat`.
4. Na primeira abertura, crie o usuário Administrador e uma senha com pelo menos 8 caracteres.
5. Mantenha a janela preta aberta enquanto usa o sistema. A página abre em `http://localhost:8000`.

O inicializador cria o ambiente Python e instala as dependências necessárias. É necessária internet na primeira instalação para baixar os pacotes.

## 2. Navegação pelas 12 páginas
Use os números na barra superior para abrir as páginas. Cada página possui seções com seus próprios registros. Em cada seção:
- **Adicionar:** abre o formulário dentro da própria página.
- **Salvar no livro:** grava os dados no banco local SQLite.
- **Editar:** altera um registro existente.
- **Excluir:** faz exclusão lógica, preservando o histórico de auditoria.
- **Pesquisar:** filtra registros pelo texto.
- **Mês:** filtra seções que possuem campo de data obrigatório.
- **Exportar CSV:** exporta a seção selecionada.
- **Alterações:** mostra usuário, data, ação e dados anteriores/posteriores.
- **Anexos:** permite anexar, baixar e excluir documentos do registro.

Os registros de saúde/reprodução são compartilhados entre as páginas 2 e 10.

## 3. Anexos
São aceitos PDF, JPG/JPEG, PNG e WEBP, até 10 MB por arquivo. O perfil Consulta pode visualizar e baixar, mas não pode enviar nem excluir anexos.

## 4. Usuários e permissões
O Administrador pode abrir **Usuários** na barra superior, criar contas, alterar nome/perfil e excluir contas. Não é permitido excluir ou rebaixar o último Administrador. A redefinição de senha é feita por `REDEFINIR_SENHA.bat` com o servidor parado.

- **Administrador:** acesso completo, inclusive estornos, usuários e anexos.
- **Operador:** cadastra, edita, exclui e gerencia anexos; não administra usuários nem estorna operações restritas.
- **Consulta:** visualiza, pesquisa, exporta e baixa anexos; não altera dados.

O sistema permite até 3 sessões simultâneas, uma sessão ativa por usuário.

## 5. Relatórios
- CSV: exportação da seção atual.
- XLSX: exportação de todas as páginas/seções em abas.
- PDF: relatório integral das 12 páginas e registros.
- Imprimir: impressão da página atualmente aberta.

Os valores calculados exportados são valores no momento da exportação, não fórmulas editáveis.

## 6. Backup e restauração
Execute `backup.bat` para gerar um ZIP com banco e anexos. Para restaurar:
1. Feche o Livro de Gestão Digital.
2. Abra o terminal na pasta do sistema.
3. Execute `.venv\\Scripts\\python backup.py restaurar CAMINHO\\DO\\BACKUP.zip`.
4. Inicie novamente com `INICIAR.bat`.

Antes da restauração, o sistema cria backup do estado atual.

## 7. Acesso pelo iPhone
Use `INICIAR_HTTPS.bat`, informe o IPv4 do computador e siga o procedimento da seção HTTPS do README. O computador e o iPhone precisam estar na mesma rede Wi-Fi. Instale no iPhone somente o certificado público `ca.crt`; nunca envie as chaves privadas.

## 8. Cuidados importantes
- Não apague a pasta `dados`.
- Não apague `certificados` depois de configurar o HTTPS, a menos que queira gerar e instalar uma nova CA.
- Faça backup ZIP antes de atualizar ou restaurar.
- Não exponha a porta 8000 à internet.
- A integração com FazendaDataCore/OCR ainda não está ativa.
