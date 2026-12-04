# Roteiro de coleta — auditoria de aplicação web

A coleta é feita no navegador do usuário, com a aplicação **autenticada**, usando as
ferramentas do Claude-in-Chrome. Toda a coleta é **não-invasiva**: leitura de cabeçalhos,
armazenamento, rede, DOM e acessibilidade — nunca envio de payloads de ataque.

## Ordem de operações

1. **Confirmar acesso ao navegador.** `list_connected_browsers` → deve haver um browser local
   conectado. Se não houver, peça ao usuário para instalar/conectar a extensão do Chrome.
2. **Abrir a aplicação.** `tabs_context_mcp{createIfEmpty:true}` para obter um tabId, depois
   `navigate` para a URL. Tire um `screenshot` e confirme que está logado (nome do usuário,
   dados carregados). Se cair na tela de login, peça ao usuário para autenticar — não tente
   inserir credenciais.
3. **Rodar as sondas** de `scripts/coletor.js`, um bloco por vez, via `javascript_tool`:
   - Sonda 1 — inventário do cliente (stack, storage, DOM, acessibilidade, hosts de recurso).
   - Sonda 2 — cabeçalhos de segurança do mesmo domínio (front-end).
   - Sonda 3 — confirmação de rotas fantasma (para não reportar `.env`/`.git` como expostos
     quando são só o fallback da SPA).
   - Sonda 4 — estrutura e ciclo de vida do JWT (sem exfiltrar o token).
4. **Rede.** Chame `read_network_requests` (talvez seja preciso navegar/recarregar uma vez,
   pois a captura começa na primeira chamada). Registre: host(s) de API consumidos, uso de
   HTTP vs HTTPS, chamadas a terceiros, e se algum token aparece em query string de URL.
5. **Console.** `read_console_messages{pattern:".*"}` — registre erros e avisos da aplicação
   (ignore mensagens de extensões do navegador).
6. **Evidência visual.** Tire screenshots das telas principais (painel, um formulário, um
   estado de erro/vazio) para ilustrar os achados de usabilidade. Use `zoom` para detalhar a
   barra de navegação e áreas de baixo contraste.
7. **Fechar a aba** criada ao terminar (`tabs_close_mcp`).

## O que cada sinal costuma indicar

| Sinal observado | Achado provável |
|---|---|
| Token/JWT em localStorage; `document.cookie` vazio | WSEC-001, WPRIV-001 (token exposto a XSS) |
| Sem `content-security-policy` nos headers | WSEC-002 |
| Sem `x-frame-options` e sem CSP frame-ancestors | WSEC-003 |
| Faltam `x-content-type-options` / `referrer-policy` / `permissions-policy` | WSEC-004/005/006 |
| HSTS sem `includeSubDomains; preload` | WSEC-007 |
| Host de API com `test`/`homolog`/`staging` no nome | WSEC-008 (mistura de ambientes) |
| Só content-type/length legíveis na API (CORS) | WSEC-009/010 (validar no servidor) |
| `viewport` com `user-scalable=0` / `maximum-scale=1` | WUX-001 (zoom bloqueado) |
| 0 headings / 0 landmarks | WQUA-001, WUX-004 |
| Botões só com ícone sem aria-label | WUX-002 |
| Texto cinza claro sobre fundo claro/escuro | WUX-003 (medir contraste) |
| Fontes/scripts de terceiro (Google Fonts, CDNs) | WPRIV-003, WPERF-003 |

## Cuidados para não gerar falso positivo

- **Rotas fantasma.** Em SPA, qualquer caminho desconhecido volta 200 com o `index.html`. Antes
  de reportar "`.env` exposto" ou "sem 404", confirme com a Sonda 3 que o conteúdo difere do
  fallback. Reportar `.env` exposto quando é só o fallback destrói a credibilidade do laudo.
- **Cabeçalhos da API.** O que você **não** consegue ler da API por CORS **não** é ausência de
  cabeçalho — é falta de visibilidade. Marque como "requer validação no servidor", não como falha.
- **Ruído de extensão.** Requisições `chrome-extension://…` e logs de extensão não são da
  aplicação. Ignore-os.
- **Um perfil, uma tela.** A coleta padrão cobre a sessão de um usuário. Diga isso nas limitações;
  outros papéis e telas podem ter achados diferentes.

## O que a coleta não vê (vai para o playbook de teste ativo)

Autorização no servidor (BOLA/IDOR, BFLA), injeção (SQL/XSS armazenado), força bruta e rate
limiting, adulteração de JWT, lógica de negócio. Esses itens entram como "requer validação" nos
relatórios e são detalhados em `references/playbook-teste-ativo.md`, para execução em
homologação com autorização formal.
