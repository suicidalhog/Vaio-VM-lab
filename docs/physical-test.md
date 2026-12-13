# VAIO OS — entrega para teste físico RC2

**Candidata de testes, não release final.** A ISO Fedora 45 KDE foi compilada e passou pelo boot UEFI nativo em QEMU/KVM, com teste das oito abas do Control Center. Não foi instalada e reinicializada em disco real, e não se deve presumir estabilidade de todos os jogos. Não formate o computador principal para testar.

## 1. Antes de começar

- Use um PC x86_64 compatível, com backup externo e pendrive de 8 GB ou mais. Preferencialmente use um computador de testes. Não use a mídia no computador de produção sem autorização do dono.
- Faça o download do artefato de entrega e extraia o ZIP. Na pasta da ISO, execute `sha256sum -c SHA256SUMS`. Não prossiga se falhar.
- Grave a ISO com Fedora Media Writer em **imagem personalizada**, conferindo que o destino é o pendrive correto. A gravação apaga o conteúdo do pendrive. Não use comandos dd em discos desconhecidos.
- Inicialize pelo menu UEFI do PC. Mantenha Secure Boot conforme a política do dono; se o boot falhar, registre o erro, não desabilite proteções para forçar aprovação.
- Escolha testar o ambiente Live, não instalar. Verifique vídeo, Wi-Fi, áudio, teclado, touchpad, suspensão e retorno. Se o Live falhar, retire o USB e reinicie no sistema anterior.

## 2. Diagnóstico no Live

Copie a pasta toolkit do artefato para um armazenamento separado que sobreviva ao reboot. Abra Konsole nessa pasta, como usuário normal:

```bash
python3 physical-qa.py --phase live --output ./evidence-live
```

Preencha o checklist.csv com PASS/FAIL/SKIP e notas. O script não modifica discos, BIOS, frequência, energia, contas ou rede. Não confunda disponibilidade de pacote com teste de execução. A coleta não executa benchmarks. Revise os dados antes de enviar.

Para testar o Control Center, abra o atalho VAIO Gaming Kit ou execute:

```bash
bash /opt/vaio-gaming-kit/setup.sh --profiles-only
~/.local/bin/vaio-control-center
```

Teste todas as abas, aplique e restaure o tema macOS somente se desejar. No Live, as alterações normalmente não sobrevivem à reinicialização. Não execute ações de tuning, RyzenAdj, underclock ou debloat no PC de outra pessoa: o hardware pode não ser o VAIO.

## 3. Instalação opcional após Live aprovado

Só com autorização explícita do dono, backup verificado e disco exclusivo descartável. Idealmente desconecte os discos que guardam os dados do sistema atual. Abra Anaconda pela área de trabalho, confira modelo, capacidade e destino, e instale apenas no disco de teste. Não selecione apagar o disco principal. Retire o pendrive ao reiniciar, confirme boot pelo disco instalado e login KDE.

No Fedora instalado, rode novamente o coletor com `--phase installed --output ./evidence-installed`. O arquivo README do kit continua em /opt/vaio-gaming-kit. Execute o verificador pós-instalação apenas como usuário normal. O setup --profiles-only copia arquivos do kit para sua pasta pessoal; o setup completo solicita autorização para instalar pacotes, RPM Fusion e Steam. Não use tuning no hardware do amigo.

## 4. Gaming: ordem segura

1. Atualize o Fedora pelo método oficial. Instale Steam via setup completo se desejar e entre com a própria conta; nunca publique credenciais ou tokens.
2. Instale PoE 1/2 e escolha Proton oficial inicialmente. Teste um jogo com opções de inicialização vazias. O jogo define resolução e limite de FPS no perfil básico.
3. Compare Gamescope FSR sem overlay. Exemplo: `gamescope -w 1280 -h 720 -W 1920 -H 1080 -F fsr -f -- %command%`. Use resolução de saída compatível com o monitor. Não force essa configuração se a GPU for diferente.
4. Lossless Scaling/LSFG-VK: opcional, exige licença Steam própria, dependências e instalação do projeto oficial. Valide versão e leia as instruções do kit; não compartilhe a licença do proprietário.
5. **MangoHud:** o RPM 0.8.3 RC1 testado abortou ao mostrar o resumo. Não inicie logging nessa versão. Os launchers originais do RC2 usam MangoHud automaticamente; não use esses launchers enquanto a estabilidade não for confirmada em pacote atualizado. O utilitário launch-safe.sh fornece perfis sem MangoHud. Não instale builds não qualificadas.
6. Depois da qualificação do MangoHud, compare 3 sessões de 120 s por cenário e perfil, mantendo resolução, mapa/rota, versão do jogo, Proton e driver comparáveis. Não misture FPS de saída LSFG com FPS renderizados. Mantenha os limites originais do hardware.

## 5. GeForce NOW

O proprietário já possui assinatura; o amigo não precisa de acesso à conta dele. Use o login oficial no próprio dispositivo, com MFA. O teste cloud é independente de qualquer benchmark da GPU local. Leia poe-cloud-lab.md e use cloud-benchmark.py com observações reais; não envie credenciais, cookies ou tokens. Não se executou uma sessão de gameplay pela CI.

## 6. Enviar resultados

Envie ao proprietário os ZIPs de evidence-live e evidence-installed (se houver), com checklist preenchido e sintomas observados. Inclua capturas de erros sem dados pessoais. Opcionalmente, envie CSVs de benchmarks de sessões estáveis, revisados. A ISO e os arquivos de instalação não são necessários no relatório. Se um teste falhar, não tente aumentar potência ou desabilitar segurança; registre o erro.

**O que está aprovado:** boot UEFI Live em VM, payload, instalação de ferramentas livres, testes de código e interface, benchmarks sintéticos, leitura de CSV real.
**O que permanece pendente:** instalação/reboot físico, compatibilidade específica do PC, personalização KDE real, estabilidade do MangoHud corrigido, LSFG/PoE na GPU física e medições cloud reais. Secure Boot tem evidência positiva no log da VM, com revalidação automatizada em curso.

## Apêndice — perfis seguros de smoke test

Na pasta toolkit, como usuário normal:
```bash
mkdir -p "$HOME/.local/bin"
install -m 700 launch-safe.sh "$HOME/.local/bin/vaio-smoke"
```
Nas opções de inicialização Steam, escolha apenas um dos exemplos:
```text
bash "$HOME/.local/bin/vaio-smoke" poe2 baseline -- %command%
bash "$HOME/.local/bin/vaio-smoke" poe2 fsr -- %command%
bash "$HOME/.local/bin/vaio-smoke" poe1 game-mode -- %command%
```
Perfis aceitos: baseline, game-mode, fsr, fsr-native, fg2-50, fg2-75, fg3-50. Para FG, execute previamente healthcheck e validate do LSFG-VK, instale Lossless Scaling com sua própria licença e verifique a versão. Teste FG 2x inicialmente. O launcher verifica a presença do CLI e do perfil, mas isso não prova que a camada esteja ativa; confirme visualmente ou por logs próprios do LSFG. Para reverter, apague as opções de inicialização Steam. Estes perfis não produzem CSV do MangoHud e não podem fundamentar recomendações quantitativas.
