# VAIO OS — Resource Lab / perfil visual leve (RC5)

Objetivo: reduzir trabalho desnecessário no desktop e identificar gargalos reais sem perder o estilo macOS, a compatibilidade de jogos ou segurança. RC5 é uma camada em desenvolvimento sobre RC4, não uma ISO homologada.

## Ajustes implementados

- O Control Center coleta e redesenha a cada 2 s quando a aba inicial está visível. Em outras abas ou minimizado, pausa coleta e desenho, verifica a visibilidade a cada 5/15 s, e mantém a cadência de 2 s durante gravação explícita. O primeiro valor de CPU após a pausa fica indisponível para não misturar intervalos.
- Perfil visual leve opcional: somente blur e contraste do KWin. Preserva tema Breeze, painéis, composição, Wayland, drivers e configurações do sistema. Backup por chave, verificação da gravação, restauração e rollback. A aparência pode ficar menos translúcida. Não há promessa de ganho de FPS.
- Resource Lab: mede MemAvailable, swap em uso, CPU por delta de ticks, pressão PSI CPU/RAM/I/O, utilização AMD quando exposta, bytes de I/O dos dispositivos inteiros e espaço livre na partição raiz. Métricas ausentes ficam nulas. Não estima desgaste ou temperatura do SSD.

## Comparação

Como usuário normal, após setup --profiles-only, execute no diretório do kit instalado:

```bash
python3 resource-lab.py capture --profile baseline --scenario idle --host-tag vaio --display 2560x1440-60 --workload desktop --output before.json
python3 visual-lite.py apply
python3 resource-lab.py capture --profile leve --scenario idle --host-tag vaio --display 2560x1440-60 --workload desktop --output after.json
python3 resource-lab.py compare before.json after.json
python3 visual-lite.py restore
```

Repita três vezes por condição após aquecer/estabilizar a sessão. Mantenha a mesma resolução, frequência, desktop, kernel, energia, aplicações e cenário. Alterne a ordem A/B para reduzir viés de aquecimento. O comparador exige os mesmos rótulos de condições e descarta sessões incompletas; rótulos são declarações do usuário, não sensores. Use etiquetas anônimas, nunca número de série, conta ou nome do PC. Resultados são diferenças descritivas, não prova de causalidade.

## Prioridades no VAIO 16 GB / Vega integrada

1. Medir uso de RAM e pressão real; fechar manualmente navegadores e aplicações não necessárias; preferir uma sessão de navegador com poucas abas. Não matar processos automaticamente.
2. Preservar ZRAM e swap padrão do Fedora até medir pressão; não limpar page cache nem aumentar swap indiscriminadamente.
3. Testar visual leve e efeitos originais. Manter área de trabalho nativa; nos jogos testar 720p/900p com limite estável e FSR, mantendo FG separado. Não desativar compositor Wayland.
4. Medir espaço livre e I/O; revisar downloads/caches pelo gerenciador de armazenamento, sem apagar automaticamente shaders, jogos ou arquivos do usuário. Não desativar TRIM.
5. Usar energia balanceada como referência; testar limites experimentais já existentes só no VAIO correto e com monitoramento. Não alterar BIOS, tensão, clocks GPU ou potência por padrão.
6. GeForce NOW: medir consumo do cliente em separado; FPS remoto não mede a GPU local.

Não são removidos pacotes, serviços, SELinux, firewall ou atualizações. Não usar ajuste de hardware no PC do amigo. A RC4 é a referência bootável até a nova revisão ser validada.
