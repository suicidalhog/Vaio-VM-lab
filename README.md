# VAIO VM Lab — RC2

Laboratório de validação do VAIO Fedora Gaming Kit (Ryzen 7 5825U, Radeon Vega 8).

## Executar a validação

1. Envie o arquivo original `VAIO_VM_Lab_RC2.zip` para a raiz deste repositório (não é necessário extrair).
2. Abra a aba **Actions** e selecione **Fedora 45 - VAIO software validation**. O envio do ZIP também deve disparar o workflow automaticamente.
3. Após a execução, consulte o artefato `vaio-fedora45-software-evidence`.

SHA256 do ZIP original: `ca8b7924fbd8129a3661373bf304968acb4f798936be961e7a1d20fa6cbfdbd0`.

O laboratório valida o software em um contêiner Fedora sobre runner Ubuntu, não simula a GPU Vega 8. Não inclui benchmarks reais de PoE, compilação da ISO ou testes físicos de TDP. Não publique relatórios pessoais, credenciais Steam ou dados privados: este repositório é público.

## Status de validacao (12/12/2026)

- [Software Fedora 45 — execucao 3](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/48984454551): aprovada; 29 testes, 8 abas e instalacao real dos pacotes gaming em container.
- [Fedora Cloud VM — execucao 2](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/48984887046): tentativa de boot apos correcao da selecao da imagem; inclui 3 rodadas sinteticas de CPU.
- [KIWI KDE ISO — execucao 1](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/48985193483): composicao experimental da imagem Live com os pacotes livres e o kit; somente publica candidato se o teste de boot UEFI e o marcador da GUI passarem.
- [Benchmark sintetico — execucao 1](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/48985268983): CPU, memoria, disco e smoke Vulkan por software.

A ISO usa a definicao upstream Fedora KIWI f45, perfil KDE-Desktop-Live, mais overlay em /opt/vaio-gaming-kit. A rotina de teste no Live e limitada a uma VM QEMU com identificador DMI VAIO-LIVE-CI. Nao executa ajustes de hardware, instalacao automatica ou formatacao. Steam, LSFG-VK e arquivos licenciados sao configurados apos o login; a aparencia macOS e opcional no Control Center. A composicao depende de espaco livre e da disponibilidade do upstream. Os benchmarks sinteticos NAO medem a Vega 8 e NAO estimam FPS de PoE. Boot UEFI sem Secure Boot nao equivale a instalacao validada. Nao grave uma ISO experimental no notebook antes de validar instalacao/reinicio em disco virtual e fazer backup externo.

## Progresso adicional — 12/12/2026

- [Benchmark sintetico aprovado (run 48987142907)](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/48987142907) — [relatorio de medidas](reports/2026-12-12-synthetic.md).
- [Fedora Cloud VM — terceira tentativa](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/48987205633): nova instrumentacao e DNF nao interativo.
- A composicao KIWI [em curso](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/48985193483) nao foi interrompida pelas novas alteracoes.
- [Verificacao independente de firmware](.github/workflows/candidate-firmware.yml): dispara somente apos sucesso da composicao em main, verifica SHA256 e tenta boot com OVMF e chaves inscritas. Nao equivale a certificacao de Secure Boot no VAIO.
- [Laboratorio de instalacao](ci/install-lab.sh) e [verificador pos-instalacao](ci/verify-installed.sh): teste interativo Anaconda em disco QCOW2 exclusivo, seguido de boot sem ISO. A documentacao oficial do Anaconda informa que Kickstart nao e suportado na instalacao por Live ISO. Nao ha autoinstalacao na nossa imagem.

### Teste interativo de instalacao (somente apos candidato aprovado)

