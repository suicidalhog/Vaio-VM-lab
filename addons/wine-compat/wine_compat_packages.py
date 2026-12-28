"""
Addon de compatibilidade Windows (.exe) para o VAIO OS.

Status: NÃO MERGEADO, NÃO TESTADO. Eu não consegui ler o ci/prepare-kiwi.py real
(o fetch ao GitHub ficou com limite de taxa durante esta sessão), então este
arquivo é um módulo independente para você importar/mesclar manualmente, e não
um diff verificado contra o script real. Veja INTEGRATION.md para o passo a passo.

Cobre os itens 91-96 da seção 10 do checklist (compatibilidade geral com
.exe/.msi fora do Steam/Proton, que já é tratado pelo item 39 existente).
"""

# Pacotes RPM para a stack Wine de uso geral (item 91).
# Nomes conferidos contra o RPM Fusion / repos padrão do Fedora 45 em dez/2026;
# confirme a disponibilidade exata no momento da composição (dnf repoquery).
WINE_COMPAT_PACKAGES = [
    "wine",
    "wine-staging",          # pode exigir repo rpmfusion ou COPR, conferir antes de compor
    "winetricks",
    "dxvk",                  # se não houver RPM, instalar via winetricks dentro do prefixo
    "vkd3d-proton",
    "cabextract",            # usado pelo winetricks para extrair .cab de alguns redistribuíveis
    "p7zip",
    "p7zip-plugins",
]

# Bottles via Flatpak é o caminho mais estável no Fedora (item 92).
# Alternativa: RPM da COPR com frontend próprio, mas exige acompanhar atualizações manualmente.
FLATPAK_REMOTES = [
    ("flathub", "https://flathub.org/repo/flathub.flatpakrepo"),
]
FLATPAK_APPS = [
    "com.usebottles.bottles",
]

# Diretório do kit, seguindo o padrão já usado pelo item 25 (/opt/vaio-gaming-kit).
WINE_COMPAT_KIT_SUBDIR = "wine-compat"


def kiwi_packages_block(group_name: str = "vaio-wine-compat") -> str:
    """Gera o fragmento XML de pacotes no formato esperado por uma definição KIWI
    (config.kiwi / Fedora.kiwi), para inserir dentro de <packages type="image">
    ou em um <packages type="image" profiles="..."> próprio, conforme o padrão
    que ci/compose-rc6.sh já usa para o perfil KDE-Desktop-Live.

    NÃO aplicado automaticamente: cole o resultado dentro da definição KIWI real,
    no lugar indicado pelo item 25 do checklist (onde entram os pacotes do kit).
    """
    lines = [f'<packages type="image" profiles="{group_name}">']
    for pkg in WINE_COMPAT_PACKAGES:
        lines.append(f'    <package name="{pkg}"/>')
    lines.append("</packages>")
    return "\n".join(lines)


def postinstall_script_snippet() -> str:
    """Trecho de shell para o script de pós-instalação do KIWI (config.sh ou
    equivalente), habilitando o Flathub e instalando o Bottles. Igual aos
    pacotes acima, mesclar manualmente no script real do projeto."""
    remotes = "\n".join(
        f"flatpak remote-add --if-not-exists {name} {url}" for name, url in FLATPAK_REMOTES
    )
    apps = "\n".join(f"flatpak install -y --noninteractive flathub {app}" for app in FLATPAK_APPS)
    return (
        "# --- Addon: compatibilidade Windows (.exe) — item 92 ---\n"
        f"{remotes}\n"
        f"{apps}\n"
        "# --- fim addon ---\n"
    )


if __name__ == "__main__":
    print(kiwi_packages_block())
    print()
    print(postinstall_script_snippet())
