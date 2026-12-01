"""
Gera a versão do site para o domínio da Adriana (HostGator).

Como usar (no PowerShell, dentro da pasta do site):
    python preparar_publicacao.py

O que ele faz:
- copia o index.html e as fotos para a pasta "publicar"
- tira a faixa de "Modelo para aprovação" e libera o site para o Google
- troca o endereço da prévia (GitHub) pelo domínio dela
- cria robots.txt, sitemap.xml, favicon.ico e .htaccess
- junta tudo no arquivo site-psicologa-adriana-aires.zip, pronto para subir no cPanel

A prévia do GitHub continua igual: com a faixa e escondida do Google.
"""
import datetime
import pathlib
import re
import shutil
import sys
import zipfile

SITE = "https://www.psicologaadrianaaires.com/"
PREVIA = "https://thallesyy.github.io/adriana-aires/"
PASTA = pathlib.Path(__file__).resolve().parent
SAIDA = PASTA / "publicar"
ZIP = PASTA / "site-psicologa-adriana-aires.zip"
HOJE = datetime.date.today().isoformat()


def trocar(texto, antes, depois, obrigatorio=True):
    if antes not in texto:
        if obrigatorio:
            sys.exit("Não achei este trecho no index.html, confira antes de publicar:\n" + antes)
        return texto
    return texto.replace(antes, depois)


def montar_index():
    html = (PASTA / "index.html").read_text(encoding="utf-8")

    # 1) Libera o site para o Google
    html = trocar(html,
        '  <!-- MODELO: tirar a linha abaixo quando o site for publicado no domínio -->\n'
        '  <meta name="robots" content="noindex, nofollow">\n',
        '  <meta name="robots" content="index, follow, max-image-preview:large">\n'
        f'  <link rel="canonical" href="{SITE}">\n')

    # 2) Tira a faixa de modelo (HTML e CSS)
    html = re.sub(r'\n  <!-- MODELO: apagar esta faixa[^\n]*-->\n  <div class="aviso-modelo">[^\n]*</div>\n', '\n', html)
    html = re.sub(r'\n    /\* Faixa de modelo: apagar ao publicar \*/\n    \.aviso-modelo \{[^\n]*\}\n', '\n', html)

    # 3) Endereço oficial do site
    html = trocar(html, '  <!-- Endereço completo da imagem: trocar pelo domínio quando o site for para a HostGator -->\n', '', obrigatorio=False)
    html = trocar(html, '  <meta property="og:type" content="website">\n',
        '  <meta property="og:type" content="website">\n'
        f'  <meta property="og:url" content="{SITE}">\n'
        '  <meta property="og:site_name" content="Psicóloga Adriana Aires da Silveira">\n')
    html = trocar(html, '    "name": "Psicóloga Adriana Aires da Silveira",\n',
        '    "name": "Psicóloga Adriana Aires da Silveira",\n'
        f'    "@id": "{SITE}#consultorio",\n'
        f'    "url": "{SITE}",\n')
    html = html.replace(PREVIA, SITE)

    # 4) Conferências: nada da prévia pode sobrar
    for proibido in ("noindex", "aviso-modelo", "thallesyy", "Modelo para aprovação"):
        if proibido in html:
            sys.exit(f"Ainda sobrou '{proibido}' no site final. Nada foi gerado.")
    return html