Em um host Linux com QEMU, OVMF, interface grafica e acesso a KVM (opcional), execute:
```bash
bash ci/install-lab.sh /caminho/VAIO-Fedora45-KDE-RC2.iso /caminho/SHA256SUMS ./novo-lab install
```
Instale pelo Anaconda no unico disco virtual de 64 GiB e desligue. Depois:
```bash
bash ci/install-lab.sh /caminho/VAIO-Fedora45-KDE-RC2.iso /caminho/SHA256SUMS ./novo-lab reboot
```
No Fedora instalado, copie `ci/verify-installed.sh` e execute como usuario normal. Confirme manualmente login KDE, tema/restore e reboot. O verificador coleta evidencias de pacotes e integridade; nao certifica performance ou a instalacao por si so. Nenhum disco fisico deve ser conectado a VM. Os parametros opcionais `VAIO_VM_CPUS=16 VAIO_VM_RAM_MIB=16384` exigem recursos suficientes no host. Nao use esses limites no proprio VAIO de 16 GiB.

## Atualizacao — KDE Live em diagnostico, 12/12/2026

A [compilacao 4](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49016500740) gerou uma ISO experimental de aproximadamente 3.42 GiB, com 3 arquivos GRUB aprovados na verificacao de sintaxe. SHA256 da ISO: d3691518c3be514e625dad907578e64f2b5587ddfa2077c936bf24ef795f805e.

O boot UEFI nativo nao foi aprovado. O boot direto do kernel chegou ao desktop KDE e ao Welcome Center, conforme screenshot direct/screen-0.ppm no [artefato de evidencias](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49016500740/artifacts/16636203068). O log serial mostra que o preset inicial do systemd removeu os links de ativacao das duas unidades de QA; nenhuma aprovacao automatica foi emitida. A receita agora inclui 00-vaio-ci.preset e remove a tentativa de usar o terminal serial nao disponivel no GRUB. A [compilacao 6](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49026049010) testa essa revisao. O [reteste da imagem existente](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49026104909) solicita as unidades via systemd.wants= em boot direto, sem alterar a ISO. Nenhuma dessas mudancas, isoladamente, aprova Secure Boot ou instalacao em disco. Artefato experimental nao e uma versao liberada.

## Candidata para teste físico — 13/12/2026

A [ISO RC2](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49026049010/artifacts/16640360825) está disponível para teste Live. SHA256 do .iso: `72e3a5f54aee2b5c4b2be2c39b40d0a0a7ae47c7e44a7b04c0d96b9291f0c4b8`. Boot nativo UEFI aprovado (52 s), 8 abas e desligamento normal. [Secure Boot revalidado](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49108904468): log original do boot OVMF confirmou mokutil habilitado e variável EFI=1, com cinco testes negativos rejeitados. Não implica certificação do firmware físico.

[Revisão upstream do MangoHud corrigida](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49108559001): compilação e captura CSV visível em Vulkan por software aprovadas, timeout intencional 124 após 22 s, resumo e analisador OK. A ISO ainda contém o RPM Fedora original afetado. O código corrigido não foi integrado, não houve qualificação 32-bit ou GPU real. Usar `ci/launch-safe.sh` nos smoke tests sem MangoHud até qualificar pacote oficial atualizado.

[Kit de teste físico aprovado](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49108941711/artifacts/16673609737), [manual](docs/physical-test.md), [coletor somente leitura](ci/physical-qa.py). A [montagem do pacote com ISO e toolkit e retenção de 30 dias](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49108762071) é independente; só usar o artefato após sucesso. A ISO original expira em 15/12 às 21:36 UTC.

Primeiro teste em USB Live sem instalar; instalação só em disco exclusivo e autorizado após backup. Não executar tuning no PC de terceiros. Ainda faltam teste de instalação/reboot, aparência KDE real, LSFG e PoE em GPU física, sessão cloud real. Não há garantia de FPS físico. O [laboratório cloud](docs/poe-cloud-lab.md) possui cinco testes aprovados e coleta local, sem credenciais em CI.

## RC3 — integração e preparação pré-teste físico (13/12/2026)

