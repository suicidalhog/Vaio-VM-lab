# Como mesclar este addon no VAIO OS

**Importante:** eu não consegui ler `ci/prepare-kiwi.py` nem `ci/compose-rc6.sh` diretamente
(o fetch ao GitHub atingiu limite de taxa durante esta sessão, e eu ainda não tenho acesso
de leitura/escrita configurado ao repositório). Tudo abaixo é um addon pronto para mesclar
manualmente — ou para eu mesclar, se você me der acesso ao repositório —, não um diff
verificado contra o código real.

## Passo a passo manual

1. **Pacotes** — Copie o conteúdo de `kiwi_packages_block()` (rode
   `python3 wine_compat_packages.py` para ver a saída) para dentro da definição KIWI
   usada pelo perfil `KDE-Desktop-Live` (o arquivo que `ci/compose-rc6.sh` referencia,
   perto de onde os pacotes do item 38 — Mesa Vulkan, Gamescope, GameMode — já entram).
2. **Flathub + Bottles** — Cole a saída de `postinstall_script_snippet()` no script de
   pós-instalação do KIWI (`config.sh` ou equivalente), no mesmo lugar onde o Steam
   do item 39 é configurado.
3. **Arquivos do kit** — Acrescente as duas linhas de `install-files-wine-addon.txt`
   ao `install-files.txt` existente (`ci/prepare-kiwi.py` lê esse arquivo, conforme
   o item 25 do checklist).
4. **Integração KDE** — `vaio-open-with-wine.desktop` vai para
   `/usr/share/kservices5/ServiceMenus/` dentro da imagem, dando a opção "Abrir com
   Wine" / "Abrir com Bottles" ao clicar com o botão direito em um `.exe`/`.msi`
   no Dolphin.
5. **Testar** (item 96 do checklist) — Depois de compor uma ISO com o addon, abra um
   `.exe` simples (ex.: instalador do 7-Zip) em VM e registre o resultado no mesmo
   formato dos relatórios em `reports/`.

## Para eu aplicar isso direto no repositório

Preciso conseguir ler e escrever no `github.com/suicidalhog/Vaio-VM-lab`. Como o
conector de GitHub não está disponível no seu workspace (confirmado nos prints),
a via mais direta é você rodar isso localmente ou pelo Claude Code autenticado com
`gh auth login` na sua máquina — nesse caso eu posso preparar o commit/branch e você
só revisa e dá push.
