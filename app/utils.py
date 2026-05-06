from pathlib import Path
from datetime import datetime
import os
import subprocess


def gerar_nome_unico(destino: Path, nome_original: str) -> Path:
    """Returns a unique file path inside destino, appending _1, _2, etc. on collision."""
    alvo = destino / nome_original
    if not alvo.exists():
        return alvo

    stem = Path(nome_original).stem
    suffix = Path(nome_original).suffix
    contador = 1
    while True:
        novo_nome = f"{stem}_{contador}{suffix}"
        alvo = destino / novo_nome
        if not alvo.exists():
            return alvo
        contador += 1


def formatar_nome_lote(numero: int) -> str:
    """Returns a zero-padded batch folder name like lote_001."""
    return f"lote_{numero:03d}"


def timestamp_agora() -> str:
    """Returns current date and time as a formatted string."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def abrir_no_explorador(caminho: str) -> None:
    """Opens a file or folder in Windows Explorer."""
    try:
        os.startfile(caminho)
    except Exception:
        try:
            subprocess.Popen(["explorer", caminho])
        except Exception:
            pass