O pacote unificado RC2 foi publicado e permanece como referência até a aprovação da nova imagem: [artefato 16674416526](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49108762071/artifacts/16674416526), expira em 12/01/2027. A [revalidação Secure Boot completa](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49109164273) passou com EFI=1 e mokutil habilitado.

- [RC3 preflight aprovado](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49110806418): 29 testes do kit, 5 cloud, 9 abas GUI, smoke sem MangoHud e rejeição do RPM afetado. O overlay RC3 integra o diagnóstico físico, documentação e Cloud Gaming no painel. A versão original do RC2 permanece intacta.
- [RC3 build](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49111072498): nova receita usa a revisão KIWI upstream já validada, verifica checksum interno, boot UEFI e Secure Boot da imagem exata. Ainda não é uma ISO aprovada.
- [Anaconda discovery](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49110989260): QEMU isolado com um único QCOW2 vazio, dois CDs somente leitura, sem rede. Abre a interface e procura o marcador backend_ready; não instala ou altera disco físico.
- [Teste Plasma real](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49111160464): aplica e restaura aparência na sessão Live descartável; coleta screenshots, verifica painéis/cores e backup. Ainda não aprovado.
- [Backport RPM MangoHud](.github/workflows/mangohud-rpm.yml): tenta reconstruir a SRPM Fedora assinada com o patch upstream 9400280 e release local 4.vaio1, testa em novo contêiner. Qualificação apenas x86_64, software Vulkan; não integrado à RC3 até aprovação. O launcher RC3 bloqueia a versão 0.8.3~rc1; não liberar o backport sem qualificação adicional e atualização do gate. Não instalar RPM local não assinado automaticamente.

Critério antes de pedir teste físico: RC3 nativa e Secure Boot aprovados; instalação pelo Anaconda e reboot sem ISO em disco descartável; personalização KDE/restauração; mecanismo de benchmark estável; pacote de entrega com evidências. Steam/Lossless Scaling dependem das contas licenciadas; GeForce NOW depende de login no próprio dispositivo. Benchmark de PoE na Vega 8 só após acesso físico; cloud não o substitui.

## RC3: boot aprovado; entrega física ainda bloqueada

[Relatório RC3 e critérios restantes](reports/2026-12-13-rc3-boot.md). A imagem exata passou por UEFI e Secure Boot em VM. A instalação Anaconda ainda não ocorreu; o primeiro bloqueio foi ZRAM classificada como disco. Os novos testes usam RC3 e o filtro corrigido. Não distribuir como versão final.

## RC4 — integração aprovada em preflight

[Resultados e limites](reports/2026-12-13-rc4-integration.md). Restauração KDE real em VM e backport MangoHud x86_64 (Vulkan por software) aprovados. O novo launcher mantém proteção contra versão afetada e multilib misturado; pacote local não é instalado automaticamente. [Composição RC4](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49133135897) e [instalação completa isolada RC3](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49132790308) iniciadas. Entrega física ainda bloqueada.

## RC4: personalização integrada aprovada

[Relatório atualizado](reports/2026-12-13-rc4-desktop-webui.md). Tema e restauração passaram diretamente na ISO RC4, UEFI e Secure Boot já aprovados. A interface do Anaconda está funcional, porém AT-SPI não expõe os controles internos. Nova automação usa seletores WebUI em VM restrita, com disco exclusivamente descartável. Teste real do launcher confirmou baseline e início do renderizador; captura por teclado permanece em teste. Entrega física ainda bloqueada.

## RC4 — instalação concluída pelo Anaconda, benchmark completo aprovado

[Relatório de 14/12/2026](reports/2026-12-14-rc4-installation-benchmark.md): Anaconda apresentou sucesso em disco virtual exclusivo, mas a automação não completou desligamento/auditoria/reboot. Captura MangoHud de 119,808 s e 94.747 amostras aprovadas em Vulkan por software. Novo teste usa reinicialização nativa do instalador e auditoria do disco; entrega física permanece bloqueada.

