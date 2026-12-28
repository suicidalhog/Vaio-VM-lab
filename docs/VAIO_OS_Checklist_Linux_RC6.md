# Construção e modificação de uma distro Linux

Guia de requisitos, ferramentas e testes para o VAIO OS, uma distribuição derivada do Fedora 45 KDE para trabalho e jogos.

**VAIO OS | RC6 | 16/12/2026**

## Qual caminho seguir?

- **Personalizar a instalação** — Aplicar pacotes, temas, atalhos e perfis a uma instalação existente. Basta um instalador do kit com opção de desfazer.
- **Criar uma ISO derivada** — Partir do Fedora KDE, incluir o kit e gerar uma mídia Live instalável. É o caminho usado no VAIO OS.
- **Construir do zero** — Compilar a base e assumir pacotes, atualizações e manutenção. A seção 9 detalha esse caminho independente.

## Estado da candidata

- **Confirmado em VM** — A RC6 passou em 12 de 12 partidas Live. O Anaconda instalou o sistema em disco virtual. Duas instalações com conta de teste passaram no último reteste.
- **Ainda precisa de prova** — Concluir o assistente com uma conta nova, entrar por senha e reiniciar. No VAIO, testar os dispositivos, a Radeon e os jogos.
- **Próximo passo** — Preservar a ISO testada e concluir o primeiro acesso em VM. Experimentar o Live pelo pendrive antes de instalar em um SSD separado.

As evidências vêm dos relatórios e dos registros do GitHub Actions até 16/12/2026. As sugestões de capacidade local e os critérios para a próxima versão são recomendações.

As caixas marcadas indicam o que foi confirmado para a RC6 no escopo descrito. As vazias servem para revisão ou execução. Os itens opcionais dependem do objetivo.

## Roteiro

1. Projeto e ambiente de construção
2. Sistema, boot e instalação
3. Como modificar e gerar a ISO
4. Área de trabalho e aplicativos
5. Testes em máquina virtual
6. Teste no notebook físico
7. Desempenho e jogos
8. Atualização, segurança e entrega
9. Se a distro começar do zero
10. Compatibilidade com aplicativos Windows (.exe)

## 1. Projeto e ambiente de construção

O caminho mais curto para o VAIO é aproveitar os pacotes e o kernel do Fedora e manter uma receita com as mudanças do projeto.

### Definir a edição e o público

- [x] **01 · Escolher o produto · RC6** — O VAIO OS é uma ISO Live instalável para trabalho e jogos. A sessão Live permite experimentar o sistema pelo USB antes de instalar.
- [x] **02 · Delimitar o equipamento de referência · RC6** — VAIO VJFE69F11X-B0321H, Ryzen 7 5825U, Radeon Vega 8, 16 GB de RAM, SSD de 1 TB e tela de 2560 × 1440. Outros modelos exigem testes próprios.
- [x] **03 · Fixar a base de desenvolvimento · RC6** — Fedora 45 KDE, arquitetura x86_64, sessão Wayland e instalação planejada como sistema único. O instalador deve pedir a escolha explícita do disco.
- [ ] **04 · Definir o que precisa funcionar sem internet** — Registrar quais funções estão na ISO, quais exigem download e quais dependem de uma conta. Testar a instalação sem rede antes de prometer esse recurso.
- [ ] **05 · Estabelecer metas de uso** — Escolher como medir tempo até a área de trabalho, RAM livre, consumo em repouso, estabilidade em suspensão e tempo por quadro nos jogos.

### Preparar o laboratório

- [x] **06 · Usar um ambiente isolado · RC6** — A RC6 usa GitHub Actions com Ubuntu 24.04 e contêiner Fedora 45. O contêiner de construção recebe privilégios elevados e deve ficar em infraestrutura descartável.
- [ ] **07 · Planejar CPU, memória e espaço livre** — Para trabalho local, sugiro 4 núcleos, 16 GB de RAM e 80 a 120 GiB livres em SSD. O fluxo da RC6 verifica 25 GiB livres antes da composição. As VMs usam espaço adicional.
- [ ] **08 · Reunir ferramentas e conhecimentos** — Git, terminal Linux, Bash, Python 3, YAML, XML, RPM e DNF. A equipe precisa saber ler logs, administrar serviços e diagnosticar permissões e inicialização.
- [x] **09 · Versionar as fontes e os testes · RC6** — O repositório reúne a base compactada, scripts em ci/, documentos em docs/, relatórios em reports/ e fluxos em .github/workflows/. Registrar cada revisão.
- [ ] **10 · Reservar a infraestrutura de apoio** — Prever internet para pacotes, armazenamento de resultados, tempo de CI, mídia USB e ao menos um equipamento de teste. Um servidor próprio é opcional.

