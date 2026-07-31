"""
Gera ícones PNG para cada banco de dados.
Usa apenas texto ASCII para compatibilidade total com Windows.
"""
import base64
import io
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("Pillow necessário: pip install Pillow")
    exit(1)

TAMANHO = 128
MARGEM = 6

# (nome, cor_fundo, texto, cor_texto, cor_borda)
BANCOS = [
    ("PostgreSQL", "#336791", "PG",  "#FFFFFF", "#1E3F5A"),
    ("MySQL",      "#00758F", "My",  "#FFFFFF", "#004D5A"),
    ("SQLite",     "#003B57", "Lt",  "#FFFFFF", "#001F2E"),
    ("SQL Server", "#CC2927", "SS",  "#FFFFFF", "#8B1A19"),
    ("Oracle",     "#C74634", "Or",  "#FFFFFF", "#8B2E24"),
]


def gerar_icone(cor_fundo: str, texto: str, cor_texto: str, cor_borda: str) -> bytes:
    """Gera um ícone circular com borda e texto centralizado."""
    img = Image.new("RGBA", (TAMANHO, TAMANHO), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Borda externa
    draw.ellipse([0, 0, TAMANHO - 1, TAMANHO - 1], fill=cor_borda)

    # Círculo interno
    draw.ellipse([MARGEM, MARGEM, TAMANHO - MARGEM, TAMANHO - MARGEM], fill=cor_fundo)

    # Texto - tenta fontes que existem no Windows
    font = None
    fonte_tamanho = TAMANHO // 3
    for nome_fonte in ["arialbd.ttf", "arial.ttf", "segoeui.ttf", "tahoma.ttf", "calibri.ttf"]:
        try:
            font = ImageFont.truetype(nome_fonte, fonte_tamanho)
            break
        except OSError:
            continue
    if font is None:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), texto, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x = (TAMANHO - tw) // 2
    y = (TAMANHO - th) // 2 - 2
    draw.text((x, y), texto, fill=cor_texto, font=font)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def main() -> None:
    saida = Path(__file__).resolve().parent / "icons"
    saida.mkdir(exist_ok=True)

    for nome, cor, texto, cor_txt, cor_borda in BANCOS:
        dados = gerar_icone(cor, texto, cor_txt, cor_borda)
        caminho = saida / f"{nome.lower().replace(' ', '_')}.png"
        caminho.write_bytes(dados)
        b64 = base64.b64encode(dados).decode()
        print(f'    "{nome}": "{b64}",')
        print()


if __name__ == "__main__":
    main()
