# Playbook de teste ativo (para homologação, com autorização formal)

Este playbook cobre o que a análise não-invasiva **não** consegue verificar: o comportamento do
servidor sob entradas adversariais. Ele existe para ser executado por uma pessoa habilitada, **em
ambiente de homologação**, com **autorização formal por escrito** do responsável pelo sistema.

> **Regra de ouro.** Não execute estes testes contra produção com dados reais. Injeção, força
> bruta e adulteração de autorização podem corromper dados, disparar ações irreversíveis e afetar
> outros usuários. O ambiente de teste deve espelhar produção, mas com dados sintéticos.

Pré-requisitos: escopo e janela acordados por escrito; ambiente de homologação isolado; contas de
teste de papéis diferentes (ex.: dois usuários comuns de organizações distintas e um administrador);
proxy interceptador (Burp Suite/OWASP ZAP); e um plano de rollback/backup do ambiente.

Registre, para cada teste: requisição enviada, resposta recebida, resultado esperado, resultado
observado e conclusão (passou/falhou). Ao encontrar falha, **pare naquele vetor** e documente —
não escale a exploração.

## 1. Controle de acesso (o de maior impacto)

Mapeia diretamente WSEC-011. É a categoria nº 1 do OWASP Top 10 e a mais provável em sistemas de
gestão multiusuário.

- **BOLA / IDOR (acesso a objeto de outro usuário).** Autentique como Usuário A e capture uma
  requisição que acessa um recurso por identificador (ex.: `GET /api/v1/service-reqs/{id}`).
  Repita com o token do Usuário B, trocando o `{id}` para um recurso do Usuário A. Esperado: 403/404.
  Falha: retorna o recurso de A.
- **Isolamento entre organizações (multi-tenant).** Confirme que um usuário de uma organização não
  lê nem altera dados de outra, mesmo conhecendo os identificadores.
- **BFLA (função além do papel).** Como usuário comum, tente endpoints administrativos observados
  no front-end (criação/edição/remoção, gestão de equipes, configurações). Esperado: 403.
- **Endpoint sem token.** Refaça as chamadas autenticadas removendo o cabeçalho `Authorization`.
  Esperado: 401 em tudo que expõe dado. Falha: qualquer dado retornado.
- **Parâmetros de massa / mass assignment.** Em criação/edição, envie campos extras (ex.:
  `role`, `owner_id`, `organization_id`) e verifique se o servidor os aceita indevidamente.

## 2. Manipulação de sessão e JWT

Mapeia WSEC-013 e complementa WSEC-001.

- **Adulteração de claims.** Altere o payload do JWT (ex.: outro `user`, um papel elevado) e reenvie.
  Esperado: rejeição por assinatura inválida.
- **`alg: none` / troca de algoritmo.** Tente um token com `alg` "none" e, se a chave pública for
  conhecível, a troca de RS→HS. Esperado: rejeição.
- **Reuso pós-logout.** Faça logout e reenvie o token anterior. Esperado: token revogado no servidor.
- **Reuso de refresh token.** Use o mesmo refresh token duas vezes. Esperado: detecção de reuso e
  invalidação da família de tokens.
- **Expiração.** Confirme que um token expirado é recusado (o access observado dura ~8 h — avaliar
  se é adequado).

## 3. Validação de entrada e injeção

Mapeia WSEC-012. Cobrir os campos de formulário, os parâmetros de busca e os filtros do sistema
de chamados.

- **Injeção SQL/NoSQL.** Em campos e filtros, use cargas benignas de teste (aspa simples, `OR 1=1`
  em ambiente de teste, operadores NoSQL) e observe erros de banco, mudança no volume de resultados
  ou tempo de resposta anômalo. Prefira detecção, não exploração.
- **XSS armazenado.** Em campos persistidos (título/descrição de chamado, comentários), grave uma
  marca inerte (ex.: `<b>teste</b>` e depois um vetor de prova) e verifique se ela é renderizada
  como HTML ao ser relida por outro usuário. Como o front-end é React, o risco mora em HTML vindo da
  API e em `dangerouslySetInnerHTML`.
- **XSS refletido.** Teste parâmetros que voltam na tela (busca, mensagens de erro).
- **Upload de arquivo** (se houver anexos em chamados): tipo/conteúdo/duplo-extensão, e onde o
  arquivo é servido (Content-Type, Content-Disposition, execução).
- **Injeção em cabeçalhos/e-mail** nos fluxos que geram notificação.

## 4. Autenticação e recuperação de conta

- **Rate limiting** em login e em recuperação de senha (força bruta e enumeração de usuários).
- **Mensagens de erro** que revelem existência de conta.
- **Política de senha** e bloqueio após tentativas.
- **Fluxo de reset**: token de uso único, expiração curta, invalidação após uso.

## 5. CORS e cabeçalhos no servidor

Fecha WSEC-009 e WSEC-010, que a análise no navegador não conseguiu determinar.

- Requisição direta (fora do navegador) para inspecionar os cabeçalhos reais da API: HSTS,
  `X-Content-Type-Options`, `Cache-Control: no-store` em respostas com dados pessoais.
- Enviar `Origin` de um domínio não autorizado e verificar se a API reflete
  `Access-Control-Allow-Origin` com `Allow-Credentials: true` (config perigosa).

## 6. Configuração e exposição

- Procurar documentação de API aberta (Swagger/OpenAPI), endpoints de depuração, `/actuator`,
  páginas de erro com stack trace, e diretórios listáveis no host da API.
- Confirmar a topologia de ambientes (relacionado a WSEC-008): para onde o `test.api…` aponta e
  qual base de dados usa.

---

### Relatório do teste ativo

Ao final, consolide os resultados e **atualize o `findings.json`**: os itens marcados como "requer
validação" passam a "confirmado" (com a evidência do teste) ou são encerrados. Regerar os
relatórios reflete o novo estado. Vetores explorados com sucesso viram achados de severidade alta
ou crítica, com a requisição/resposta como evidência (sanitizada de dados reais).