> **Decisão prática** — Manter a construção pesada na CI deixa o notebook disponível. A VM pode testar o instalador mesmo quando o VAIO está longe.

Referências [01](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/README.md), [02](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/.github/workflows/vaio-rc6-iso.yml), [03](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/ci/compose-rc6.sh), [04](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/ci/prepare-kiwi.py).

## 2. Sistema, boot e instalação

No remix, muitos componentes já vêm do Fedora. A tarefa é preservá-los, conferir as dependências e testar o conjunto depois de cada mudança.

### O que torna a imagem inicializável

- [ ] **11 · Revisar os pacotes fundamentais** — Preservar kernel, bibliotecas como glibc, shell, Coreutils, certificados, utilitários de disco e ferramentas de diagnóstico. Conferir a lista de pacotes resolvida pelo DNF.
- [ ] **12 · Garantir suporte aos dispositivos** — Conferir módulos do kernel, firmware de GPU e rede, microcódigo do processador e armazenamento. Procurar falhas de carregamento nos logs do sistema.
- [ ] **13 · Conferir a sequência de inicialização** — Verificar UEFI, shim, GRUB, kernel e initramfs gerado pelo dracut. Para Secure Boot, preservar os componentes assinados e validar os módulos adicionais.
- [ ] **14 · Preparar a sessão Live** — Conferir o sistema de arquivos compactado, a camada temporária de escrita, a descoberta da mídia e a opção de iniciar com vídeo básico para diagnóstico.
- [ ] **15 · Manter serviços e identidade seguros** — Revisar systemd, udev, D-Bus, contas, PAM, sudo ou polkit e permissões. A ISO deve gerar identificadores próprios e excluir contas de laboratório e chaves privadas.

### O que precisa sobreviver à instalação

- [ ] **16 · Preparar os repositórios** — Usar RPM e DNF com repositórios compatíveis e assinaturas verificadas. Testar atualização de pacotes, chaves e certificados em uma instalação limpa.
- [ ] **17 · Configurar conectividade e som** — Testar NetworkManager, DNS, Wi-Fi, Bluetooth, PipeWire, WirePlumber, sincronização de horário e reconexão após suspensão.
- [ ] **18 · Revisar o esquema de disco** — Em UEFI, documentar GPT, partição EFI, /boot e raiz. Escolher Btrfs ou ext4, organização de /home, ZRAM e, se necessário, criptografia LUKS com recuperação testada.
- [x] **19 · Usar o instalador Anaconda · RC6** — A RC6 já concluiu instalação guiada em disco virtual. O Anaconda não aceita Kickstart para instalar pela sessão Live. Automação com Kickstart pede outra mídia compatível.
- [ ] **20 · Concluir a configuração inicial** — Validar idioma, fuso, teclado, conta comum, senha, administrador e primeiro acesso ao Plasma. Conferir se o sistema inicia sem pendrive e preserva as escolhas.

> **Critério de aceitação** — O computador deve iniciar pela mídia e pelo sistema instalado. A aprovação do boot Live cobre apenas a primeira parte.

