---
name: auditoria-web
description: "Auditoria técnica de uma aplicação web (site/SPA/portal) em execução, cobrindo segurança, privacidade/LGPD, qualidade e boas práticas de software, usabilidade e acessibilidade (WCAG) e performance (Core Web Vitals), com geração de relatórios .docx no visual movimento.ai contendo achados, evidências, severidade e recomendações de correção. Use SEMPRE que o usuário pedir para analisar, testar, auditar, avaliar ou revisar um site, uma aplicação web, um portal, um sistema web, uma URL ou um front-end — inclusive quando a aplicação está logada no navegador dele — ou pedir 'testar segurança do site', 'checar acessibilidade', 'avaliar performance do portal', 'due diligence da aplicação web', 'homologação do sistema web', 'relatório de vulnerabilidades web'. A coleta é NÃO-INVASIVA (observacional) por padrão; teste ativo/pentest só em homologação com autorização formal, seguindo o playbook incluído. Dispare também para reverificação de uma aplicação já auditada."
---

# Auditoria de aplicação web — segurança, privacidade, qualidade, UX e performance

Esta skill produz o pacote de documentos que um contratante envia ao fornecedor de uma aplicação
web para exigir correções antes do aceite. A entrega são sete arquivos `.docx` no visual
movimento.ai: um sumário executivo, cinco relatórios técnicos (um por área) e um plano de correção
consolidado.

A coleta acontece no **navegador do próprio usuário**, com a aplicação **autenticada**, usando as
ferramentas do Claude-in-Chrome. Isso permite avaliar a aplicação como ela realmente se comporta em
produção — cabeçalhos, tokens, rede, DOM, acessibilidade — sem precisar de credenciais nem de
acesso ao servidor.

## Postura de teste — leia antes de tudo

**O padrão é não-invasivo (observacional).** A skill lê cabeçalhos HTTP, armazenamento do
navegador, requisições de rede, console, estrutura do documento, acessibilidade e sinais de
performance. Ela **não** envia payloads de ataque, não tenta injeção, não faz força bruta e não
tenta contornar autorização. Isso é seguro para rodar contra produção.

**Teste ativo/pentest é uma etapa separada e condicionada.** Injeção, BOLA/IDOR, adulteração de
JWT, força bruta e afins podem corromper dados e afetar outros usuários. Só devem rodar em
**ambiente de homologação**, com **autorização formal por escrito**, seguindo o
`references/playbook-teste-ativo.md`. Se o usuário pedir "pentest completo" numa produção logada,
explique o risco, entregue a avaliação não-invasiva completa e proponha o teste ativo em
homologação — não dispare exploração contra produção.

## Fluxo de trabalho

```
1. Confirmar contexto  →  2. Confirmar navegador/sessão  →  3. Coletar (não-invasivo)
        ↓
4. Curar os achados com evidência  →  5. Gerar os .docx  →  6. Verificar  →  7. Entregar
```

### 1. Confirmar o contexto

Pergunte, em uma rodada: nome da aplicação, do fornecedor e do contratante; se a aplicação trata
dados pessoais sensíveis (saúde, financeiro, dados de crianças); se há política de privacidade,
termo com o fornecedor ou documentação de arquitetura; e o objetivo (bloquear aceite, negociar
correções, melhoria contínua). Campos ausentes viram "—" e os achados dependentes ficam como
"requer validação".

### 2. Confirmar navegador e sessão

- `list_connected_browsers` (carregue as ferramentas do Claude-in-Chrome via ToolSearch se
  estiverem diferidas). Sem browser conectado, peça ao usuário para conectar a extensão.
- `tabs_context_mcp{createIfEmpty:true}` → `navigate` para a URL → `screenshot`. Confirme que está
  **logado**. Se cair no login, peça ao usuário para autenticar — nunca insira credenciais você mesmo.

### 3. Coletar (não-invasivo)

Siga `references/roteiro-coleta.md`. Em resumo: rode as quatro sondas de `scripts/coletor.js` via
`javascript_tool`, leia `read_network_requests` e `read_console_messages`, e capture screenshots
das telas principais. Anote com atenção:

- **Armazenamento de token** (localStorage vs cookie HttpOnly) e estrutura/vida do JWT.
- **Cabeçalhos de segurança** do front-end (CSP, X-Frame-Options, X-Content-Type-Options,
  Referrer-Policy, Permissions-Policy, HSTS).
- **Host(s) de API** e se o nome indica ambiente de teste/homologação em produção.
- **Terceiros** contatados (fontes, CDNs, analytics).
- **Acessibilidade**: headings, landmarks, zoom (viewport), rótulos, contraste.

Dois cuidados que separam um laudo sério de um amador estão no roteiro: **não reportar rotas
fantasma** (SPA devolve 200 para tudo — `.env`/`.git` costumam ser só o fallback) e **não
confundir falta de visibilidade CORS com ausência de cabeçalho** na API.

### 4. Curar os achados

Monte o `findings.json` a partir das evidências. Cada achado referencia um ID do catálogo em
`scripts/catalogo_web.py` e traz:

```json
{"id":"WSEC-002","area":"seguranca","severidade":"alta",
 "confianca":"confirmado|indicio|requer_validacao",
 "evidencias":["…"],"total_evidencias":1,"nota":"…"}
```

