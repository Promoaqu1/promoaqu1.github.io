# Max Promoção: site de ofertas que se atualiza sozinho

O que este projeto faz, em uma frase: a cada 3 horas, um robô busca produtos na Lomadee, gera seus links de afiliado, atualiza o site e posta as melhores ofertas no seu canal do Telegram.

Tudo roda de graça no GitHub. O único custo é o domínio (se você quiser um endereço próprio).

## Antes de tudo: o que isso NÃO faz

- Só traz produtos das marcas da **Lomadee**. Mercado Livre e Amazon não estão aí (use os links deles à parte).
- Nada garante vendas. O site só vira dinheiro se tiver visitantes (TikTok, Telegram, Google).
- Veja a pasta de exemplo com `python -m robo.run --exemplo` para ver o visual antes de qualquer configuração.

## Passo a passo (primeira vez)

### 1. Conta e repositório no GitHub
1. Crie uma conta grátis em github.com.
2. Clique em **New repository**. Dê um nome (ex.: `promoaqui`) e marque **Public** (necessário para o site grátis).
3. Em **Add file > Upload files**, envie todos os arquivos desta pasta (arraste tudo para a janela).
4. **Atenção à pasta `.github`:** ela fica escondida em alguns computadores. Se ela não subiu, vá em **Add file > Create new file**, digite `.github/workflows/atualizar.yml` no nome e cole o conteúdo do arquivo `automacao/atualizar.yml`.

### 2. Guardar as chaves com segurança
Em **Settings > Secrets and variables > Actions > New repository secret**, crie:

| Nome | Valor |
|---|---|
| `LOMADEE_API_KEY` | a chave nova da Lomadee (`lmd_...`) |
| `TELEGRAM_BOT_TOKEN` | o token do bot (passo 4) |
| `TELEGRAM_CHAT_ID` | `@nome_do_seu_canal` |

Nunca coloque chaves dentro dos arquivos nem cole em conversas.

### 3. Ligar o site
**Settings > Pages**: em *Branch* escolha `main` e a pasta `/docs`. Salve. O endereço aparece ali em alguns minutos.

### 4. Telegram (opcional, mas recomendado)
1. No Telegram, converse com o **@BotFather**, envie `/newbot` e siga as instruções. Ele entrega o **token**.
2. Crie um **canal público**. Em Administradores, adicione o bot com permissão de postar.
3. Use `@nome_do_canal` como `TELEGRAM_CHAT_ID`.

### 5. Primeira execução
Aba **Actions > Atualizar ofertas > Run workflow**. Se aparecer um erro vermelho, abra a execução e leia a mensagem: o robô explica o que faltou (chave errada, permissão, etc.).

### 6. Ajustes (arquivo `config.json`)
- `site_nome`, `site_url`, `dominio_proprio`: nome e endereço do site.
- `termos_de_busca`: o que o robô procura. Troque pelos assuntos do seu público.
- `selecao`: quantos produtos, desconto mínimo, etc.
- `telegram`: quantas ofertas por rodada e desconto mínimo para postar.
- `telegram_link_canal` e `tiktok_link`: aparecem no topo do site.

### 7. Domínio próprio (opcional)
Compre em registro.br, coloque o endereço em `dominio_proprio` e siga as instruções do GitHub em Settings > Pages > Custom domain.

## Regras que o site já segue
- Aviso de **publicidade** no topo, no rodapé e na página "Como funciona" (os programas de afiliados exigem).
- Links com `rel="sponsored"`.
- Descontos acima de 80% são escondidos (costumam ser "preço de lista" inflado).
- Se a Lomadee falhar ou a chave estiver errada, o site **não é alterado**.

## Testar sem a Lomadee
- `python -m robo.run --exemplo --saida /tmp/previa`: gera o site com dados fictícios.
- `python tests/teste_api_simulada.py`: roda o robô contra uma "Lomadee de mentira" local.

## Limites da API da Lomadee que o robô respeita
- Busca de produtos: 10 chamadas por minuto.
- Geral: 60 chamadas por minuto.
