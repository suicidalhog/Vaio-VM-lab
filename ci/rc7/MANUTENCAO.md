# VAIO OS RC7 · Manutenção e recuperação

A sessão Live serve para experimentar o sistema. Evite gravar no SSD interno.
No menu de aplicativos, abra **VAIO Gaming Kit**. A primeira configuração
copia os perfis para sua pasta pessoal. Responda **N** para dispensar pacotes
opcionais. Abra **VAIO Control Center → Manutenção**. Cada ação usa uma
janela do Konsole. Feche a janela ao terminar para liberar a próxima ação.

## Conferir o sistema

**Ver diagnóstico** verifica o ambiente local. Um resultado falso indica
um requisito pendente ou uma verificação inconclusiva. No Live, o bloqueio
da atualização é esperado. A consulta de pacotes e as atualizações exigem
acesso aos repositórios. Os pontos locais e a conferência do kit funcionam
sem rede. Mantenha o Secure Boot habilitado.

## Recuperar as preferências

1. Feche as configurações do sistema e o editor de perfis. Crie um ponto
   antes de alterar a aparência. Anote os 12 primeiros caracteres do ID.
2. Use **Listar pontos** para conferir a data, o ID e a integridade.
3. Em **Restaurar ponto**, informe o ID e revise cada arquivo. Se um arquivo
   estava ausente no ponto, ele será removido. Digite RESTAURAR para confirmar.
4. O painel grava uma cópia do estado anterior antes da primeira alteração.
   Encerre a sessão e entre novamente para recarregar o KDE. Para desfazer,
   restaure a cópia que o painel acabou de criar.

Os pontos ficam em `~/.local/state/vaio-rc7/checkpoints/`. Eles contêm
`kdeglobals`, `plasmarc`, `plasmashellrc`, `plasma-org.kde.plasma.desktop-appletsrc`,
`kwinrc` e o `profiles.toml` do kit. Trate-os como privados. Eles não incluem
arquivos pessoais, o sistema, pacotes, partidas salvas ou a partição do Windows.
Ao desligar o Live sem persistência, as alterações da sessão são perdidas.

## Antes de atualizar

Faça backup externo e confira a restauração de uma amostra. Guarde a mídia
de recuperação e as chaves de criptografia fora do computador. Conecte a fonte.
Use **Consultar atualizações** e depois **Revisar atualização**. O diagnóstico
precisa passar. Digite ATUALIZAR para criar um ponto e abrir a revisão do DNF5.
Confira a lista de pacotes antes de aceitar. Reinicie pelo menu ao terminar.
Se o novo kernel falhar, escolha a entrada anterior no GRUB, se disponível.
Um ponto do painel não desfaz a atualização. Se os dois kernels falharem,
inicie a mídia Live e preserve os dados antes de considerar uma reinstalação.