HTACCESS = r"""# Site da psicóloga Adriana Aires da Silveira (hospedagem HostGator)

DirectoryIndex index.html
AddType image/webp .webp

<IfModule mod_rewrite.c>
RewriteEngine On

# 1) Sem "www" vai para "www", que é o endereço oficial.
#    Não mexe na verificação do cadeado (.well-known) nem no cPanel e webmail.
RewriteCond %{REQUEST_URI} !^/\.well-known/ [NC]
RewriteCond %{REQUEST_URI} !^/(cpanel|webmail|whm)(/|$) [NC]
RewriteCond %{HTTP_HOST} ^psicologaadrianaaires\.com$ [NC]
RewriteCond %{HTTPS} =on
RewriteRule ^ https://www.psicologaadrianaaires.com%{REQUEST_URI} [R=301,L,NE]

RewriteCond %{REQUEST_URI} !^/\.well-known/ [NC]
RewriteCond %{REQUEST_URI} !^/(cpanel|webmail|whm)(/|$) [NC]
RewriteCond %{HTTP_HOST} ^psicologaadrianaaires\.com$ [NC]
RewriteRule ^ http://www.psicologaadrianaaires.com%{REQUEST_URI} [R=301,L,NE]

# 2) Páginas do site antigo (Wix) que ainda aparecem no Google
RewriteRule ^blank-1/?$ /#sobre [R=301,L,NE]
RewriteRule ^about-5/?$ /#tcc [R=301,L,NE]
RewriteRule ^blank-5/?$ /#duvidas [R=301,L,NE]

# 3) Qualquer outro endereço que não existe vai para a página inicial
RewriteCond %{REQUEST_URI} !^/\.well-known/ [NC]
RewriteCond %{REQUEST_URI} !^/(cpanel|webmail|whm)(/|$) [NC]
RewriteCond %{REQUEST_FILENAME} !-f
RewriteCond %{REQUEST_FILENAME} !-d
RewriteRule ^ / [R=301,L]
</IfModule>

# Site mais rápido: o navegador guarda fotos e ícones
<IfModule mod_expires.c>
  ExpiresActive On
  ExpiresByType image/webp "access plus 30 days"
  ExpiresByType image/jpeg "access plus 30 days"
  ExpiresByType image/png "access plus 30 days"
  ExpiresByType image/x-icon "access plus 30 days"
  ExpiresByType text/html "access plus 0 seconds"
</IfModule>

<IfModule mod_deflate.c>
  AddOutputFilterByType DEFLATE text/html text/css text/plain text/xml application/xml application/javascript image/svg+xml
</IfModule>

<IfModule mod_headers.c>
  Header always set X-Content-Type-Options "nosniff"
  Header always set Referrer-Policy "strict-origin-when-cross-origin"
  Header always set X-Frame-Options "SAMEORIGIN"
</IfModule>
"""


def main():
    html = montar_index()

    if SAIDA.exists():
        shutil.rmtree(SAIDA)
    (SAIDA / "fotos").mkdir(parents=True)

    (SAIDA / "index.html").write_text(html, encoding="utf-8", newline="\n")

    # Só as fotos que o site usa
    usadas = sorted(set(re.findall(r'fotos/[A-Za-z0-9_.\-]+', html)))
    for caminho in usadas:
        origem = PASTA / caminho
        if not origem.exists():
            sys.exit(f"Falta a foto {caminho}. Nada foi gerado.")
        shutil.copy2(origem, SAIDA / caminho)

    (SAIDA / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {SITE}sitemap.xml\n", encoding="utf-8", newline="\n")

    (SAIDA / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '        xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'
        '  <url>\n'
        f'    <loc>{SITE}</loc>\n'
        f'    <lastmod>{HOJE}</lastmod>\n'
        '    <image:image>\n'
        f'      <image:loc>{SITE}fotos/adriana-840.jpg</image:loc>\n'
        '    </image:image>\n'
        '  </url>\n'
        '</urlset>\n', encoding="utf-8", newline="\n")

    (SAIDA / ".htaccess").write_text(HTACCESS, encoding="utf-8", newline="\n")

    # favicon.ico na raiz (o Google e alguns navegadores procuram ali)
    try:
        from PIL import Image
        icone = Image.open(PASTA / "fotos" / "icone-512.png").convert("RGBA")
        icone.save(SAIDA / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    except Exception as erro:  # sem Pillow o site funciona igual, só sem o .ico
        print("Aviso: não gerei o favicon.ico:", erro)

    # Tudo num zip, com os arquivos na raiz (para extrair direto no public_html)
    if ZIP.exists():
        ZIP.unlink()
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for arquivo in sorted(SAIDA.rglob("*")):
            if arquivo.is_file():
                z.write(arquivo, arquivo.relative_to(SAIDA).as_posix())

    print("Pronto!")
    print("Pasta:", SAIDA)
    print("Zip para subir na HostGator:", ZIP)
    with zipfile.ZipFile(ZIP) as z:
        for nome in z.namelist():
            print("  ", nome)


if __name__ == "__main__":
    main()
