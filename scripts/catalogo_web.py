# -*- coding: utf-8 -*-
"""
Catálogo de verificações da auditoria de aplicação web.

Fonte única da verdade para: título, severidade, descrição, impacto,
recomendação e referências normativas (OWASP ASVS/WSTG/Top 10, WCAG 2.2,
Core Web Vitals, LGPD, ISO/IEC 27001/27701).

O coletor (roteiro-coleta.md + coletor.js) reúne as evidências no navegador
logado; o analista instancia os achados referenciando o ID da regra e o
gerador de relatórios (build_reports_web.py) monta o texto a partir daqui.
"""

AREAS = {
    "seguranca": "Segurança",
    "privacidade": "Privacidade e Proteção de Dados",
    "qualidade": "Qualidade e Boas Práticas de Software",
    "ux": "Usabilidade e Acessibilidade",
    "performance": "Performance",
}

SEVERIDADES = ["critica", "alta", "media", "baixa", "info"]
SEV_LABEL = {"critica": "Crítica", "alta": "Alta", "media": "Média",
             "baixa": "Baixa", "info": "Informativa"}
SEV_PESO = {"critica": 10, "alta": 6, "media": 3, "baixa": 1, "info": 0}
SEV_SLA_DIAS = {"critica": 7, "alta": 15, "media": 30, "baixa": 60, "info": None}
SEV_COR = {"critica": "C0392B", "alta": "E67E22", "media": "B7950B",
           "baixa": "1F9D55", "info": "666666"}


def R(id, area, titulo, severidade, descricao, impacto, recomendacao,
      owasp=(), wcag=(), cwv=(), lgpd=(), iso=(), auto=True):
    return {
        "id": id, "area": area, "titulo": titulo, "severidade": severidade,
        "descricao": descricao, "impacto": impacto, "recomendacao": recomendacao,
        "refs": {"owasp": list(owasp), "wcag": list(wcag), "cwv": list(cwv),
                 "lgpd": list(lgpd), "iso": list(iso)},
        "auto": auto,
    }


