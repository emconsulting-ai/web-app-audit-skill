# Web App Audit Skill

> Auditoria não invasiva de aplicações web: segurança, LGPD, qualidade, acessibilidade (WCAG) e performance (Core Web Vitals), com relatórios .docx por área.

**Segurança · LGPD · Acessibilidade · Performance** · Open source por [Movimento.ai](https://www.movimento.ai)

*English:* Non-invasive web application audit (security, privacy/LGPD, code quality, WCAG accessibility, Core Web Vitals) that outputs .docx reports with findings, evidence, severity and fixes.

## O que faz

- Coleta observacional por padrão (sem pentest), com sondas no navegador (`scripts/coletor.js`)
- Catálogo de achados com severidade, evidência e recomendação (`scripts/catalogo_web.py`)
- Playbook separado para teste ativo, só em homologação e com autorização formal
- Gera relatórios .docx por área (`scripts/build_reports_web.py`)

## Como usar

Este repositório é uma **Agent Skill** (formato `SKILL.md`), pronta para o Claude e outros agentes compatíveis.

1. Baixe o repositório como `.zip` (ou `git clone`).
2. No Claude, adicione a pasta como skill (Configurações → Capabilities → Skills), ou copie para `~/.claude/skills/` no Claude Code.
3. Peça a tarefa em linguagem natural; a skill é acionada pela descrição no `SKILL.md`.

Os scripts também rodam isoladamente; veja o `SKILL.md` para os comandos e dependências.

## Arquivos

- `SKILL.md`
- `references/playbook-teste-ativo.md`
- `references/roteiro-coleta.md`
- `scripts/build_reports_web.py`
- `scripts/catalogo_web.py`
- `scripts/coletor.js`

## Privacidade

Todos os exemplos, parâmetros e nomes deste repositório são fictícios ou foram anonimizados. Nenhum dado de cliente está incluído. Substitua os campos de exemplo (`Seu Nome`, `Sua Empresa`, `CLIENTE EXEMPLO`) pelos seus.

## Sobre a Movimento.ai

A [Movimento.ai](https://www.movimento.ai) é uma consultoria de estratégia e implementação de IA: assessment, governança, agentes, skills e treinamento. Quer adaptar esta skill para a sua operação? [Agende uma conversa](https://calendly.com/eniomoraes/30min).

## Licença

[MIT](LICENSE) © 2026 Movimento.ai
