# VAIO VM Lab — RC2

Laboratório de validação do VAIO Fedora Gaming Kit (Ryzen 7 5825U, Radeon Vega 8).

## Executar a validação

1. Envie o arquivo original `VAIO_VM_Lab_RC2.zip` para a raiz deste repositório (não é necessário extrair).
2. Abra a aba **Actions** e selecione **Fedora 45 - VAIO software validation**. O envio do ZIP também deve disparar o workflow automaticamente.
3. Após a execução, consulte o artefato `vaio-fedora45-software-evidence`.

SHA256 do ZIP original: `ca8b7924fbd8129a3661373bf304968acb4f798936be961e7a1d20fa6cbfdbd0`.

O laboratório valida o software em um contêiner Fedora sobre runner Ubuntu, não simula a GPU Vega 8. Não inclui benchmarks reais de PoE, compilação da ISO ou testes físicos de TDP. Não publique relatórios pessoais, credenciais Steam ou dados privados: este repositório é público.
