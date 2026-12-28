# STATUS — VAIO OS

> Atualize este arquivo ao final de CADA sessão. É o que permite retomar sem reconstruir
> contexto do zero.

## Última atualização
2026-12-28 — Setup dos agentes (iso-builder, wine-compat, hardware-validator) e deste
STATUS.md. Nenhuma alteração de código ou build foi feita nesta sessão.

## Estado | Branch/commit atual
- Repositório: `github.com/suicidalhog/Vaio-VM-lab`, RC6 (16/12/2026) como baseline.
- Nenhum branch novo criado ainda para a seção 10 (Wine/Bottles).

## O que mudou (com evidência)
- Adicionados: `CLAUDE.md`, `.claude/agents/iso-builder.md`, `.claude/agents/wine-compat.md`,
  `.claude/agents/hardware-validator.md`, este `STATUS.md`.
- O addon de compatibilidade Windows (seção 10 do checklist) já foi entregue separadamente
  (`vaio_wine_compat_addon.zip`), ainda não mesclado no repositório real.

## O que falta (herdado do checklist RC6 — reverificar, não assumir)
- Itens 04, 05, 07, 08, 10 (seção 1) — metas de uso, infraestrutura de apoio.
- Itens 11-18, 20 (seção 2) — pacotes fundamentais, boot, repositórios, disco.
- Itens 26-30 (seção 3) — procedimento formal para a próxima versão.
- Itens 31-34, 36-37, 39-40 (seção 4) — ambiente de trabalho, jogos.
- Itens 46-50 (seção 5) — testes de VM com instalação limpa.
- Itens 51-60 (seção 6) — **testes físicos, dependem do Leonardo no notebook real.**
- Itens 62-70 (seção 7) — desempenho/jogos.
- Itens 71-80 (seção 8) — atualização, segurança, entrega.
- Itens 91-96 (seção 10) — compatibilidade Windows, nenhum implementado.

## Instrução objetiva para a próxima sessão
1. iso-builder: abrir branch `rc7/wine-compat-merge` e mesclar o addon da seção 10 na receita
   KIWI (coordenado com wine-compat).
2. hardware-validator: preparar o roteiro exato dos itens 51-55 pro Leonardo rodar no VAIO
   físico, com os comandos prontos.
3. Depois do merge, recompor a ISO e repetir os 48 testes de software/painel (item 41) antes
   de qualquer teste físico novo.

## Riscos abertos
- Nenhum item físico (seções 6-7) tem evidência real ainda — toda a validação de hardware
  depende do Leonardo.
- Mesclar a stack Wine pode aumentar o tamanho da ISO; medir antes/depois.
