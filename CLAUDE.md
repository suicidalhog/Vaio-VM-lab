# VAIO OS — Contexto do projeto (ler sempre, início de cada sessão)

## O que é este projeto
VAIO OS: distribuição Linux derivada do Fedora 45 KDE, para trabalho e jogos. Repositório:
`github.com/suicidalhog/Vaio-VM-lab`. Equipamento de referência: VAIO VJFE69F11X-B0321H,
Ryzen 7 5825U, Radeon Vega 8, 16 GB RAM, SSD 1 TB, tela 2560×1440.

## Estado atual (RC6, 16/12/2026 — reverifique antes de assumir)
- Confirmado em VM: 12/12 partidas Live, instalação Anaconda em disco virtual, 48 testes
  de software/painel aprovados.
- Pendente: assistente com conta nova + senha + reinício; todos os testes em hardware físico
  (seções 6 e 7 do checklist); seção 10 (compatibilidade Windows via Wine/Bottles) — nenhum
  item implementado ainda.

## Regra de ouro
"Confirmado em VM" ou "Relatado" não é "confirmado no notebook físico". Nunca marque um item
do checklist como concluído sem o teste real descrito nele. Rodar um teste automatizado que
passa não comprova as etapas que ele não cobre (ex.: reinicialização real, bateria, Wi-Fi).

## Preservação
- Nunca sobrescrever RC8 ou a base Fedora original. Mudanças novas nascem em branch própria.
- **Nunca usar a opção de apagar o disco inteiro em teste físico** — o notebook de referência
  tem Windows instalado; manter dual-boot é decisão do projeto, não um detalhe a pular.
- Preservar hashes SHA-256 de cada ISO composta; nunca declarar uma ISO "igual" à anterior
  sem comparar o hash.

## Divisão de trabalho entre agentes
- **iso-builder**: seções 1-3 do checklist (composição KIWI, pacotes, ambiente de build).
- **wine-compat**: seção 10 (Wine/Bottles/DXVK/VKD3D, integração KDE) — ver addon já entregue
  em `vaio_wine_compat_addon.zip` como ponto de partida.
- **hardware-validator**: seções 5-7 (VM, notebook físico, desempenho/jogos). Prepara scripts
  e checklists de teste, mas os testes em hardware físico (bateria, Wi-Fi, suspensão, jogos)
  **exigem execução manual do Leonardo** — o agente não tem acesso ao notebook físico.

## Limites para qualquer agente autônomo
- Não declarar a RC6 (ou qualquer RC futura) "pronta para uso diário" sem os itens 46-60
  do checklist comprovados no equipamento físico real.
- Não assinar/publicar uma ISO (item 77) sem o critério de liberação completo (item 80).
- Não usar dados reais de nenhum tipo nos testes — apenas contas e arquivos fictícios.

## Ao final de cada sessão, atualizar `STATUS.md` com
Estado | Branch/commit atual | O que mudou (com evidência) | O que falta | Instrução objetiva
para a próxima sessão.

## Meta de prazo
ISO buildando de forma reproduzível + primeiro boot físico validado (itens 51-55) até a
2ª semana de janeiro de 2027. Validação completa de bateria/jogos/suspensão fica para depois
— exige dias de uso real, não é paralelizável.
