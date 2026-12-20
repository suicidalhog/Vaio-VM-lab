# VAIO OS RC7 — Homologação física e desempenho

Alvo: VAIO VJFE69F11X-B0321H, Ryzen 7 5825U, Radeon integrada, 16 GB RAM.
A homologação física exige o notebook e deve ocorrer após a aprovação da imagem candidata em VM.
Nenhum teste aqui autoriza instalação no SSD interno nem alteração de partições.
Não desative Secure Boot, TPM, criptografia ou proteções do Windows.

## Fase 1: Live USB, sem instalação
- [ ] Conferir SHA-256 da ISO publicada, salvar chave de recuperação do Windows e fazer backup externo verificado.
- [ ] Iniciar pelo menu de boot UEFI com Secure Boot habilitado. Não selecionar instalação.
- [ ] Confirmar que o ambiente Live inicia e o Control Center abre. Conferir diagnóstico.
- [ ] Testar tela nativa 2560×1440 e escalas, brilho, teclado, touchpad e mouse USB.
- [ ] Testar Wi-Fi, Bluetooth, áudio, microfone, câmera, HDMI e portas USB.
- [ ] Confirmar reconhecimento do SSD sem montar, formatar ou gravar nele.
- [ ] Verificar bateria, fonte, temperatura em repouso, ventoinha e suspensão/retorno.
- [ ] Testar desligamento limpo e retorno ao Windows; não alterar firmware.

## Fase 2: desempenho, sem overclock
- Rodar `python3 performance-probe.py` 3 vezes em condições comparáveis, com fonte e perfil equilibrado.
- Registrar mediana e variação SHA256/RAM, RAM disponível, kernel, aceleração, tempo de boot.
- Não comparar números de container/VM com hardware físico como se fossem equivalentes.
- GPU: registrar renderer real e verificar reprodução de vídeo. Após instalação autorizada em unidade de teste, medir FPS e frametime em um cenário repetível (720p/30 e 900p/30); anotar temperaturas e quedas.
- SSD: somente leitura na fase Live. Não usar benchmark de escrita no SSD interno.

## Fase 3: recuperação e atualização — apenas VM ou unidade de teste separada
- Confirmar backup independente, integral, de dados e firmware/EFI; validar restauração.
- Guardar o relatório `kernel-evidence.py capture` antes da atualização.
- Atualizar pelo DNF5 padrão depois de conferir a transação e backup; garantir que o kernel anterior permaneceu.
- Reiniciar e capturar relatório do novo kernel. Selecionar o anterior no GRUB, reiniciar e capturar o terceiro relatório.
- Conferir os três arquivos com `python3 kernel-evidence.py compare antes.json novo.json anterior.json`.
- O validador não modifica o boot, não instala pacotes e não certifica autenticidade dos relatórios.
- Testar depois a criação de usuário no próprio OOBE, senha incorreta, correta, troca de senha e reinicialização.

## Critério
Registrar PASS/FAIL/NOT RUN para cada item. A ausência de falhas numa VM não prova compatibilidade física.
Não usar a RC7 como sistema principal antes da homologação. Não executar testes destrutivos em disco físico.
