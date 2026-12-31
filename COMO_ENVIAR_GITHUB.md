# Enviar o Livro de Gestão Digital ao GitHub (Windows)

## 1. Criar repositório privado
1. Entre em https://github.com e faça login.
2. Clique em **New repository**.
3. Nome sugerido: `livro-gestao-digital`.
4. Selecione **Private**.
5. Não marque README, .gitignore ou licença (o pacote já contém esses arquivos).
6. Clique em **Create repository**.

## 2. Enviar os arquivos pelo navegador (sem instalar Git)
1. Extraia o ZIP no Windows.
2. Abra o repositório privado recém-criado.
3. Clique em **Add file > Upload files**.
4. Abra a pasta extraída `ioswork` e selecione o conteúdo dela, incluindo as pastas `.github`, `ios`, `livro`, `static`, `tests` e os arquivos da raiz.
5. Arraste os arquivos para a página do GitHub. Se a pasta `.github` não aparecer no seletor, use o GitHub Desktop ou Git para garantir que o workflow também seja enviado.
6. Confirme em **Commit changes**.

## 3. Executar compilação na nuvem
1. No repositório, abra **Actions**.
2. Se aparecer uma tela de confirmação, habilite os workflows.
3. Selecione **Compilar app iOS**.
4. Clique em **Run workflow** e confirme.
5. Abra a execução iniciada e aguarde o resultado.
6. Se terminar com marca verde, abra **Artifacts** e baixe `LivroGestaoIOS-simulador-nao-assinado`.

## 4. O que esse resultado significa
A marca verde confirma que o código Swift compilou para o simulador iOS. O artefato `.app` não é instalável diretamente no iPhone físico. Para gerar IPA e distribuir via TestFlight, será necessário configurar assinatura e perfil de provisionamento Apple, normalmente com Apple Developer Program e App Store Connect.

## Segurança
- Mantenha o repositório **Private**.
- Não envie `dados/`, banco `.db`, backups, `certificados/`, `ca.key`, `servidor.key`, senhas, `.p12` ou `.mobileprovision`.
- Não publique o endereço IP doméstico nem credenciais em arquivos do repositório.
- O workflow atual não precisa de secrets Apple porque compila sem assinatura.

## Próximo retorno
Depois de executar o workflow, envie uma captura da tela do resultado (verde ou vermelho). Se falhar, envie o log da etapa com erro, ocultando qualquer segredo.
