# Laboratório PoE cloud / local

GeForce NOW Powered by ABYA no Brasil: https://abya.com/gfn/pt-BR
NVIDIA Android: https://play.google.com/store/apps/details?id=com.nvidia.geforcenow
Requisitos: https://www.nvidia.com/en-us/geforce-now/system-reqs/
PoE2 no catálogo global NVIDIA com Steam: https://www.nvidia.com/en-in/geforce/news/atomic-heart-the-cube-exodus-demo-geforce-rtx-geforce-now-rtx-spark-dlss/

Verifique PoE1 e PoE2 na biblioteca regional ABYA e o plano antes de iniciar. O usuário faz o login oficial e MFA no próprio dispositivo; nunca coloque senha, cookie, token Steam ou código MFA no GitHub. Não há sessão GFN aberta pelo CI.

## Matriz

- Cloud Android e cloud Fedora: mesmo plano, região, jogo, cenário, resolução, limite de FPS e rede sempre que possível. Começar em 720p/60 e 1080p/60 quando o plano/dispositivo permitir.
- Em cada combinação: três sessões de pelo menos 120 s após aquecimento, anotar a cada 30 s as métricas realmente disponíveis no painel do serviço. Registrar separadamente FPS do jogo no servidor (quando visível), FPS do stream, RTT de rede, perdas, bitrate e decode. Campos indisponíveis ficam vazios. Anotar travamentos, filas e compressão visual em diário separado.
- Cenários: cidade/hideout, campanha e mapa com combate, manualmente e sem automação do jogo. Repetir a mesma rota/condições na medida do possível; mapas aleatórios não são perfeitamente equivalentes.
- Local no VAIO: mesmos cenários, registrar MangoHud (apenas versão qualificada), FPS base, 1% low amostral, P99, sensores, uso de RAM, FSR e LSFG separados. Não comparar FPS de stream como se fossem FPS renderizados localmente.
- Cloud não executa LSFG-VK do VAIO dentro do servidor. Não demonstra o desempenho da Vega 8, driver RADV, Proton ou tuning local. RTT não é latência total de entrada.

## Coleta e análise

```bash
python3 ci/cloud-benchmark.py --template cloud-observations.csv
# Preencha com medições observadas; nunca invente valores.
python3 ci/cloud-benchmark.py cloud-observations.csv --output cloud-report.json
```

O analisador só agrupa sessões com condições iguais; exige pelo menos três sessões com 120 s e cinco amostras para comparar uma métrica. As medianas são descritivas e não inferem FPS local. O arquivo de entrada é local e não deve conter dados identificáveis. Testes automatizados usam apenas dados fictícios.
