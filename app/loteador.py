import shutil
import threading
import csv
import time
from pathlib import Path
from queue import Queue
from datetime import datetime

from app.utils import gerar_nome_unico, formatar_nome_lote, timestamp_agora


class Loteador:
    """Handles the XML file batch-distribution logic in a background thread."""

    def __init__(self, fila: Queue):
        self.fila = fila
        self._cancelar = threading.Event()

    def cancelar(self) -> None:
        """Signals the processing thread to stop at the next safe checkpoint."""
        self._cancelar.set()

    def processar(
        self,
        origem: Path,
        destino: Path,
        qtd_por_lote: int,
        modo: str,
        recursivo: bool,
        ordenar: bool,
        copia_rapida: bool = False,
    ) -> None:
        """Main entry point — runs inside a daemon thread."""
        try:
            self._cancelar.clear()
            self._enviar("status", "Buscando arquivos XML...")

            arquivos = self._encontrar_xmls(origem, recursivo)

            if not arquivos:
                self._enviar("erro", "Nenhum arquivo XML encontrado na pasta de origem.")
                return

            if ordenar:
                self._enviar("status", "Ordenando arquivos por nome...")
                arquivos.sort(key=lambda p: p.name.lower())

            total = len(arquivos)
            self._enviar("total", total)
            self._enviar("log", f"Total de XMLs encontrados: {total:,}")
            if modo == "copiar" and copia_rapida:
                self._enviar("log", "Cópia rápida ativada: metadados dos arquivos não serão preservados.")
            self._enviar("status", f"Iniciando processamento de {total:,} arquivos...")

            destino.mkdir(parents=True, exist_ok=True)
            pasta_logs = destino / "logs"
            pasta_logs.mkdir(parents=True, exist_ok=True)

            nome_log = f"log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            caminho_log = pasta_logs / nome_log

            processados = 0
            erros = 0
            lote_atual = 0
            indice_no_lote = qtd_por_lote  # triggers new batch creation on first file
            pasta_lote = None
            nome_lote = ""
            inicio = time.perf_counter()

            arquivo_log = open(caminho_log, "w", newline="", encoding="utf-8")
            campos = [
                "data_hora",
                "caminho_original",
                "novo_caminho",
                "lote",
                "modo",
                "status",
                "erro",
            ]
            escritor = csv.DictWriter(arquivo_log, fieldnames=campos)
            escritor.writeheader()

            try:
                for i, arquivo in enumerate(arquivos):
                    if self._cancelar.is_set():
                        self._enviar("log", "Processamento cancelado pelo usuário.")
                        break

                    # Start a new batch folder when the current one is full
                    if indice_no_lote >= qtd_por_lote:
                        lote_atual += 1
                        indice_no_lote = 0
                        nome_lote = formatar_nome_lote(lote_atual)
                        pasta_lote = destino / nome_lote
                        pasta_lote.mkdir(parents=True, exist_ok=True)
                        self._enviar("log", f"Iniciando {nome_lote}...")

                    caminho_destino = gerar_nome_unico(pasta_lote, arquivo.name)
                    status = "ok"
                    erro_msg = ""

                    try:
                        if modo == "copiar":
                            if copia_rapida:
                                shutil.copyfile(str(arquivo), str(caminho_destino))
                            else:
                                shutil.copy2(str(arquivo), str(caminho_destino))
                        else:
                            shutil.move(str(arquivo), str(caminho_destino))
                        processados += 1
                        indice_no_lote += 1
                    except Exception as exc:
                        status = "erro"
                        erro_msg = str(exc)
                        erros += 1
                        self._enviar("log_erro", f"ERRO ao processar '{arquivo.name}': {erro_msg}")

                    escritor.writerow(
                        {
                            "data_hora": timestamp_agora(),
                            "caminho_original": str(arquivo),
                            "novo_caminho": str(caminho_destino) if status == "ok" else "",
                            "lote": nome_lote,
                            "modo": modo,
                            "status": status,
                            "erro": erro_msg,
                        }
                    )

                    # Send progress update every 50 files to keep the UI responsive
                    if (i + 1) % 50 == 0 or i + 1 == total:
                        pct = (i + 1) / total * 100
                        decorrido = max(time.perf_counter() - inicio, 0.001)
                        velocidade = (i + 1) / decorrido
                        restantes = total - (i + 1)
                        eta = restantes / velocidade if velocidade > 0 else 0
                        self._enviar("progresso", (i + 1, total, pct, nome_lote))
                        self._enviar("metricas", (total, processados, lote_atual, erros))
                        self._enviar("desempenho", (decorrido, velocidade, eta))

                    # Write a log line every 500 files
                    if (i + 1) % 500 == 0:
                        pct = (i + 1) / total * 100
                        self._enviar("log", f"Processados: {i+1:,}/{total:,} ({pct:.1f}%)")

            finally:
                arquivo_log.close()

            resumo = {
                "total_encontrados": total,
                "processados": processados,
                "lotes": lote_atual,
                "erros": erros,
                "tempo_total": time.perf_counter() - inicio,
                "caminho_log": str(caminho_log),
                "destino": str(destino),
                "cancelado": self._cancelar.is_set(),
            }
            self._enviar("resumo", resumo)

        except Exception as exc:
            self._enviar("erro_fatal", str(exc))
        finally:
            self._enviar("fim", None)

    def _encontrar_xmls(self, origem: Path, recursivo: bool) -> list:
        """Returns a list of XML files, optionally searching subdirectories."""
        if recursivo:
            return [
                p
                for p in origem.rglob("*")
                if p.is_file() and p.suffix.lower() == ".xml"
            ]
        return [
            p
            for p in origem.glob("*")
            if p.is_file() and p.suffix.lower() == ".xml"
        ]

    def _enviar(self, tipo: str, dados) -> None:
        """Thread-safe message dispatch to the UI queue."""
        self.fila.put((tipo, dados))