Referências [02](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/.github/workflows/vaio-rc6-iso.yml), [03](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/ci/compose-rc6.sh), [05](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/docs/RC6-PHYSICAL-HANDOFF.md), [12](https://fedoraproject.org/wiki/Secureboot), [13](https://anaconda-installer.readthedocs.io/en/latest/user-guide/troubleshooting/common-bugs.html).

## 3. Como modificar e gerar a ISO

Mude os arquivos que geram a imagem. Assim cada alteração pode ser revisada no Git, reconstruída e comparada com a versão anterior.

### Entradas da composição

- [x] **21 · Localizar a revisão que gerou a RC6 · RC6** — O commit 42fcc54b9e57 identifica a composição. O fluxo .github/workflows/vaio-rc6-iso.yml seleciona fontes testadas e verifica o pacote original.
- [x] **22 · Preparar o kit de personalização · RC6** — A receita parte de VAIO_VM_Lab_RC2.zip. O script ci/prepare-rc6.py chama as revisões anteriores, integra o diagnóstico e amplia a lista de arquivos.
- [x] **23 · Identificar a definição do Fedora · RC6** — O script ci/compose-rc6.sh usa o repositório kiwi-descriptions, ramo f45, revisão daf359394913, arquivo Fedora.kiwi e perfil KDE-Desktop-Live.
- [x] **24 · Instalar as ferramentas de composição · RC6** — A receita usa kiwi, kiwi-systemdeps-iso-media, python3-lxml, git, unzip, xorriso e isomd5sum dentro do ambiente Fedora.
- [x] **25 · Escolher os pacotes e os arquivos adicionados · RC6** — Em ci/prepare-kiwi.py ficam pacotes, menu GRUB, atalho e a cópia do kit em /opt/vaio-gaming-kit. A lista install-files.txt define o que entra no kit.

### Procedimento para a próxima versão

- [ ] **26 · Abrir uma revisão identificável** — Criar uma ramificação, registrar o motivo da mudança e escolher a versão. Uma correção no repositório só chega ao usuário pela atualização do kit ou por uma nova imagem.
- [ ] **27 · Alterar um conjunto por vez** — Mudar a lista de RPMs para incluir um aplicativo. Para uma nova função do painel, alterar a preparação do kit, a lista de arquivos, as dependências e os testes juntos.
- [ ] **28 · Revalidar a revisão antes de compor** — Atualizar os testes e a referência aprovada no novo fluxo. Preservar as verificações de origem. Reexecutar a receita da RC6 com fontes diferentes pode acionar o bloqueio.
- [ ] **29 · Compor e guardar o inventário** — Executar a construção KIWI em ambiente limpo. Arquivar definição final, versão do construtor, identificador do contêiner, fontes, versões dos RPMs e logs de dependências.
- [ ] **30 · Auditar o produto da construção** — Conferir uma única ISO de saída, entradas EFI com xorriso, sintaxe com grub-script-check, teste interno com checkisomd5 e SHA-256 externo da ISO extraída.

> **Reprodutibilidade** — Fixar o código da receita ajuda a reconstruir a imagem. Os repositórios de pacotes podem mudar. Para obter bytes idênticos é preciso controlar as demais entradas e comparar os hashes.

Referências [02](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/.github/workflows/vaio-rc6-iso.yml), [03](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/ci/compose-rc6.sh), [04](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/ci/prepare-kiwi.py), [11](https://osinside.github.io/kiwi/building_images/build_live_iso.html).

## 4. Área de trabalho e aplicativos

Escolha o que entra na imagem, o que o usuário ativa no primeiro acesso e o que fica opcional. Isso reduz o tamanho da ISO e facilita o suporte.

### Experiência de trabalho no KDE

- [ ] **31 · Conferir o ambiente gráfico** — Abrir o Plasma em Wayland, validar o KWin, a tela de login e o bloqueio de sessão. Testar escala em 2560 × 1440, monitores externos e tamanhos de fonte.
- [ ] **32 · Localizar para o Brasil** — Oferecer português do Brasil, teclado ABNT2 quando aplicável, fuso America/Sao_Paulo, acentos, formatos de data e hora e opções de acessibilidade.
- [ ] **33 · Tornar o visual reversível** — No tema escuro inspirado no macOS, usar recursos com licença adequada. Testar barra superior, painel inferior, ícones, atalhos, transparências e restauração do padrão.
- [ ] **34 · Escolher os aplicativos de trabalho** — Selecionar navegador, gerenciador de arquivos, terminal, leitor de PDF, editor, compactador e suíte de escritório conforme o uso. Revisar duplicidades e associações de arquivos.
- [x] **35 · Integrar o Control Center · RC6** — A RC6 passou pela abertura das dez abas e pelo teste de reinstalação idêntica sem regravar os 46 destinos. Repetir o teste após alterar o painel ou os arquivos de instalação.

### Recursos específicos do VAIO OS

- [ ] **36 · Revisar a carga em repouso** — Comparar inicialização, processos, RAM, ZRAM, CPU e atividade do SSD. Desativar apenas itens identificados, com restauração. Preservar atualizações e proteção do sistema.
- [ ] **37 · Testar os perfis de energia** — Conferir o modo equilibrado, bateria e tomada com um gerenciador de energia por vez. Manter os limites de potência de fábrica durante a validação inicial.
- [x] **38 · Identificar a pilha gráfica incluída · RC6** — A receita adiciona Mesa Vulkan, utilitários Vulkan, drivers Mesa i686, Gamescope, GameMode, MangoHud e GOverlay. O desempenho ainda depende de testes na GPU real.
- [ ] **39 · Oferecer jogos locais após o login · opcional** — Instalar Steam e selecionar Proton por jogo, com conta do usuário. Conferir bibliotecas de 32 e 64 bits. LSFG-VK e Lossless Scaling dependem de compatibilidade e licença.
- [ ] **40 · Separar os jogos por streaming · opcional** — Oferecer acesso ao GeForce NOW em cliente compatível com a região e o plano. Confirmar os jogos no catálogo e testar o modo remoto sem salvar credenciais na imagem.

> **Como escolher** — O painel, os perfis e os jogos pertencem ao projeto VAIO OS. Uma distro Linux de uso geral pode funcionar sem esses complementos.

Referências [04](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/ci/prepare-kiwi.py), [05](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/docs/RC6-PHYSICAL-HANDOFF.md), [09](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/reports/2026-12-14-rc6-readiness.md), [10](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/docs/RESOURCE-LAB.md), [17](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/docs/poe-cloud-lab.md).

## 5. Testes em máquina virtual

Cada marcação desta página descreve um teste específico. O resultado vale para a imagem examinada e deve ser renovado quando a ISO mudar.

### Resultados confirmados no laboratório

- [x] **41 · Testes do software e do painel · RC6** — Foram aprovados 48 testes, com 29 do kit, 5 de nuvem, 7 de recursos e 7 de diagnóstico de jogos. O teste de interface abriu as dez abas.
- [x] **42 · Inicialização UEFI e Secure Boot · RC6** — A matriz passou em 12 de 12 partidas do Live. Foram três repetições de cada combinação de firmware e recursos, com 2 vCPU e 4 GiB ou 4 vCPU e 6 GiB.
- [x] **43 · Instalação em disco virtual isolado · RC6** — O Anaconda instalou a RC6 em QCOW2. Há evidências de desligamento normal, partição EFI, entradas de boot e conferência de 41 arquivos do kit.
- [x] **44 · Início da configuração pelo disco · RC6** — O sistema instalado chegou ao assistente do Plasma sem a ISO. Foram observadas telas de idioma, teclado e tema. A criação da conta exige uma verificação própria.
- [x] **45 · Sessão de teste com login automático · RC6** — Os dois trabalhos da execução 49586338271 passaram. O usuário pré-criado existia em cópia descartável. Os dois logs ainda registram installed_reboot_verified=false.

### Próximos testes com uma instalação limpa

- [ ] **46 · Montar o ambiente de verificação** — Usar QEMU, qemu-img, OVMF e libguestfs para auditoria. KVM acelera a VM quando disponível. O script ci/install-lab.sh cria um disco virtual de 64 GiB.
- [ ] **47 · Completar o assistente original** — Sem conta pré-criada, concluir o assistente, definir uma senha de teste, abrir o Plasma e conferir a sessão Wayland. Não gravar a senha no relatório.
- [ ] **48 · Reiniciar e testar persistência** — Criar um arquivo de teste e mudar uma preferência. Desligar, iniciar pelo disco, autenticar e repetir. Confirmar os dados e o funcionamento do painel nas duas partidas.
- [ ] **49 · Exercitar falhas previsíveis** — Testar ausência de rede, pouco espaço, falha de download, senha incorreta, cancelamento e retorno. Um erro deve ser explicado sem perda de dados nem aprovação indevida.
- [ ] **50 · Atualizar e recuperar** — Atualizar kernel, Mesa e painel em uma cópia da VM. Validar login e boot novamente, iniciar pelo kernel anterior e comprovar a restauração das configurações.

> **Como interpretar o resultado** — Um teste automatizado pode passar mesmo deixando etapas sem comprovação. Para o uso diário, a conta criada pelo usuário e o retorno após reiniciar são decisivos.

Referências [05](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/docs/RC6-PHYSICAL-HANDOFF.md), [06](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/reports/2026-12-15-rc6-repeat-qualification.md), [07](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/reports/2026-12-15-rc6-driver-install-retest.md), [08](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49586338271), [09](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/reports/2026-12-14-rc6-readiness.md), [19](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/ci/install-lab.sh).

## 6. Teste no notebook físico

Comece pela sessão Live sem instalar. Se vídeo, armazenamento ou periféricos essenciais falharem, interrompa o teste e registre o erro.

### Antes de instalar

- [ ] **51 · Proteger os arquivos atuais** — Verificar uma cópia externa restaurando arquivos de amostra. Preparar mídia de recuperação do sistema anterior e guardar a chave do BitLocker, se estiver ativo.
- [ ] **52 · Verificar o arquivo certo** — Extrair o ZIP e calcular o SHA-256 do arquivo .iso. Comparar os 64 caracteres com a referência da seção de verificação. Parar se houver diferença.
- [ ] **53 · Gravar o pendrive de teste** — Usar Fedora Media Writer com imagem personalizada e pendrive de 8 GB ou mais. A gravação apaga o pendrive selecionado. Conferir o destino pelo modelo e capacidade.
- [ ] **54 · Iniciar o Live em UEFI** — Manter as proteções do firmware e usar o menu de boot temporário. Abrir o ambiente de teste, guardar os resultados em outra mídia e evitar alterações no SSD interno.
- [ ] **55 · Conferir os cinco drivers esperados** — O kernel da RC6 declara suporte por amdgpu, r8169, rtw89_8852be, btusb e nvme. Confirmar os dispositivos ativos, a carga do firmware e a operação de cada um.

### Aceitação do equipamento

- [ ] **56 · Validar a tela e a GPU** — Conferir brilho, resolução, monitor externo e retorno da suspensão. Em vulkaninfo --summary, identificar a Radeon e confirmar que o jogo usa a GPU em vez de llvmpipe.
- [ ] **57 · Exercitar a conectividade** — Testar Wi-Fi nas redes disponíveis, cabo, Bluetooth, pareamento e reconexão. Medir estabilidade durante uma transferência e repetir após suspender.
- [ ] **58 · Testar áudio e entrada** — Conferir alto-falantes, microfone, webcam, fone, teclado, teclas Fn, touchpad e portas USB. Verificar uma chamada de teste sem dados pessoais.
- [ ] **59 · Observar bateria, calor e suspensão** — Alternar entre bateria e tomada. Fechar e reabrir a tampa, testar suspensão, retorno, ventoinha e temperatura sob uso normal. Investigar travamentos antes de prosseguir.
- [ ] **60 · Instalar em disco dedicado e repetir** — Com autorização e backup verificado, preferir SSD de teste. Retirar o USB, criar a conta, testar senha e duas reinicializações. Repetir os testes do Live no sistema instalado.

> **Atenção ao destino** — A opção de usar o disco inteiro pode apagar o Windows e todos os arquivos. O objetivo de ter um único sistema não exige apagar o SSD principal durante os testes.

Referências [05](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/docs/RC6-PHYSICAL-HANDOFF.md), [07](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/reports/2026-12-15-rc6-driver-install-retest.md), [12](https://fedoraproject.org/wiki/Secureboot), [20](https://fedoraproject.org/wiki/User%3APfrields/FMW_instructions_for_other_ISO).

## 7. Desempenho e jogos

Estes testes ajudam a decidir quais ajustes valem a pena no VAIO. São necessários para sustentar afirmações de desempenho em jogos.

### Estabelecer uma referência confiável

- [x] **61 · Conferir o mecanismo de captura · RC6** — O laboratório da RC6 teve três capturas sintéticas de aproximadamente 120 segundos com llvmpipe e Xvfb. Isso comprova a captura e a leitura do CSV em software.
- [ ] **62 · Registrar o cenário inicial** — Anotar kernel, Mesa, Proton, versão do jogo, resolução, limite de FPS, fonte de energia, perfil térmico e processos em segundo plano. Repetir após aquecimento.
- [ ] **63 · Medir recursos do desktop** — No Resource Lab, comparar CPU, memória disponível, ZRAM, pressão de memória e de entrada e saída, GPU e espaço livre. Deixar como ausente o sensor indisponível.
- [ ] **64 · Executar o primeiro teste local** — Começar no modo equilibrado, conectado à tomada, sem alteração de potência, geração de quadros ou HUD. Verificar se o jogo abre, carrega uma área e permanece estável.
- [ ] **65 · Qualificar a ferramenta de medição** — Confirmar que o MangoHud está funcional na GPU real e na arquitetura do jogo. O teste com RPM separado em x86_64 deixa a compatibilidade de 32 bits em aberto.

### Comparar cenários equivalentes

- [ ] **66 · Medir PoE 1 e PoE 2 separadamente** — Repetir a mesma rota três vezes por perfil, com 120 segundos úteis por rodada. Para PoE 2, começar em 720p com limite de 30 FPS e depois experimentar 900p.
- [ ] **67 · Analisar estabilidade de quadros** — Registrar FPS médio, 1% low, tempo por quadro no percentil 99, temperatura e travamentos. Comparar a mediana das repetições e guardar os arquivos originais.
- [ ] **68 · Comparar GameMode, Gamescope e FSR · opcional** — Alterar um recurso por vez, com a mesma carga e resolução de saída. Avaliar qualidade visual, tempo por quadro, consumo e estabilidade após fechar o jogo.
- [ ] **69 · Avaliar a geração de quadros · opcional** — Com compatibilidade e licença confirmadas, testar LSFG-VK separadamente. Informar FPS renderizados e apresentados em campos distintos e observar latência e artefatos.
- [ ] **70 · Medir a sessão GeForce NOW · opcional** — Registrar região, plano, resolução, FPS do vídeo, taxa de bits, latência da rede, variação de atraso, perdas e decodificação local. Anotar o FPS do servidor só quando disponível.

> **Decisão sobre os perfis** — 720p e 900p são pontos de partida. Mantenha o perfil que apresentar estabilidade e qualidade aceitáveis no equipamento real. Separe os resultados de streaming.

Referências [05](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/docs/RC6-PHYSICAL-HANDOFF.md), [06](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/reports/2026-12-15-rc6-repeat-qualification.md), [10](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/docs/RESOURCE-LAB.md), [17](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/docs/poe-cloud-lab.md).

## 8. Atualização, segurança e entrega

A primeira ISO resolve a instalação. Para manter o sistema em uso, planeje também a entrega de correções para quem já instalou a versão anterior.

### Manter o sistema instalado

- [ ] **71 · Definir como atualizar cada camada** — Usar os canais Fedora para a base e escolher uma versão assinada do kit, um RPM próprio ou outro mecanismo verificável para as mudanças locais. Testar atualização sem reinstalar.
- [ ] **72 · Empacotar os componentes próprios · opcional** — Para RPM, manter arquivo .spec, fontes, dependências, testes e versão. Usar rpmbuild e ambiente limpo como Mock. Se houver repositório, gerar metadados e testar as assinaturas.
- [ ] **73 · Revisar a segurança padrão** — Manter SELinux em modo enforcing, firewall e privilégios mínimos. Conferir portas abertas, serviços no boot e permissões dos arquivos instalados pelo projeto.
- [ ] **74 · Evitar vazamento de dados** — Excluir tokens, senhas, chaves privadas, perfis pessoais, identificadores únicos e logs sensíveis da ISO e dos artefatos. Confirmar que a automação de laboratório fica isolada.
- [ ] **75 · Provar o retorno à versão anterior** — Manter um kernel funcional, cópia externa e restauração do kit e do tema. Se usar snapshots, testar a reversão e documentar quais dados ficam fora deles.

### Antes de compartilhar com terceiros

- [ ] **76 · Revisar licenças, fontes e marcas** — Inventariar licenças de pacotes, firmware, temas, imagens e fontes. Cumprir as condições de redistribuição, revisar o uso de Fedora e VAIO e indicar a origem independente.
- [ ] **77 · Identificar e assinar a entrega** — Gerar ISO versionada, manifesto de pacotes e hashes. Assinar o arquivo de somas com uma chave do projeto e publicar a impressão digital por canal confiável.
- [ ] **78 · Escrever a documentação de uso** — Incluir instalação, riscos do disco, recursos opcionais, requisitos de rede, formas de recuperação, falhas conhecidas e instruções para enviar registros sem dados sensíveis.
- [ ] **79 · Planejar hospedagem e suporte** — Guardar a versão aprovada e suas evidências fora dos artefatos temporários da CI. Definir responsável por correções, prazo de suporte, atualização de base e fim de vida.
- [ ] **80 · Aplicar o critério de liberação** — Conferir ISO, instalação, login real, reinicializações, hardware, atualização e recuperação. Registrar limitações de recursos opcionais e bloquear a versão estável em caso de falha crítica.

> **Ponto de controle** — Uma imagem modificada exige revisão de identidade e distribuição. O nome de trabalho VAIO OS e o êxito da CI não comprovam autorização de marca ou aprovação oficial.

Referências [01](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/README.md), [05](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/docs/RC6-PHYSICAL-HANDOFF.md), [14](https://fedoraproject.org/wiki/Remix), [15](https://rpm-packaging-guide.github.io/), [18](https://alt.fedoraproject.org/en/verify.html).

## 9. Se a distro começar do zero

Este é um projeto separado. O Linux From Scratch orienta a construção do sistema básico. Uma distribuição para terceiros ainda precisa de pacotes, atualizações, testes e suporte.

### Criar um sistema capaz de iniciar

- [ ] **81 · Preparar o ambiente de desenvolvimento · opcional** — Escolher arquitetura, sistema anfitrião, diretório de trabalho ou disco virtual, fontes verificadas, dependências e ferramentas mínimas de compilação.
- [ ] **82 · Montar a cadeia de compilação · opcional** — Preparar Binutils, GCC ou alternativa, cabeçalhos da API do kernel, biblioteca C e bibliotecas de suporte. Isolar a construção para evitar dependências do anfitrião.
- [ ] **83 · Construir as ferramentas temporárias · opcional** — Criar as ferramentas necessárias para compilar a base em ambiente controlado. Entrar no ambiente isolado e verificar se os executáveis usam o interpretador esperado.
- [ ] **84 · Montar o sistema de arquivos raiz · opcional** — Definir diretórios, proprietários, permissões, usuários e grupos. Incluir shell, utilitários, bibliotecas, dados de horário e idioma, resolução de nomes e certificados.
- [ ] **85 · Configurar kernel e inicialização · opcional** — Escolher recursos do kernel, módulos, firmware, sistema de arquivos, initramfs quando necessário, carregador UEFI e processo inicial. Validar boot e console em VM.

### Transformar o sistema em uma distribuição

- [ ] **86 · Escolher como gerenciar pacotes · opcional** — Adotar ou criar formato, metadados, resolução de dependências, assinaturas, canais de atualização e políticas de compatibilidade de bibliotecas.
- [ ] **87 · Automatizar compilações limpas · opcional** — Manter receitas por pacote, dependências de construção, artefatos versionados e testes. Reconstruir a base em um ambiente novo e investigar diferenças.
- [ ] **88 · Integrar o uso diário · opcional** — Adicionar autenticação, rede, som, vídeo, aceleração gráfica, fontes, impressão e desktop conforme o público. Integrar os aplicativos e testar as permissões.
- [ ] **89 · Criar as mídias de instalação · opcional** — Escolher o formato Live ou uma imagem de instalação, preparar recuperação, particionamento, criação de usuários e testes de interrupção. Manter critérios por arquitetura.
- [ ] **90 · Assumir a manutenção da base · opcional** — Acompanhar vulnerabilidades e licenças, reconstruir dependências, distribuir correções, testar migrações e definir o período de suporte para cada versão.

> **Aplicação ao VAIO** — Para a meta atual, preservar a base Fedora reduz o trabalho de manutenção. Recompilar o kernel, criar um gerenciador de pacotes e manter um espelho próprio são escolhas independentes.

Referências [16](https://www.linuxfromscratch.org/lfs/view/stable-systemd/).

## 10. Compatibilidade com aplicativos Windows (.exe)

O item 39 já cobre jogos via Steam/Proton. Esta seção trata de qualquer `.exe`/`.msi` avulso —
instaladores, utilitários, softwares legados — fora da biblioteca Steam, usando Wine diretamente.
Nenhum item abaixo foi implementado ou testado ainda; nenhum carrega marcação RC.

### Camada de tradução para uso geral

- [ ] **91 · Instalar a stack Wine de uso geral** — Adicionar wine-staging, dxvk, vkd3d-proton e
  winetricks ao kit, como componente independente do Steam/Proton do item 39. Testar abertura de
  um instalador `.exe` simples (ex.: 7-Zip) em prefixo limpo, com log do resultado.
- [ ] **92 · Adotar Bottles como frontend** — Empacotar Bottles (Flatpak ou RPM) para criar e isolar
  um prefixo por aplicativo, com dependências próprias (.NET, VC++ redist) resolvidas por app, sem
  contaminar o prefixo padrão do sistema.
- [ ] **93 · Integrar ao Dolphin/KDE** — Adicionar entrada de menu de contexto "Abrir com Wine" para
  arquivos `.exe` e `.msi`, usando o prefixo padrão ou um escolhido via Bottles.
- [ ] **94 · Isolar por sandbox** — Rodar os prefixos Wine sob bubblewrap ou firejail, limitando
  acesso ao $HOME e à rede por padrão, com opção explícita de liberar por aplicativo.
- [ ] **95 · Documentar limites conhecidos** — Registrar que drivers de kernel, a maioria dos
  anti-cheats online e softwares com proteção DRM agressiva não funcionam nessa camada; não
  prometer compatibilidade universal na documentação de uso (item 78).
- [ ] **96 · Testar um lote de referência** — Escolher 5–10 `.exe` comuns (utilitário, instalador,
  um software de produtividade leve), registrar taxa de sucesso, tempo de abertura e problemas,
  nos mesmos moldes dos testes de desempenho da seção 7.

> **Diferença em relação ao item 39** — Steam/Proton cobre jogos da própria Steam, com Proton
> escolhido por jogo. Esta seção cobre qualquer `.exe` avulso, por isso usa Wine + Bottles
> diretamente, não a camada de compatibilidade da Valve.

Referências [wine.org](https://www.winehq.org/), [usebottles.com](https://usebottles.com/), [DXVK](https://github.com/doitsujin/dxvk), [VKD3D-Proton](https://github.com/HansKristian-Work/vkd3d-proton), [winetricks](https://github.com/Winetricks/winetricks).

## Verificação e fontes

A referência abaixo vale para o arquivo ISO extraído da RC6. A soma do ZIP é diferente. Uma nova compilação recebe sua própria soma.

```text
VAIO-Fedora45-KDE-RC6.iso
6bf88048f1945a53551627b6dac216c0354aa9b1d6291f7b7cc57524a2996ede
```

No Linux, execute na pasta da ISO extraída.

```bash
sha256sum VAIO-Fedora45-KDE-RC6.iso
```

No PowerShell, use a mesma pasta.

```powershell
Get-FileHash .\VAIO-Fedora45-KDE-RC6.iso -Algorithm SHA256
```

A soma confere a integridade do arquivo. Para verificar a autoria, use uma assinatura confiável do projeto quando disponível.

### Evidências e documentação

1. [VAIO VM Lab · Visão geral, versões e escopo](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/README.md)
2. [GitHub Actions · Fluxo de construção da ISO RC6](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/.github/workflows/vaio-rc6-iso.yml)
3. [Composição KIWI · Pacotes, revisão da base e comando da construção](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/ci/compose-rc6.sh)
4. [Personalização · Pacotes adicionais, arquivos, menu e atalhos](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/ci/prepare-kiwi.py)
5. [Guia da RC6 · Imagem de referência e roteiro de teste físico](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/docs/RC6-PHYSICAL-HANDOFF.md)
6. [Resultados em VM · 12 partidas e 3 capturas sintéticas](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/reports/2026-12-15-rc6-repeat-qualification.md)
7. [Instalação e drivers · Auditoria do disco e módulos compatíveis](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/reports/2026-12-15-rc6-driver-install-retest.md)
8. [Último reteste consultado · Dois trabalhos e limites do login automático](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49586338271)
9. [Verificação do software · 48 testes e reinstalação do painel](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/reports/2026-12-14-rc6-readiness.md)
10. [Resource Lab · Medição e restauração de ajustes visuais](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/docs/RESOURCE-LAB.md)
11. [KIWI NG · Criação de uma ISO Live híbrida](https://osinside.github.io/kiwi/building_images/build_live_iso.html)
12. [Fedora Project · Secure Boot e componentes assinados](https://fedoraproject.org/wiki/Secureboot)
13. [Anaconda · Restrições de Kickstart na instalação pelo Live](https://anaconda-installer.readthedocs.io/en/latest/user-guide/troubleshooting/common-bugs.html)
14. [Fedora Project · Remix, identidade visual e redistribuição](https://fedoraproject.org/wiki/Remix)
15. [RPM Packaging Guide · Criação e assinatura de pacotes](https://rpm-packaging-guide.github.io/)
16. [Linux From Scratch · Construção do sistema básico a partir das fontes](https://www.linuxfromscratch.org/lfs/view/stable-systemd/)
17. [Jogos locais e em nuvem · Metodologia do projeto para PoE e GeForce NOW](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/docs/poe-cloud-lab.md)
18. [Fedora Project · Verificação da assinatura e da soma de uma imagem](https://alt.fedoraproject.org/en/verify.html)
19. [Laboratório interativo · Inicialização da VM e disco QCOW2 descartável](https://github.com/suicidalhog/Vaio-VM-lab/blob/38ac9c74aeab7b4e3ab21762f5cdca4b4328b202/ci/install-lab.sh)
20. [Fedora Media Writer · Uso de uma imagem local e gravação no USB](https://fedoraproject.org/wiki/User%3APfrields/FMW_instructions_for_other_ISO)
21. [WineHQ · Projeto Wine](https://www.winehq.org/)
22. [Bottles · Gerenciador de prefixos Wine com frontend gráfico](https://usebottles.com/)
23. [DXVK · Tradução Direct3D 9/10/11 para Vulkan](https://github.com/doitsujin/dxvk)
24. [VKD3D-Proton · Tradução Direct3D 12 para Vulkan](https://github.com/HansKristian-Work/vkd3d-proton)
25. [Winetricks · Instalador de dependências comuns para prefixos Wine](https://github.com/Winetricks/winetricks)
