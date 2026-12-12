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
