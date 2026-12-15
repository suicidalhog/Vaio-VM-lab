# VAIO OS RC6 — entrega para teste físico (15/12/2026)

## Imagem congelada: candidata, não release de produção
- [Download ISO RC6 (ZIP)](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49362990396/artifacts/16796593578).
- SHA-256 da ISO extraída: `6bf88048f1945a53551627b6dac216c0354aa9b1d6291f7b7cc57524a2996ede`.
- [Boot UEFI/Secure Boot](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49362990396): 44/42 s em VM, 10 abas, checksums.
- [Instalação RC6 aprovada](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49380184917): instalação Anaconda, handshake serial, desligamento normal após sync, QCOW2 íntegro, auditoria de 41 arquivos, EFI/BLS e boot sem mídia. Captura 10-after-language-next.ppm revisada visualmente: Keyboard Layout. Não houve criação de usuário, login ou reboot pós-login. A validação física permanece necessária. Não inferir aprovação integral a partir do sucesso do job.

## Antes de apagar Windows (single boot)
1. Backup externo verificado de documentos, dados profissionais, senhas exportadas com segurança e arquivos de trabalho; tenha mídia de recuperação Windows e chave BitLocker, se aplicável. Não envie dados sensíveis ao laboratório.
2. Extraia o ZIP. No PowerShell: `Get-FileHash .\VAIO-Fedora45-KDE-RC6.iso -Algorithm SHA256`. No Linux: `sha256sum VAIO-Fedora45-KDE-RC6.iso`. Compare com o hash acima; se divergir, pare.
3. Grave a ISO (não o ZIP) com Fedora Media Writer, opção imagem personalizada, em pendrive de 8 GB ou maior. Confira destino; ele será apagado. Mantenha UEFI/Secure Boot; não altere firmware.
4. Inicie pelo menu de boot UEFI e escolha testar Live. Confira vídeo interno/externo, Wi-Fi, áudio, teclado ABNT2 (se aplicável), touchpad, suspensão/retorno, bateria e Vulkan AMD real (não llvmpipe).
5. Abra Control Center. Se necessário, como usuário normal, `bash /opt/vaio-gaming-kit/setup.sh --profiles-only` e `~/.local/bin/vaio-control-center`. Sem tuning no primeiro boot. Em Live, arquivos locais podem desaparecer após reinício.
6. Somente após Live e recuperação/backup aprovados, decida se aceita o risco de instalar a candidata no disco principal. Preferência: disco separado. Single boot apaga Windows e dados do disco selecionado; confira modelo/capacidade no Anaconda, desconecte outros discos quando possível. Não use automação de particionamento da CI no hardware físico.
7. Retire pendrive após desligamento/reboot solicitado; finalize idioma, teclado, criação da própria conta e login. Teste reboot e desligamento novamente. Se falhar, não force a instalação nem altere limites de potência.

## Primeiros benchmarks
Perfil Balanced/original, carregador conectado, sem RyzenAdj/overclock/undervolt, sem FG e sem MangoHud inicialmente. Ryzen 7 5825U, DDR4-2133 dual-channel 16 GiB (relatório do usuário), GPU integrada usa RAM compartilhada. 720p/30 FPS para PoE2 é ponto de partida, não promessa; depois 900p/30. Compare três sessões de 120 s, mesma rota e versão. Gamescope/FSR e LSFG 2x só separadamente após baseline estável e confirmação da instalação/licença. MangoHud só se a versão estiver qualificada; backport x86_64 experimental não está homologado para multilib/hardware. GeForce NOW independente: desempenho remoto não mede Vega 8. Use Steam/Proton e software via métodos do kit/oficiais, sem assumir que todos os componentes opcionais estão instalados.

## Entrega de evidências
Use a aba Recursos para diagnóstico e Resource Lab. Salve relatórios em unidade externa no Live e revise antes de compartilhar. Não envie CPU-Z integral, credenciais, números de série, tokens ou registros clínicos. Não há garantia de zero erros físicos. A ISO não foi alterada nesta etapa; o teste físico é o próximo marco.

## Homologação ampliada — repetições (15/12/2026)
A ISO original permanece congelada. Novos trabalhos executados em GitHub-hosted runners, sem acesso ao notebook físico.
- [12 boots independentes](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49538179502): 3 repetições de cada combinação (2 vCPU/4 GiB ou 4 vCPU/6 GiB; UEFI ou Secure Boot), sempre SHA256 exato, 10 abas, firmware isolado e sem disco físico.
- [2 instalações independentes e até 4 sessões gráficas de teste](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49538611393): cada instalação usa QCOW2 descartável, auditoria e desligamento normal. Uma camada overlay separada recebe uma conta de QA/autologin e testa sessão Wayland, 10 abas, diagnóstico local/cloud, duas inicializações e persistência. Essa configuração existe somente na cópia de teste, não na ISO. Não equivale a autenticação por senha nem à criação de usuário no assistente original. O disco original também é iniciado sem mídia, com reconhecimento conservador da tela de teclado antes de tentar navegar. Login normal permanece gate físico/automação futura até evidência real.
- [3 benchmarks sintéticos RC6](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49538271782): reconstrução do kit RC6, Vulkan llvmpipe, launcher sem HUD, backport x86_64 qualificado e captura de 120 s com CSV, saída e parser. Não é benchmark de PoE 1/2 ou da Vega 8; não instala backport na ISO.
- Hardware físico: testar Live e instalado, duas reinicializações, Wi-Fi/Bluetooth, vídeo, áudio, teclado, touchpad, suspensão/retorno, bateria, AMD Vulkan, estabilidade térmica. Não declarar compatibilidade com o notebook por inferência da VM.
- Jogos físicos: três sessões de 120 s por perfil, cena/versão comparáveis, primeiro baseline; registrar CPU/RAM/GPU/temperatura, FPS renderizados e frametime quando HUD qualificado; remoto separado, registrar latência/perdas. Não executar ajustes de potência antes de baseline.
Os novos jobs foram disparados; conclusão deve ser conferida diretamente nos links. Não há garantia de zero erros.

### Primeiro resultado das repetições
Os três benchmarks sintéticos concluíram com sucesso: 119,810 s; 119,807 s; 119,811 s de captura, cada um com saída normal, CSV analisado e resumo gerado. Renderizador llvmpipe/Xvfb, sem medir FPS físico. A matriz de boot e as duas instalações repetidas ainda não estavam concluídas na última consulta.

### Resultados das repetições — segunda revisão
[Relatório atualizado](../reports/2026-12-15-rc6-repeat-qualification.md): 12/12 boots, 3/3 capturas sintéticas, 2 falhas antes da instalação por interferência do diálogo KDE Wallet. Novo reteste usa serviço de sessão, sem alterar ISO. Auditoria estática de drivers específicos iniciada. Login normal e hardware real permanecem pendentes.

### Terceira revisão — instalações e drivers
[Relatório](../reports/2026-12-15-rc6-driver-install-retest.md): duas novas instalações completas, desligamentos normais e 41 hashes em ambas; assistente chegou ao tema claro/escuro. Cinco aliases de drivers presentes no kernel exato. Os dois jobs completos falharam na sessão autologin de teste, não no Anaconda. [Reteste](https://github.com/suicidalhog/Vaio-VM-lab/actions/runs/49586338271) permite reboot de relabeling e usa marcador OOBE apenas em cópia descartável; login normal ainda não verificado. ISO preservada.