## RC5 — arquitetura de baixo consumo (em desenvolvimento)

[Resource Lab e evidências](reports/2026-12-14-rc5-resource-lab.md) / [protocolo de otimização](docs/RESOURCE-LAB.md). Polling adaptativo, efeitos KWin reversíveis, décima aba Recursos, métricas CPU/RAM/GPU/I/O e setup que grava apenas arquivos alterados. Preflight inicial 41 testes e 10 abas aprovados; validação real de efeitos, repetição do teste de overhead e reinstalação sem gravações redundantes em andamento. RC4 preservada; não há ISO RC5 aprovada nem estimativa de ganho físico.

## RC5 — eficiência qualificada em software

[Relatório e evidências](reports/2026-12-14-rc5-efficiency-qualification.md): 3 repetições confirmam zero leituras/redesenhos em aba inativa e redução descritiva de 16,9% no tempo de CPU do processo; gravação preservada. Perfil visual aplica/restaura em Wayland, sem demonstração de economia GPU (efeitos já não carregados na VM). Setup seletivo: 0/44 gravações em reinstalação idêntica, 1/44 em alteração de um arquivo. [ISO RC5 em composição](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49282968505). RC4 permanece referência. Entrega física bloqueada até revisão de instalação e reboot.

## RC6 — Gaming Readiness (camada de desenvolvimento)

[Relatório](reports/2026-12-14-rc6-readiness.md). [Preflight aprovado](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49287521416): 48 testes, dez abas, diagnósticos local/cloud reais, inventário de logs/backups e reinstalação idêntica 0/46 arquivos regravados. Ferramenta sob demanda, sem daemon, sem matar processos ou apagar dados. RC5 em composição independente; RC4 instalação/shutdown observados, auditoria bloqueada pelo supermin do host. Novo pré-teste libguestfs em execução. Sem ISO RC6 aprovada.

## RC5 boot aprovado e RC6 processos qualificados

[Relatório de aceitação](reports/2026-12-14-rc5-boot-rc6-process.md). [ISO RC5](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49282968505/artifacts/16751454055) passou UEFI/Secure Boot e 39 hashes, 10 abas. RC4 instalada chegou à configuração inicial Plasma via disco sem mídia, auditoria 35 arquivos aprovada; shutdown não limpo naquela execução, login não verificado. [Instalação RC5](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49331552552) iniciada. [RC6 classificação de processos](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49331628052) aprovada com cargas CPU/RAM/idle controladas. Sem ISO RC6 e sem homologação física.

## RC5 instalada e RC6 em composição

[Relatório](reports/2026-12-14-rc5-installed-rc6-compose.md). RC5: Anaconda, 39 hashes, EFI/BLS e boot pelo disco até idioma do Plasma comprovados; shutdown não limpo e login pendente. [Reteste serial](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49362894478) evita depender do foco de janela. [Composição RC6](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49362990396) iniciada a partir da fonte pré-validada. Entrega física continua em hold.

## RC6 — boot aprovado, instalação em validação

[Relatório](reports/2026-12-14-rc6-boot-first-run.md). [ISO RC6](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49362990396/artifacts/16796593578) passou UEFI nativo (44 s), Secure Boot e dez abas. [Instalação RC6](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49380184917) exige handshake serial, 41 arquivos e reconhecimento visual do foco Next antes de avançar idioma. RC5 instalada auditada, mas shutdown ainda não limpo. Login e entrega física permanecem pendentes.

## RC6 — candidata para teste físico (15/12/2026)

[Guia de entrega atualizado](docs/RC6-PHYSICAL-HANDOFF.md). [ISO](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49362990396/artifacts/16796593578) congelada, [roundtrip RC6 aprovado](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49380184917): instalação, handshake, desligamento normal, 41 hashes, boot pelo disco e captura da seleção de teclado. Login e hardware físico ainda não verificados. Esta é uma candidata para Live; instalação no disco principal só após backup/recuperação e Live aprovados.