REGRAS = [

    # ============================ SEGURANÇA ============================
    R("WSEC-001", "seguranca", "Token de sessão (JWT) armazenado em localStorage", "alta",
      "Os tokens de autenticação (access token e refresh token) são mantidos em localStorage, "
      "acessível por qualquer script em execução na página.",
      "localStorage é legível por JavaScript. Qualquer falha de XSS — própria ou de uma dependência "
      "de terceiro carregada na página — permite ler o token e assumir a sessão do usuário a partir "
      "de outro dispositivo, sem precisar da senha. Tokens em localStorage também não expiram com o "
      "fechamento do navegador e não têm as proteções de um cookie.",
      "1) Migrar os tokens para cookies com os atributos HttpOnly, Secure, SameSite=Strict (ou Lax) e "
      "Path restrito — HttpOnly impede a leitura por JavaScript. "
      "2) Manter o refresh token exclusivamente em cookie HttpOnly, nunca acessível ao front-end. "
      "3) Reduzir o tempo de vida do access token e implementar rotação de refresh token com detecção de reuso. "
      "4) Se o cookie HttpOnly não for viável na arquitetura atual, mitigar com CSP estrita e revisão de "
      "todas as dependências, tratando isso como controle compensatório temporário. "
      "5) Implementar logout que invalide o token no servidor (lista de revogação), não apenas apague o localStorage.",
      owasp=["OWASP ASVS V3.4 (session token storage)", "OWASP Top 10 A07:2021 (Identification & Authentication)"],
      lgpd=["Art. 46 (segurança)", "Art. 6º, VII"], iso=["ISO/IEC 27001 A.8.5", "ISO/IEC 27001 A.8.24"]),

    R("WSEC-002", "seguranca", "Ausência de Content-Security-Policy (CSP)", "alta",
      "As respostas do front-end não trazem o cabeçalho Content-Security-Policy nem uma tag <meta> "
      "equivalente.",
      "Sem CSP, o navegador não tem uma allowlist de origens de script/estilo/conexão. Uma única falha "
      "de XSS passa a ter efeito máximo: o atacante executa qualquer script, exfiltra o token da sessão "
      "e faz requisições à API com a identidade do usuário. CSP é a principal camada de contenção de XSS.",
      "1) Publicar um Content-Security-Policy restritivo, começando por default-src 'self' e liberando "
      "explicitamente apenas as origens necessárias (fontes, API, CDN). "
      "2) Eliminar 'unsafe-inline' e 'unsafe-eval'; usar nonce/hash para os poucos scripts inline inevitáveis. "
      "3) Definir connect-src com a origem exata da API, frame-ancestors 'none' e base-uri 'self'. "
      "4) Implantar primeiro em modo Content-Security-Policy-Report-Only, coletar violações e só então aplicar. "
      "5) Em hospedagem Vercel, declarar os headers em vercel.json ou middleware para que valham em todas as rotas.",
      owasp=["OWASP ASVS V14.4.3", "OWASP Top 10 A05:2021 (Security Misconfiguration)", "OWASP WSTG-CLNT"],
      iso=["ISO/IEC 27001 A.8.26", "ISO/IEC 27001 A.8.8"]),

    R("WSEC-003", "seguranca", "Ausência de proteção contra clickjacking (X-Frame-Options / frame-ancestors)", "media",
      "As respostas não trazem X-Frame-Options nem a diretiva frame-ancestors em uma CSP, de modo que a "
      "aplicação pode ser embutida em um <iframe> por qualquer site.",
      "Sem essa proteção, um site malicioso pode carregar a aplicação em um iframe transparente sobreposto "
      "a iscas de clique (clickjacking), induzindo o usuário autenticado a executar ações sem perceber "
      "(por exemplo, aprovar, excluir ou alterar um chamado).",
      "1) Definir Content-Security-Policy: frame-ancestors 'none' (ou a lista de origens confiáveis, se o "
      "embutimento for necessário). "
      "2) Adicionar também X-Frame-Options: DENY para navegadores legados. "
      "3) Declarar os dois headers na configuração de hospedagem para que valham em todas as rotas.",
      owasp=["OWASP ASVS V14.4.7", "OWASP WSTG-CLNT-09 (Clickjacking)"],
      iso=["ISO/IEC 27001 A.8.26"]),

    R("WSEC-004", "seguranca", "Ausência de X-Content-Type-Options: nosniff", "baixa",
      "As respostas não trazem o cabeçalho X-Content-Type-Options: nosniff.",
      "Sem nosniff, o navegador pode tentar adivinhar o tipo de conteúdo (MIME sniffing) e interpretar "
      "como script um arquivo servido com outro tipo, ampliando o impacto de um upload malicioso ou de "
      "conteúdo controlado pelo usuário.",
      "1) Adicionar X-Content-Type-Options: nosniff a todas as respostas, no front-end e na API. "
      "2) Garantir que cada resposta declare o Content-Type correto.",
      owasp=["OWASP ASVS V14.4.4", "OWASP Top 10 A05:2021"],
      iso=["ISO/IEC 27001 A.8.26"]),

    R("WSEC-005", "seguranca", "Referrer-Policy não definida", "baixa",
      "A aplicação não define Referrer-Policy, deixando o comportamento padrão do navegador.",
      "Sem uma política restritiva, o navegador pode enviar a URL completa da página (que pode conter "
      "identificadores ou parâmetros sensíveis) para destinos externos no cabeçalho Referer, vazando "
      "informação para terceiros e provedores de recursos.",
      "1) Definir Referrer-Policy: strict-origin-when-cross-origin (ou no-referrer para telas sensíveis). "
      "2) Nunca transportar identificadores ou tokens em query string, que acabariam no Referer.",
      owasp=["OWASP ASVS V14.4.6"], lgpd=["Art. 46"], iso=["ISO/IEC 27001 A.8.26"]),

    R("WSEC-006", "seguranca", "Permissions-Policy não definida", "baixa",
      "A aplicação não define Permissions-Policy para restringir o acesso a recursos do navegador "
      "(câmera, microfone, geolocalização, etc.).",
      "Sem essa política, qualquer script na página — inclusive de terceiros — pode solicitar acesso a "
      "recursos sensíveis do dispositivo, ampliando a superfície de abuso em caso de comprometimento.",
      "1) Publicar Permissions-Policy negando por padrão os recursos não usados (ex.: geolocation=(), "
      "camera=(), microphone=(), payment=()). "
      "2) Liberar explicitamente apenas os recursos que a aplicação de fato utiliza.",
      owasp=["OWASP ASVS V14.4.5"], iso=["ISO/IEC 27001 A.8.26"]),

    R("WSEC-007", "seguranca", "HSTS sem includeSubDomains e sem preload", "baixa",
      "O cabeçalho Strict-Transport-Security está presente, mas sem as diretivas includeSubDomains e "
      "preload.",
      "Sem includeSubDomains, subdomínios (inclusive o de API) podem ser acessados sem a garantia de HTTPS "
      "forçado; sem preload, a primeira visita a cada host ainda pode ser interceptada antes do HTTPS.",
      "1) Emitir Strict-Transport-Security: max-age=63072000; includeSubDomains; preload em todos os hosts "
      "(front-end e API). "
      "2) Após validar que todos os subdomínios servem HTTPS, submeter o domínio à lista de preload dos navegadores.",
      owasp=["OWASP ASVS V9.1.2", "OWASP WSTG-CONF-07"],
      iso=["ISO/IEC 27001 A.8.24"]),

    R("WSEC-008", "seguranca", "API de produção servida a partir de domínio de ambiente de teste", "alta",
      "O front-end de produção consome a API a partir de um host cujo nome indica ambiente de teste/homologação.",
      "Um front-end de produção apontando para infraestrutura nomeada como teste sinaliza risco de mistura "
      "de ambientes: dados de produção podem estar em uma base de teste (com backups, retenção e controles "
      "mais fracos) ou o ambiente de teste pode expor endpoints de depuração, dados de outros ambientes e "
      "controles de acesso relaxados. É também um forte indício de processo de release imaturo.",
      "1) Confirmar para qual ambiente esse host aponta e qual base de dados ele usa. "
      "2) Separar formalmente produção, homologação e teste, cada um em seu domínio, base e credenciais. "
      "3) Fazer o front-end de produção consumir exclusivamente a API de produção, configurada por variável "
      "de ambiente por build. "
      "4) Garantir que o ambiente de produção não exponha rotas de depuração, documentação aberta de API "
      "nem dados de outros ambientes. "
      "5) Registrar a topologia de ambientes na documentação de arquitetura.",
      owasp=["OWASP Top 10 A05:2021 (Security Misconfiguration)", "OWASP WSTG-CONF-01"],
      lgpd=["Art. 46", "Art. 47"], iso=["ISO/IEC 27001 A.8.31 (separação de ambientes)"]),

    R("WSEC-009", "seguranca", "Política de CORS a validar no servidor da API", "media",
      "O comportamento de CORS da API não é totalmente observável a partir do navegador. É necessário "
      "confirmar no servidor se a origem é validada contra uma allowlist e se credenciais são permitidas.",
      "Uma política de CORS permissiva (Access-Control-Allow-Origin refletindo a origem do requisitante "
      "junto com Allow-Credentials: true) permitiria que qualquer site lesse respostas autenticadas da API "
      "em nome do usuário logado, contornando a mesma-origem.",
      "1) Restringir Access-Control-Allow-Origin a uma allowlist explícita de origens confiáveis — nunca "
      "'*' quando há credenciais, nunca refletir a origem recebida sem validar. "
      "2) Habilitar Access-Control-Allow-Credentials apenas se estritamente necessário. "
      "3) Limitar métodos e cabeçalhos permitidos ao mínimo. "
      "4) Testar com origens não autorizadas e confirmar que a resposta é bloqueada.",
      owasp=["OWASP ASVS V14.5", "OWASP WSTG-CLNT-07 (Cross Origin Resource Sharing)"],
      iso=["ISO/IEC 27001 A.8.26"], auto=False),

    R("WSEC-010", "seguranca", "Cabeçalhos de segurança da API a validar no servidor", "media",
      "Os cabeçalhos de segurança da API (HSTS, Cache-Control em respostas com dados pessoais, "
      "X-Content-Type-Options) não são totalmente legíveis a partir do navegador por restrição de CORS e "
      "precisam ser verificados diretamente no servidor.",
      "A ausência de Cache-Control: no-store em respostas com dados pessoais pode deixar cópias em caches "
      "intermediários e no disco; a ausência de HSTS na API permite interceptação na primeira conexão.",
      "1) Emitir HSTS e X-Content-Type-Options: nosniff em todas as respostas da API. "
      "2) Definir Cache-Control: no-store nas respostas que contêm dados pessoais ou sensíveis. "
      "3) Não retornar cabeçalhos que revelem tecnologia/versão (Server, X-Powered-By) além do necessário. "
      "4) Validar os cabeçalhos com uma requisição direta ao servidor (fora do navegador).",
      owasp=["OWASP ASVS V14.4", "OWASP WSTG-CONF-07"],
      lgpd=["Art. 46"], iso=["ISO/IEC 27001 A.8.24", "ISO/IEC 27001 A.8.26"], auto=False),

    R("WSEC-011", "seguranca", "Autenticação, autorização e controle de acesso a validar por teste ativo", "alta",
      "A robustez do controle de acesso do lado do servidor — se cada endpoint valida o token, se um "
      "usuário não acessa dados de outro (IDOR/BOLA), se privilégios são checados no backend — não pode ser "
      "confirmada por análise passiva e exige teste ativo autorizado em ambiente de homologação.",
      "Falhas de autorização no servidor (acesso a objeto de outro usuário trocando um identificador, "
      "elevação de privilégio, endpoint sem verificação de token) são a categoria de vulnerabilidade mais "
      "impactante em aplicações de gestão como esta, e não deixam sinal visível no cliente.",
      "1) Executar, em homologação e com autorização formal, os testes do playbook: acesso a objetos por "
      "identificador (BOLA/IDOR), ações fora do papel do usuário (BFLA), endpoints sem token, adulteração de JWT. "
      "2) Garantir que toda decisão de autorização ocorra no servidor, por usuário e por objeto, nunca no cliente. "
      "3) Validar a assinatura do JWT no servidor e rejeitar alg 'none' e algoritmos trocados. "
      "4) Aplicar rate limiting nos endpoints de autenticação e de recuperação de senha. "
      "5) Registrar e monitorar tentativas de acesso negado.",
      owasp=["OWASP Top 10 A01:2021 (Broken Access Control)", "OWASP API Top 10 API1/API5",
             "OWASP WSTG-ATHZ"], lgpd=["Art. 46", "Art. 6º, VII"],
      iso=["ISO/IEC 27001 A.8.3", "ISO/IEC 27001 A.8.2"], auto=False),

    R("WSEC-012", "seguranca", "Validação de entrada e proteção contra injeção a validar por teste ativo", "alta",
      "A resistência a injeção (SQL/NoSQL, XSS armazenado/refletido, injeção de comando) depende de teste "
      "ativo com payloads e não pode ser confirmada por observação passiva.",
      "Se a validação de entrada e a codificação de saída forem insuficientes, um atacante pode ler ou "
      "alterar dados de outros usuários (injeção) ou executar script no navegador de outros (XSS "
      "armazenado), com impacto direto sobre a confidencialidade e a integridade dos dados.",
      "1) Executar os testes de injeção do playbook em homologação, cobrindo campos de formulário, "
      "parâmetros de busca e filtros. "
      "2) Usar consultas parametrizadas em toda a camada de dados. "
      "3) Aplicar codificação de saída contextual no front-end (o React ajuda, mas dangerouslySetInnerHTML "
      "e renderização de HTML vindo da API reintroduzem o risco). "
      "4) Validar tipo, tamanho e formato de toda entrada no servidor, com allowlist. "
      "5) Complementar com a CSP (WSEC-002) como camada de contenção.",
      owasp=["OWASP Top 10 A03:2021 (Injection)", "OWASP WSTG-INPV"],
      lgpd=["Art. 46"], iso=["ISO/IEC 27001 A.8.28"], auto=False),

    R("WSEC-013", "seguranca", "Ciclo de vida e revogação de sessão a revisar", "media",
      "O access token observado tem tempo de vida longo para um token de acesso e convive com um refresh "
      "token no armazenamento do navegador. A invalidação efetiva no logout e a rotação do refresh token "
      "precisam ser confirmadas.",
      "Access tokens de vida longa ampliam a janela de uso de um token roubado; sem revogação real no "
      "servidor, o logout apenas apaga o token do navegador, mas ele continua válido até expirar.",
      "1) Reduzir o tempo de vida do access token (minutos, não horas) e apoiar a renovação no refresh token. "
      "2) Rotacionar o refresh token a cada uso e detectar reuso (sinal de roubo), invalidando a família de tokens. "
      "3) Implementar revogação no servidor acionada pelo logout e por troca de senha. "
      "4) Encerrar sessões inativas e oferecer ao usuário a visão e o encerramento de sessões ativas.",
      owasp=["OWASP ASVS V3.3 (session termination)", "OWASP Top 10 A07:2021"],
      iso=["ISO/IEC 27001 A.8.5"], auto=False),

    R("WSEC-014", "seguranca", "Dependências de front-end a inventariar e verificar contra vulnerabilidades", "media",
      "A aplicação é uma SPA com bundle empacotado; as versões exatas das bibliotecas de front-end não são "
      "observáveis a partir do artefato servido e precisam ser confrontadas com bases de vulnerabilidade.",
      "Bibliotecas de front-end desatualizadas (framework, componentes de UI, utilitários) podem conter XSS "
      "conhecido, protótipo poluído ou outras falhas exploráveis no navegador do usuário.",
      "1) Gerar o SBOM do front-end e rodar npm audit / OSV-Scanner no pipeline, com gate por severidade. "
      "2) Atualizar as bibliotecas com vulnerabilidade conhecida e registrar as evidências. "
      "3) Estabelecer política de atualização periódica e Dependabot/renovate. "
      "4) Remover dependências sem uso efetivo para reduzir a superfície.",
      owasp=["OWASP Top 10 A06:2021 (Vulnerable & Outdated Components)"],
      iso=["ISO/IEC 27001 A.8.8", "ISO/IEC 27001 A.8.29"], auto=False),

    R("WSEC-015", "seguranca", "Canal de divulgação de vulnerabilidades (security.txt) ausente", "info",
      "Não há um arquivo /.well-known/security.txt publicado com o canal de contato para relato "
      "responsável de vulnerabilidades.",
      "Sem um canal claro, um pesquisador ou usuário que encontre uma falha não sabe como reportá-la de "
      "forma responsável, aumentando a chance de divulgação pública ou de exploração silenciosa.",
      "1) Publicar /.well-known/security.txt com contato, política e idioma preferido, conforme o RFC 9116. "
      "2) Definir internamente o processo de recebimento e tratamento dos relatos.",
      owasp=["OWASP ASVS V1.11"], iso=["ISO/IEC 27001 A.5.5", "ISO/IEC 27001 A.6.8"]),

    # ============================ PRIVACIDADE ============================
    R("WPRIV-001", "privacidade", "Dados pessoais persistidos no navegador sem proteção", "alta",
      "A aplicação mantém no armazenamento local do navegador o token de sessão e uma estrutura de estado "
      "da aplicação (web_actions), que tende a conter identificadores e dados do usuário.",
      "Dados pessoais em localStorage permanecem no dispositivo após o fechamento do navegador, são "
      "acessíveis por qualquer script na página e não são cobertos por política de expiração — o que "
      "conflita com os princípios de segurança e de necessidade da LGPD e amplia o impacto de um incidente "
      "no dispositivo compartilhado.",
      "1) Minimizar o que é persistido no navegador ao estritamente necessário para a sessão. "
      "2) Mover tokens para cookie HttpOnly (ver WSEC-001) e limpar todo o estado no logout. "
      "3) Não guardar dados pessoais de terceiros (chamados, contatos) além do necessário para a tela atual. "
      "4) Definir expiração e limpeza automática do estado local. "
      "5) Registrar no inventário de tratamento o que é armazenado no cliente e por quê.",
      lgpd=["Art. 6º, III (necessidade)", "Art. 46", "Art. 15", "Art. 16"],
      iso=["ISO/IEC 27701 6.5", "ISO/IEC 27701 7.4.5"]),

    R("WPRIV-002", "privacidade", "Política de privacidade e aviso de tratamento a evidenciar", "media",
      "Não foi possível confirmar, a partir da aplicação, um link acessível para a política de privacidade "
      "e o aviso de tratamento de dados ao titular.",
      "O titular tem direito a informação clara sobre finalidade, base legal, compartilhamento, retenção e "
      "contato do Encarregado. A ausência ou inacessibilidade dessa informação descumpre o dever de "
      "transparência da LGPD.",
      "1) Publicar e tornar acessível, a partir da própria aplicação, a política de privacidade específica, "
      "em português. "
      "2) Informar finalidade, bases legais, compartilhamentos, retenção, direitos do titular e contato do Encarregado. "
      "3) Exibir aviso de tratamento no primeiro acesso e manter a política sempre acessível. "
      "4) Versionar a política e comunicar alterações relevantes.",
      lgpd=["Art. 6º, VI (transparência)", "Art. 9º", "Art. 41 (encarregado)"],
      iso=["ISO/IEC 27701 7.3.2", "ISO/IEC 27701 7.3.3"], auto=False),

    R("WPRIV-003", "privacidade", "Recursos de terceiros carregam dados do navegador do usuário", "media",
      "A aplicação carrega recursos de terceiros (por exemplo, fontes do Google Fonts) diretamente do "
      "domínio do provedor.",
      "Todo recurso carregado de um terceiro expõe a esse terceiro o endereço IP do usuário, o User-Agent "
      "e a página de origem (via Referer). Dependendo do provedor e do país, isso configura tratamento e "
      "eventual transferência internacional de dados que precisa de base legal e transparência.",
      "1) Inventariar todos os domínios de terceiros contatados pela aplicação e a finalidade de cada um. "
      "2) Preferir auto-hospedar recursos estáticos (fontes, ícones) para evitar o vazamento de IP a terceiros. "
      "3) Declarar na política de privacidade os terceiros e as transferências internacionais, com a "
      "hipótese legal do Art. 33 quando aplicável. "
      "4) Formalizar contrato de operador com cada provedor que trate dados pessoais.",
      lgpd=["Art. 33", "Art. 39 (operador)", "Art. 9º, V"],
      iso=["ISO/IEC 27701 7.5", "ISO/IEC 27701 7.2.6"]),

    R("WPRIV-004", "privacidade", "Gestão de consentimento de cookies e rastreadores a validar", "media",
      "Não foi observado um mecanismo de consentimento para cookies e tecnologias de rastreamento não "
      "essenciais.",
      "Se a aplicação usar analytics, publicidade ou outros rastreadores, a coleta antes do consentimento "
      "do titular não é válida sob a LGPD. Mesmo sem rastreadores, a ausência do aviso reduz a transparência.",
      "1) Inventariar cookies e SDKs de rastreamento efetivamente usados. "
      "2) Se houver tratamento não essencial, implementar consentimento granular (opt-in), com opção clara de "
      "recusa e sem pré-marcação, bloqueando os rastreadores até a manifestação. "
      "3) Registrar a evidência do consentimento e oferecer revogação simples. "
      "4) Classificar cookies estritamente necessários e informá-los na política.",
      lgpd=["Art. 7º, I", "Art. 8º", "Art. 8º, §5º"],
      iso=["ISO/IEC 27701 7.2.3", "ISO/IEC 27701 7.3.5"], auto=False),

    R("WPRIV-005", "privacidade", "Exercício dos direitos do titular a evidenciar na aplicação", "media",
      "Não foi confirmado, na aplicação, um canal para o titular acessar, corrigir, portar ou solicitar a "
      "exclusão dos seus dados e da conta.",
      "A LGPD garante ao titular resposta em prazo legal. Sem um canal claro, a organização descumpre o "
      "Art. 18 e dificulta o atendimento de requisições.",
      "1) Disponibilizar, na área do usuário, acesso aos dados, correção, portabilidade e solicitação de "
      "exclusão da conta e dos dados. "
      "2) Implementar exclusão efetiva, com propagação a backups e operadores, respeitando retenções legais. "
      "3) Definir SLA de atendimento compatível com o prazo legal e registrar cada solicitação. "
      "4) Exibir o contato do Encarregado (DPO).",
      lgpd=["Art. 18", "Art. 16", "Art. 41"],
      iso=["ISO/IEC 27701 7.3.1", "ISO/IEC 27701 7.3.6"], auto=False),

    R("WPRIV-006", "privacidade", "Política de retenção e minimização dos dados a definir", "media",
      "Não há evidência, a partir da aplicação, de política de retenção e de minimização dos dados pessoais "
      "tratados (chamados, custos, contatos, jornada).",
      "Manter dados além do necessário para a finalidade viola o princípio da necessidade e amplia o "
      "impacto de qualquer incidente.",
      "1) Definir prazo de retenção por categoria de dado e implementar expurgo automático. "
      "2) Minimizar a coleta e a exibição de dados pessoais ao necessário para cada finalidade. "
      "3) Documentar os prazos no Registro de Operações de Tratamento (ROPA) e na política de privacidade.",
      lgpd=["Art. 6º, III", "Art. 15", "Art. 16", "Art. 37"],
      iso=["ISO/IEC 27701 7.4.7", "ISO/IEC 27701 7.4.8"], auto=False),

    # ============================ QUALIDADE ============================
    R("WQUA-001", "qualidade", "Ausência de estrutura semântica de documento (headings e landmarks)", "media",
      "A página não usa cabeçalhos (h1–h6) nem marcos de região (header, nav, main, footer / roles ARIA): "
      "o conteúdo é montado com <div> estilizados.",
      "Além do impacto de acessibilidade, a ausência de estrutura semântica indica que a marcação não segue "
      "as boas práticas de HTML, o que degrada SEO, dificulta a manutenção e a automação de testes de "
      "interface e sinaliza baixa maturidade de front-end.",
      "1) Usar landmarks reais: <header>, <nav>, <main>, <footer>, com um único <h1> por tela e hierarquia "
      "de headings coerente. "
      "2) Reservar <div>/<span> para agrupamento visual, não para conteúdo estrutural. "
      "3) Adicionar essa verificação à revisão de código e ao lint de acessibilidade (eslint-plugin-jsx-a11y). "
      "4) Cobrir a estrutura com testes automatizados de interface.",
      wcag=["WCAG 2.2 1.3.1 (Info and Relationships)", "WCAG 2.2 2.4.1 (Bypass Blocks)"],
      owasp=[], iso=["ISO/IEC 27001 A.8.28"]),

    R("WQUA-002", "qualidade", "Cobertura de testes e pipeline de qualidade a evidenciar", "info",
      "A maturidade do processo de qualidade (testes automatizados, análise estática, gate de segurança no "
      "CI) não é observável a partir da aplicação servida.",
      "Sem evidência de testes e de pipeline, não há garantia de que as correções desta auditoria não "
      "introduzam regressões, o que compromete a confiabilidade de todo o plano de correção.",
      "1) Apresentar a cobertura de testes unitários, de integração e de interface (end-to-end). "
      "2) Apresentar a configuração do pipeline: build, lint, testes, análise estática e verificação de dependências. "
      "3) Incluir testes de regressão para cada achado corrigido. "
      "4) Definir metas de cobertura para os fluxos críticos (autenticação, chamados, custos).",
      iso=["ISO/IEC 27001 A.8.29", "ISO/IEC 27001 A.8.31"], auto=False),

    R("WQUA-003", "qualidade", "Rastreabilidade de versão da aplicação ausente", "baixa",
      "A aplicação não expõe, de forma acessível, um identificador de versão/build que permita correlacionar "
      "o que está em produção com um commit específico.",
      "Sem versão rastreável, é difícil correlacionar um incidente em produção com o código que o gerou e "
      "confirmar que a correção acordada foi de fato publicada.",
      "1) Embutir versão e hash do commit no build e expô-los de forma discreta (ex.: comentário no HTML, "
      "endpoint /version ou rodapé). "
      "2) Adotar versionamento semântico e changelog por release, vinculado aos itens corrigidos. "
      "3) Etiquetar (tag) o repositório a cada release publicado.",
      iso=["ISO/IEC 27001 A.8.32", "ISO/IEC 27001 A.8.9"], auto=False),

    R("WQUA-004", "qualidade", "Configuração de headers e ambientes centralizada a padronizar", "media",
      "A ausência simultânea de vários cabeçalhos de segurança e o uso de um host de API com nome de "
      "ambiente de teste indicam que a configuração de plataforma não está padronizada entre ambientes.",
      "Configuração dispersa e divergente entre ambientes é fonte recorrente de defeito e de exposição: um "
      "header aplicado em um ambiente e esquecido em outro, um endpoint de teste alcançável em produção.",
      "1) Centralizar os cabeçalhos de segurança em um único ponto de configuração (vercel.json/middleware "
      "no front-end; middleware na API) versionado no repositório. "
      "2) Parametrizar endpoints e segredos por variável de ambiente, por build, sem valores fixos no código. "
      "3) Validar a presença dos cabeçalhos e o apontamento correto de ambiente como etapa do pipeline. "
      "4) Documentar a topologia de ambientes e a matriz de configuração.",
      owasp=["OWASP Top 10 A05:2021 (Security Misconfiguration)"],
      iso=["ISO/IEC 27001 A.8.9", "ISO/IEC 27001 A.8.32"]),

    R("WQUA-005", "qualidade", "Tratamento de erros e telemetria do lado do cliente a revisar", "baixa",
      "É necessário confirmar como a aplicação trata erros de rede e de runtime no cliente e se há "
      "telemetria de erro que não capture dados pessoais.",
      "Sem tratamento consistente, falhas de API resultam em tela quebrada ou estado inconsistente para o "
      "usuário; telemetria mal configurada pode registrar dados pessoais em serviço de terceiro.",
      "1) Implementar fronteiras de erro (error boundaries) e mensagens de falha claras ao usuário. "
      "2) Tratar explicitamente os estados de carregamento, vazio e erro de cada tela. "
      "3) Adotar monitoramento de erros com mascaramento de dados pessoais. "
      "4) Não registrar tokens nem dados pessoais no console em produção.",
      owasp=["OWASP ASVS V7.4"], lgpd=["Art. 46"], iso=["ISO/IEC 27001 A.8.16"], auto=False),

    # ============================ UX / ACESSIBILIDADE ============================
    R("WUX-001", "ux", "Zoom de página desabilitado (user-scalable=0, maximum-scale=1.0)", "alta",
      "A meta tag viewport define user-scalable=0 e maximum-scale=1.0, impedindo o usuário de ampliar a "
      "página no dispositivo móvel.",
      "Bloquear o zoom impede que pessoas com baixa visão ampliem o conteúdo — é uma falha direta de "
      "acessibilidade (WCAG 1.4.4) e prejudica qualquer usuário que precise ler textos pequenos, como os "
      "valores e rótulos do painel. É uma barreira de uso real e um risco de não conformidade.",
      "1) Alterar a meta viewport para width=device-width, initial-scale=1 — removendo maximum-scale e "
      "user-scalable=0. "
      "2) Garantir que o layout responsivo comporte o zoom até 200% sem perda de conteúdo ou função. "
      "3) Testar as telas principais com ampliação de 200%.",
      wcag=["WCAG 2.2 1.4.4 (Resize Text)", "WCAG 2.2 1.4.10 (Reflow)"],
      iso=[]),

    R("WUX-002", "ux", "Botões de navegação apenas com ícone precisam de rótulo acessível e visível", "media",
      "A barra de navegação inferior é composta por vários botões apenas com ícone, sem rótulo de texto "
      "visível. É necessário garantir nome acessível e dica visual em todos eles.",
      "Ícones sem rótulo obrigam o usuário a adivinhar a função de cada botão, aumentando o esforço e o "
      "erro. Para quem usa leitor de tela, um botão sem nome acessível é anunciado apenas como 'botão', "
      "sem informar o destino.",
      "1) Garantir aria-label descritivo em cada botão de ícone (a aplicação já usa aria-label em parte da "
      "interface — estender a todos). "
      "2) Adicionar tooltip visível ao passar o mouse/segurar o toque, com o nome da seção. "
      "3) Avaliar exibir rótulo de texto junto ao ícone nos itens principais. "
      "4) Validar a barra com um leitor de tela.",
      wcag=["WCAG 2.2 2.4.4 (Link Purpose)", "WCAG 2.2 4.1.2 (Name, Role, Value)",
            "WCAG 2.2 1.1.1 (Non-text Content)"], iso=[]),

    R("WUX-003", "ux", "Contraste de texto secundário a verificar", "media",
      "Textos secundários usam tom de cinza claro sobre fundo escuro (por exemplo, rótulos e valores "
      "auxiliares do painel). O contraste precisa ser medido contra o mínimo da WCAG.",
      "Contraste insuficiente entre texto e fundo prejudica a leitura, sobretudo em telas ao ar livre e "
      "para usuários com baixa visão. Rótulos como 'CONCLUÍDO', 'ABERTOS' e os valores de custo em cinza "
      "claro são candidatos a ficar abaixo do mínimo.",
      "1) Medir o contraste de cada par texto/fundo e garantir no mínimo 4,5:1 para texto normal e 3:1 para "
      "texto grande (WCAG 1.4.3). "
      "2) Ajustar a paleta dos textos secundários para atingir o mínimo sem perder a hierarquia visual. "
      "3) Incluir verificação de contraste no design system e no lint de acessibilidade.",
      wcag=["WCAG 2.2 1.4.3 (Contrast Minimum)", "WCAG 2.2 1.4.11 (Non-text Contrast)"], iso=[]),

    R("WUX-004", "ux", "Ausência de link para pular ao conteúdo e de foco visível a confirmar", "media",
      "Não há link para pular a navegação e ir ao conteúdo principal, e é necessário confirmar se o foco de "
      "teclado é sempre visível ao longo da interface.",
      "Sem 'pular para o conteúdo', usuários de teclado e de leitor de tela precisam percorrer toda a "
      "navegação a cada página. Foco de teclado invisível impede que a pessoa saiba onde está ao navegar "
      "sem mouse.",
      "1) Adicionar um link 'Pular para o conteúdo' como primeiro elemento focável, apontando para o <main>. "
      "2) Garantir indicador de foco visível e consistente em todos os elementos interativos (não suprimir "
      "outline sem substituto). "
      "3) Percorrer as telas principais só com o teclado e corrigir armadilhas de foco. "
      "4) Validar a ordem de foco (WCAG 2.4.3).",
      wcag=["WCAG 2.2 2.4.1 (Bypass Blocks)", "WCAG 2.2 2.4.7 (Focus Visible)",
            "WCAG 2.2 2.1.1 (Keyboard)"], iso=[]),

    R("WUX-005", "ux", "Cobertura de acessibilidade WCAG a completar por avaliação dedicada", "media",
      "A varredura automatizada cobre parte dos critérios da WCAG. Vários critérios (mensagens de erro de "
      "formulário, rótulos de campo, ordem de leitura, estados de componentes, movimento) exigem avaliação "
      "manual dedicada, incluindo teste com leitor de tela.",
      "Ferramentas automáticas detectam por volta de um terço dos problemas de acessibilidade; sem "
      "avaliação manual, barreiras relevantes passam despercebidas e a conformidade não pode ser afirmada.",
      "1) Realizar avaliação de acessibilidade completa contra a WCAG 2.2 nível AA, com teste de teclado e "
      "de leitor de tela nos fluxos críticos (login, abertura e acompanhamento de chamado). "
      "2) Priorizar formulários: rótulo associado a cada campo, mensagens de erro claras e associadas, "
      "instruções e estados. "
      "3) Registrar o resultado em um relatório VPAT/declaração de acessibilidade. "
      "4) Incorporar verificação automatizada (axe) ao pipeline como linha de base.",
      wcag=["WCAG 2.2 nível AA (avaliação completa)", "WCAG 2.2 3.3.1/3.3.2 (Error Identification, Labels)"],
      lgpd=[], iso=["ISO/IEC 27001 A.8.29"], auto=False),

    R("WUX-006", "ux", "Feedback de estados (carregando, vazio, erro) a padronizar", "baixa",
      "As telas precisam apresentar de forma consistente os estados de carregamento, ausência de dados e "
      "erro. O painel já traz um estado vazio ('Não encontramos nenhum chamado em aberto'), que deve ser o "
      "padrão em toda a aplicação.",
      "A falta de feedback claro de estado deixa o usuário sem saber se o sistema está processando, se não "
      "há dados ou se ocorreu erro, aumentando a percepção de lentidão e de falha.",
      "1) Padronizar componentes de estado de carregamento (esqueleto/spinner), estado vazio com orientação "
      "e estado de erro com ação de repetir. "
      "2) Aplicar o padrão a todas as listagens e telas que dependem de dados da API. "
      "3) Garantir que os estados sejam anunciados por leitores de tela (aria-live quando apropriado).",
      wcag=["WCAG 2.2 4.1.3 (Status Messages)"], iso=[], auto=False),

    # ============================ PERFORMANCE ============================
    R("WPERF-001", "performance", "Métricas de campo (Core Web Vitals) a monitorar", "media",
      "A medição observada em laboratório, com dados vazios, indica carregamento inicial rápido, mas as "
      "métricas de experiência real (Core Web Vitals) com dados de produção e em redes variadas precisam "
      "ser monitoradas de forma contínua.",
      "Uma SPA carrega bem com o painel vazio, mas pode degradar com volume real de chamados e custos: "
      "listas grandes, muitos ícones e chamadas à API impactam LCP, INP e CLS. Sem monitoramento de campo, "
      "a lentidão só aparece na reclamação do usuário.",
      "1) Instrumentar Core Web Vitals de campo (LCP, INP, CLS) com coleta real de usuários (RUM). "
      "2) Definir metas: LCP < 2,5 s, INP < 200 ms, CLS < 0,1 no percentil 75. "
      "3) Medir as telas com volume real de dados (muitos chamados), não apenas o painel vazio. "
      "4) Acompanhar as métricas por release e tratar regressões como defeito.",
      cwv=["LCP < 2,5 s", "INP < 200 ms", "CLS < 0,1"], iso=[], auto=False),

    R("WPERF-002", "performance", "Estratégia de carregamento do bundle e de cache a otimizar", "baixa",
      "A aplicação carrega diversos arquivos de script sob demanda (code splitting presente). A estratégia "
      "de divisão, pré-carregamento e cache de longo prazo dos artefatos deve ser revisada com dados reais.",
      "Divisão inadequada do bundle e ausência de cache de longo prazo aumentam o tempo até a interação e o "
      "consumo de dados a cada visita, sobretudo em redes móveis usadas em campo.",
      "1) Confirmar o code splitting por rota e o carregamento tardio das telas menos usadas. "
      "2) Servir os artefatos com hash no nome e Cache-Control de longo prazo (immutable) — mantendo o HTML "
      "sem cache agressivo. "
      "3) Pré-carregar os recursos críticos da primeira tela e adiar os não críticos. "
      "4) Medir o peso total de JavaScript por rota e definir um orçamento de performance.",
      cwv=["LCP < 2,5 s"], iso=["ISO/IEC 27001 A.8.31"], auto=False),

    R("WPERF-003", "performance", "Auto-hospedagem de recursos estáticos para desempenho e privacidade", "baixa",
      "Recursos estáticos como fontes são carregados de um provedor externo, adicionando uma conexão a "
      "terceiro no caminho crítico de renderização.",
      "Cada origem externa no caminho crítico adiciona resolução de DNS, handshake e latência, e (como visto "
      "em privacidade) expõe o IP do usuário ao terceiro. Auto-hospedar melhora o desempenho e reduz o "
      "acoplamento externo.",
      "1) Auto-hospedar as fontes e demais recursos estáticos no próprio domínio, com Cache-Control de longo prazo. "
      "2) Pré-carregar (preload) as fontes usadas na primeira dobra e definir font-display: swap. "
      "3) Reduzir o número de origens externas no caminho crítico.",
      cwv=["LCP < 2,5 s"], lgpd=["Art. 33"], iso=[], auto=False),
]

REGRAS_POR_ID = {r["id"]: r for r in REGRAS}


def get(id):
    return REGRAS_POR_ID.get(id)


def regras_da_area(area):
    return [r for r in REGRAS if r["area"] == area]


if __name__ == "__main__":
    import collections
    print("Total de regras:", len(REGRAS))
    for area in AREAS:
        n = len(regras_da_area(area))
        auto = len([r for r in regras_da_area(area) if r["auto"]])
        print(f"  {AREAS[area]:<40} {n:>3} regras ({auto} automatizáveis)")
    c = collections.Counter(r["severidade"] for r in REGRAS)
    print("Por severidade:", dict(c))