- **Só reporte o que você observou.** Sem evidência direta, use `requer_validacao` com uma nota
  dizendo o que precisa ser confirmado (no servidor, no código ou por teste ativo).
- **Calibre a severidade ao contexto.** WSEC-001 (token em localStorage) é alto em qualquer app,
  mas o conjunto com a ausência de CSP eleva o risco. WPRIV-012-equivalentes sobem se o app trata
  dado sensível.
- **Enriqueça a evidência** com o valor concreto observado (o header exato, a chave do localStorage,
  a claim do JWT, a meta viewport).
- Também monte o `inventario.json` com `identificacao` (URL, stack, hospedagem, API) e
  `cabecalhos_seguranca` (dict `nome → {presente, valor}`) — o relatório desenha a tabela de
  cabeçalhos com os ausentes destacados.

### 5. Gerar os relatórios

```bash
cd scripts && python3 build_reports_web.py \
    --findings <dir>/findings.json --inventario <dir>/inventario.json \
    --out <dir_saida> --app "Nome" --fornecedor "Fornecedor" --cliente "Contratante"
```

Saem sete `.docx` no visual movimento.ai (barra preta com logo, caixa de título verde, tabelas de
cabeçalho preto, callouts verde-claros):

| Arquivo | Área |
|---|---|
| `00_Sumario_Executivo.docx` | Veredito, índice de risco, top riscos, exposição LGPD, próximos passos |
| `01_Relatorio_Seguranca.docx` | Cabeçalhos, tokens, CORS, sessão, dependências |
| `02_Relatorio_Privacidade.docx` | Dados no cliente, terceiros, consentimento, direitos do titular (LGPD) |
| `03_Relatorio_Qualidade_e_Boas_Praticas.docx` | Semântica, config, versionamento, testes |
| `04_Relatorio_Usabilidade_Acessibilidade.docx` | WCAG: zoom, foco, rótulos, contraste, estrutura |
| `05_Relatorio_Performance.docx` | Core Web Vitals, bundle, terceiros no caminho crítico |
| `06_Plano_de_Correcao.docx` | Tabela consolidada para o fornecedor preencher |

Cada achado traz severidade, área, confiança, prazo sugerido, referências (OWASP ASVS/WSTG/Top 10,
WCAG 2.2, Core Web Vitals, LGPD, ISO), o que foi observado, evidências, por que importa, como
corrigir (passo a passo) e uma linha para a resposta do fornecedor. O veredito do sumário é
derivado automaticamente das severidades.

### 6. Verificar

Renderize e leia algumas páginas antes de entregar:

```bash
cd <dir_saida> && soffice --headless --convert-to pdf 00_Sumario_Executivo.docx >/dev/null 2>&1
pdftoppm -jpeg -r 82 -f 1 -l 3 00_Sumario_Executivo.pdf pag
```

Confira: capa com URL e stack corretos, veredito coerente com os números, tabela de cabeçalhos com
os ausentes destacados, nenhum texto cortado.

### 7. Entregar

Apresente os sete `.docx`. No texto, dê o essencial: veredito, contagem por severidade e os três
achados para abrir a conversa com o fornecedor. Ofereça, quando fizer sentido, executar o
`playbook-teste-ativo.md` em homologação e agendar a reverificação.

## Áreas e catálogo

`scripts/catalogo_web.py` reúne as regras (segurança, privacidade, qualidade, usabilidade/
acessibilidade, performance), cada uma com severidade, descrição, impacto, recomendação passo a
passo e mapeamento normativo. É a fonte única da verdade — edite ali para mudar o texto de qualquer
achado, ou acrescente regras seguindo a função `R(...)`.

## Princípios

**Evidência ou silêncio.** Todo achado aponta para algo verificável (o header exato, a chave, a
claim). Sem isso, é `requer_validacao` com nota — nunca uma afirmação inflada.

**Não-invasivo tem teto, e tudo bem.** A análise do navegador não vê a autorização do servidor nem
a resistência a injeção. Isso não é fraqueza do laudo desde que esteja **declarado** nas limitações
e encaminhado ao playbook de teste ativo. Prometer conclusões de pentest a partir de observação
passiva é o erro a evitar.

**Separar defeito de ausência de controle.** "Token legível em localStorage" é um defeito
observado. "CORS da API a validar no servidor" é falta de visibilidade, não uma falha — trate cada
um com a linguagem e a severidade certas.

**A recomendação tem que ser executável.** Cada correção do catálogo é concreta: o header exato, a
diretiva de CSP, a mudança na meta viewport, a flag de cookie. "Melhore a segurança" não é
recomendação.

## Arquivos da skill

- `scripts/catalogo_web.py` — as regras: severidade, descrição, impacto, recomendação e mapeamento
  OWASP/WCAG/CWV/LGPD/ISO.
- `scripts/coletor.js` — sondas de coleta não-invasiva para rodar no navegador via `javascript_tool`.
- `scripts/build_reports_web.py` — gera os sete `.docx` no visual movimento.ai a partir do `findings.json`.
- `references/roteiro-coleta.md` — passo a passo da coleta no Chrome e como evitar falso positivo.
- `references/playbook-teste-ativo.md` — testes de pentest para homologação, com autorização formal.
- `assets/logo-icon.png` — ícone da marca movimento.ai usado na capa e no rodapé.
