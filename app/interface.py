import threading
import tkinter as tk
from collections import deque
from datetime import datetime
from pathlib import Path
from queue import Empty, Queue
from tkinter import filedialog, messagebox, ttk

from app.loteador import Loteador
from app.utils import abrir_no_explorador


BG_APP = "#eef2f7"
BG_SURFACE = "#ffffff"
BG_MUTED = "#f8fafc"
BG_LOG = "#111827"
FG_TEXT = "#172033"
FG_MUTED = "#64748b"
FG_LOG = "#d1d5db"
FG_LOG_ERRO = "#fca5a5"
FG_LOG_OK = "#86efac"
FG_LOG_INFO = "#93c5fd"
FG_LOG_RESUMO = "#c4b5fd"
BORDER = "#dbe3ef"
ACCENT = "#2563eb"
ACCENT_HOVER = "#1d4ed8"
DANGER = "#dc2626"
DANGER_HOVER = "#b91c1c"
SUCCESS = "#15803d"
SUCCESS_HOVER = "#166534"
DISABLED = "#94a3b8"
WARNING = "#f59e0b"

MAX_LOG_LINES = 350


class App:
    """Main application window for the XML batch organizer."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Loteador de XML")
        self.root.geometry("1000x720")
        self.root.minsize(900, 640)
        self.root.configure(bg=BG_APP)
        self._centralizar_janela(1000, 720)

        self.fila: Queue = Queue()
        self.loteador: Loteador | None = None
        self.thread: threading.Thread | None = None
        self.processando = False

        self._caminho_log = ""
        self._caminho_destino = ""
        self._log_linhas: deque[tuple[str, str]] = deque(maxlen=MAX_LOG_LINES)
        self._campos_processamento: list[tk.Widget] = []
        self._metric_labels: dict[str, ttk.Label] = {}

        self.var_origem = tk.StringVar()
        self.var_destino = tk.StringVar()
        self.var_qtd = tk.StringVar(value="950")
        self.var_modo = tk.StringVar(value="copiar")
        self.var_recursivo = tk.BooleanVar(value=False)
        self.var_ordenar = tk.BooleanVar(value=True)
        self.var_copia_rapida = tk.BooleanVar(value=False)

        self._aplicar_estilos()
        self._construir_interface()
        self.var_modo.trace_add("write", self._sincronizar_copia_rapida)
        self._sincronizar_copia_rapida()
        self._iniciar_polling()

    def _centralizar_janela(self, largura: int, altura: int) -> None:
        self.root.update_idletasks()
        x = max((self.root.winfo_screenwidth() - largura) // 2, 0)
        y = max((self.root.winfo_screenheight() - altura) // 2, 0)
        self.root.geometry(f"{largura}x{altura}+{x}+{y}")

    def _aplicar_estilos(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")

        style.configure(".", font=("Segoe UI", 10), background=BG_APP, foreground=FG_TEXT)
        style.configure("TFrame", background=BG_APP)
        style.configure("Surface.TFrame", background=BG_SURFACE)
        style.configure("Muted.TFrame", background=BG_MUTED)
        style.configure("TLabel", background=BG_APP, foreground=FG_TEXT)
        style.configure("Surface.TLabel", background=BG_SURFACE, foreground=FG_TEXT)
        style.configure("Muted.TLabel", background=BG_SURFACE, foreground=FG_MUTED)
        style.configure("Header.TLabel", font=("Segoe UI", 24, "bold"), background=BG_APP, foreground=FG_TEXT)
        style.configure("Subtitle.TLabel", font=("Segoe UI", 11), background=BG_APP, foreground=FG_MUTED)
        style.configure("CardTitle.TLabel", font=("Segoe UI", 11, "bold"), background=BG_SURFACE, foreground=FG_TEXT)
        style.configure("MetricValue.TLabel", font=("Segoe UI", 21, "bold"), background=BG_SURFACE, foreground=FG_TEXT)
        style.configure("MetricName.TLabel", font=("Segoe UI", 9), background=BG_SURFACE, foreground=FG_MUTED)
        style.configure("Status.TLabel", font=("Segoe UI", 10), background=BG_SURFACE, foreground=FG_MUTED)
        style.configure("Summary.TLabel", font=("Segoe UI", 10, "bold"), background=BG_SURFACE, foreground=FG_TEXT)

        style.configure(
            "TEntry",
            fieldbackground="#ffffff",
            foreground=FG_TEXT,
            bordercolor=BORDER,
            lightcolor=BORDER,
            darkcolor=BORDER,
            padding=7,
        )
        style.configure(
            "TSpinbox",
            fieldbackground="#ffffff",
            foreground=FG_TEXT,
            bordercolor=BORDER,
            lightcolor=BORDER,
            darkcolor=BORDER,
            padding=6,
        )
        style.configure("TRadiobutton", background=BG_SURFACE, foreground=FG_TEXT, padding=(0, 5))
        style.configure("TCheckbutton", background=BG_SURFACE, foreground=FG_TEXT, padding=(0, 5))
        style.map("TRadiobutton", background=[("active", BG_SURFACE)])
        style.map("TCheckbutton", background=[("active", BG_SURFACE)])
        style.configure("Vertical.TScrollbar", gripcount=0, background="#334155", troughcolor=BG_LOG)
        style.configure(
            "Modern.Horizontal.TProgressbar",
            thickness=20,
            troughcolor="#e2e8f0",
            background=ACCENT,
            bordercolor="#e2e8f0",
            lightcolor=ACCENT,
            darkcolor=ACCENT,
        )

    def _construir_interface(self) -> None:
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        page = ttk.Frame(self.root, padding=(26, 20, 26, 20))
        page.grid(row=0, column=0, sticky="nsew")
        page.columnconfigure(0, weight=1)
        page.rowconfigure(2, weight=1)

        header = ttk.Frame(page)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text="Loteador de XML", style="Header.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            header,
            text="Separe grandes volumes de XML em lotes automaticamente",
            style="Subtitle.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(3, 0))

        metrics = ttk.Frame(page)
        metrics.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        for col in range(4):
            metrics.columnconfigure(col, weight=1, uniform="metric")

        self._criar_metric_card(metrics, 0, "XMLs encontrados", "0", ACCENT)
        self._criar_metric_card(metrics, 1, "XMLs processados", "0", SUCCESS)
        self._criar_metric_card(metrics, 2, "Lotes criados", "0", "#7c3aed")
        self._criar_metric_card(metrics, 3, "Erros", "0", DANGER)

        body = ttk.Frame(page)
        body.grid(row=2, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(1, weight=1)

        self._construir_card_pastas(body)
        self._construir_card_configuracoes(body)
        self._construir_card_progresso(body)
        self._construir_card_log(body)
        self._construir_card_resumo(body)

    def _criar_card(self, parent: tk.Widget, row: int, column: int, title: str, **grid_options) -> ttk.Frame:
        wrapper = tk.Frame(parent, bg=BORDER, bd=0, highlightthickness=0)
        wrapper.grid(row=row, column=column, sticky=grid_options.pop("sticky", "nsew"), **grid_options)
        wrapper.columnconfigure(0, weight=1)
        wrapper.rowconfigure(0, weight=1)

        card = ttk.Frame(wrapper, style="Surface.TFrame", padding=(18, 15, 18, 16))
        card.grid(row=0, column=0, sticky="nsew", padx=1, pady=1)
        card.columnconfigure(0, weight=1)
        if title:
            ttk.Label(card, text=title, style="CardTitle.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 12))
        return card

    def _criar_metric_card(self, parent: tk.Widget, column: int, name: str, value: str, color: str) -> None:
        card = self._criar_card(parent, 0, column, "", padx=(0 if column == 0 else 10, 0), pady=0)
        card.configure(padding=(16, 13, 16, 13))
        accent = tk.Frame(card, bg=color, width=4, height=52)
        accent.grid(row=0, column=0, rowspan=2, sticky="nsw", padx=(0, 12))
        label_value = ttk.Label(card, text=value, style="MetricValue.TLabel")
        label_value.grid(row=0, column=1, sticky="w")
        ttk.Label(card, text=name, style="MetricName.TLabel").grid(row=1, column=1, sticky="w", pady=(2, 0))
        card.columnconfigure(1, weight=1)
        self._metric_labels[name] = label_value

    def _construir_card_pastas(self, parent: ttk.Frame) -> None:
        card = self._criar_card(parent, 0, 0, "Seleção de pastas", padx=(0, 10), pady=(0, 12))
        card.columnconfigure(1, weight=1)

        ttk.Label(card, text="Pasta de origem", style="Muted.TLabel").grid(row=1, column=0, sticky="w", pady=(0, 5))
        self.entry_origem = ttk.Entry(card, textvariable=self.var_origem)
        self.entry_origem.grid(row=2, column=0, columnspan=2, sticky="ew", padx=(0, 10))
        self.btn_origem = self._criar_botao(card, "Selecionar Origem", self._selecionar_origem, variant="secondary")
        self.btn_origem.grid(row=2, column=2, sticky="ew")

        ttk.Label(card, text="Pasta de destino", style="Muted.TLabel").grid(row=3, column=0, sticky="w", pady=(14, 5))
        self.entry_destino = ttk.Entry(card, textvariable=self.var_destino)
        self.entry_destino.grid(row=4, column=0, columnspan=2, sticky="ew", padx=(0, 10))
        self.btn_destino = self._criar_botao(card, "Selecionar Destino", self._selecionar_destino, variant="secondary")
        self.btn_destino.grid(row=4, column=2, sticky="ew")

        self._campos_processamento.extend([self.entry_origem, self.entry_destino, self.btn_origem, self.btn_destino])

    def _construir_card_configuracoes(self, parent: ttk.Frame) -> None:
        card = self._criar_card(parent, 0, 1, "Configurações do processamento", padx=(10, 0), pady=(0, 12))
        card.columnconfigure(0, weight=1)
        card.columnconfigure(1, weight=1)

        ttk.Label(card, text="Arquivos por pasta", style="Muted.TLabel").grid(row=1, column=0, sticky="w", pady=(0, 5))
        self.spin_qtd = ttk.Spinbox(card, from_=1, to=100000, textvariable=self.var_qtd, width=10)
        self.spin_qtd.grid(row=2, column=0, sticky="w", pady=(0, 12))

        ttk.Label(card, text="Modo", style="Muted.TLabel").grid(row=1, column=1, sticky="w", pady=(0, 5))
        modo_frame = ttk.Frame(card, style="Surface.TFrame")
        modo_frame.grid(row=2, column=1, sticky="w", pady=(0, 12))
        self.radio_copiar = ttk.Radiobutton(modo_frame, text="Copiar", variable=self.var_modo, value="copiar")
        self.radio_mover = ttk.Radiobutton(modo_frame, text="Mover", variable=self.var_modo, value="mover")
        self.radio_copiar.pack(side="left", padx=(0, 18))
        self.radio_mover.pack(side="left")

        checks = ttk.Frame(card, style="Surface.TFrame")
        checks.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(2, 0))
        self.check_recursivo = ttk.Checkbutton(checks, text="Buscar em subpastas", variable=self.var_recursivo)
        self.check_ordenar = ttk.Checkbutton(checks, text="Ordenar por nome", variable=self.var_ordenar)
        self.check_recursivo.pack(side="left", padx=(0, 22))
        self.check_ordenar.pack(side="left")

        self.check_copia_rapida = ttk.Checkbutton(
            card,
            text="Cópia rápida no modo Copiar",
            variable=self.var_copia_rapida,
        )
        self.check_copia_rapida.grid(row=4, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Label(
            card,
            text="Mais rápido, mas não preserva data e metadados originais.",
            style="Status.TLabel",
        ).grid(row=5, column=0, columnspan=2, sticky="w")

        self._campos_processamento.extend(
            [
                self.spin_qtd,
                self.radio_copiar,
                self.radio_mover,
                self.check_recursivo,
                self.check_ordenar,
                self.check_copia_rapida,
            ]
        )

    def _construir_card_progresso(self, parent: ttk.Frame) -> None:
        card = self._criar_card(parent, 1, 0, "Progresso", padx=(0, 10), pady=(0, 12))
        card.columnconfigure(0, weight=1)

        self.label_status = ttk.Label(card, text="Aguardando início...", style="Status.TLabel")
        self.label_status.grid(row=1, column=0, sticky="w", pady=(0, 8))

        progress_wrap = ttk.Frame(card, style="Surface.TFrame")
        progress_wrap.grid(row=2, column=0, sticky="ew")
        progress_wrap.columnconfigure(0, weight=1)
        self.progressbar = ttk.Progressbar(progress_wrap, mode="determinate", maximum=100, style="Modern.Horizontal.TProgressbar")
        self.progressbar.grid(row=0, column=0, sticky="ew")
        self.label_pct = ttk.Label(progress_wrap, text="0%", style="Surface.TLabel")
        self.label_pct.grid(row=0, column=1, sticky="e", padx=(12, 0))

        self.label_progresso = ttk.Label(card, text="Processando 0 de 0 arquivos", style="Status.TLabel")
        self.label_progresso.grid(row=3, column=0, sticky="w", pady=(8, 14))

        self.label_desempenho = ttk.Label(
            card,
            text="Velocidade: 0 arq/s | Decorrido: 00:00 | Restante: --:--",
            style="Status.TLabel",
        )
        self.label_desempenho.grid(row=4, column=0, sticky="w", pady=(0, 14))

        actions = ttk.Frame(card, style="Surface.TFrame")
        actions.grid(row=5, column=0, sticky="ew")
        actions.columnconfigure(0, weight=1)
        self.btn_iniciar = self._criar_botao(actions, "Iniciar Processamento", self._iniciar, variant="primary")
        self.btn_iniciar.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.btn_cancelar = self._criar_botao(actions, "Cancelar", self._cancelar, variant="danger", state="disabled")
        self.btn_cancelar.grid(row=0, column=1, sticky="ew")

    def _construir_card_log(self, parent: ttk.Frame) -> None:
        card = self._criar_card(parent, 1, 1, "Log", padx=(10, 0), pady=(0, 12))
        card.rowconfigure(1, weight=1)
        card.columnconfigure(0, weight=1)

        log_wrap = tk.Frame(card, bg=BG_LOG, bd=0, highlightthickness=0)
        log_wrap.grid(row=1, column=0, sticky="nsew")
        log_wrap.rowconfigure(0, weight=1)
        log_wrap.columnconfigure(0, weight=1)

        self.text_log = tk.Text(
            log_wrap,
            height=11,
            wrap="word",
            font=("Consolas", 9),
            bg=BG_LOG,
            fg=FG_LOG,
            insertbackground="white",
            selectbackground="#334155",
            relief="flat",
            borderwidth=0,
            padx=12,
            pady=10,
            state="disabled",
        )
        scrollbar_v = ttk.Scrollbar(log_wrap, orient="vertical", command=self.text_log.yview, style="Vertical.TScrollbar")
        self.text_log.configure(yscrollcommand=scrollbar_v.set)
        self.text_log.grid(row=0, column=0, sticky="nsew")
        scrollbar_v.grid(row=0, column=1, sticky="ns")

        self.text_log.tag_config("erro", foreground=FG_LOG_ERRO)
        self.text_log.tag_config("ok", foreground=FG_LOG_OK)
        self.text_log.tag_config("info", foreground=FG_LOG_INFO)
        self.text_log.tag_config("resumo", foreground=FG_LOG_RESUMO)

        ttk.Label(
            card,
            text=f"Mostrando os últimos {MAX_LOG_LINES} eventos. O histórico completo fica no CSV.",
            style="Status.TLabel",
        ).grid(row=2, column=0, sticky="w", pady=(9, 0))

    def _construir_card_resumo(self, parent: ttk.Frame) -> None:
        card = self._criar_card(parent, 2, 0, "Resumo final", padx=(0, 0), pady=(0, 0), columnspan=2, sticky="ew")
        card.columnconfigure(0, weight=1)
        self.label_resumo = ttk.Label(card, text="Nenhum processamento realizado ainda.", style="Summary.TLabel")
        self.label_resumo.grid(row=1, column=0, sticky="w")

        actions = ttk.Frame(card, style="Surface.TFrame")
        actions.grid(row=1, column=1, sticky="e", padx=(16, 0))
        self.btn_abrir_destino = self._criar_botao(actions, "Abrir Destino", self._abrir_destino, variant="success", state="disabled")
        self.btn_abrir_destino.pack(side="left", padx=(0, 8))
        self.btn_abrir_log = self._criar_botao(actions, "Abrir Log CSV", self._abrir_log, variant="success", state="disabled")
        self.btn_abrir_log.pack(side="left")

    def _criar_botao(
        self,
        parent: tk.Widget,
        text: str,
        command,
        variant: str = "secondary",
        state: str = "normal",
    ) -> tk.Button:
        colors = {
            "primary": (ACCENT, ACCENT_HOVER, "white"),
            "danger": (DANGER, DANGER_HOVER, "white"),
            "success": (SUCCESS, SUCCESS_HOVER, "white"),
            "secondary": ("#e8eef7", "#dbeafe", FG_TEXT),
        }
        bg, active_bg, fg = colors[variant]
        initial_bg = DISABLED if state == "disabled" else bg
        button = tk.Button(
            parent,
            text=text,
            command=command,
            bg=initial_bg,
            fg=fg,
            activebackground=active_bg,
            activeforeground=fg,
            disabledforeground="#e2e8f0" if variant != "secondary" else "#94a3b8",
            font=("Segoe UI", 10, "bold" if variant in {"primary", "danger"} else "normal"),
            relief="flat",
            bd=0,
            padx=14,
            pady=9,
            cursor="hand2",
            state=state,
        )
        return button

    def _selecionar_origem(self) -> None:
        pasta = filedialog.askdirectory(title="Selecionar Pasta de Origem")
        if pasta:
            self.var_origem.set(pasta)

    def _selecionar_destino(self) -> None:
        pasta = filedialog.askdirectory(title="Selecionar Pasta de Destino")
        if pasta:
            self.var_destino.set(pasta)

    def _sincronizar_copia_rapida(self, *_args) -> None:
        if not hasattr(self, "check_copia_rapida") or self.processando:
            return
        if self.var_modo.get() == "copiar":
            self.check_copia_rapida.config(state="normal")
        else:
            self.var_copia_rapida.set(False)
            self.check_copia_rapida.config(state="disabled")

    def _validar(self) -> bool:
        origem = self.var_origem.get().strip()
        destino = self.var_destino.get().strip()

        if not origem:
            messagebox.showerror("Erro de validação", "Selecione a pasta de origem.")
            return False
        if not Path(origem).is_dir():
            messagebox.showerror("Erro de validação", "A pasta de origem não existe ou não é acessível.")
            return False
        if not destino:
            messagebox.showerror("Erro de validação", "Selecione a pasta de destino.")
            return False

        try:
            qtd = int(self.var_qtd.get())
            if qtd < 1 or qtd > 100_000:
                raise ValueError
        except (ValueError, tk.TclError):
            messagebox.showerror(
                "Erro de validação",
                "Arquivos por pasta deve ser um número inteiro entre 1 e 100.000.",
            )
            return False

        return True

    def _iniciar(self) -> None:
        if not self._validar():
            return

        if self.var_modo.get() == "mover":
            if not messagebox.askyesno(
                "Confirmar modo Mover",
                "Os arquivos serão movidos da pasta de origem para os lotes.\n\n"
                "Isso remove os XMLs da origem. Deseja continuar?",
                icon="warning",
            ):
                return

        self._set_processando(True)
        self._limpar_log()
        self._caminho_log = ""
        self._caminho_destino = ""
        self.label_resumo.config(text="Processamento em andamento...", foreground=FG_TEXT)
        self.progressbar["value"] = 0
        self.label_pct.config(text="0%")
        self.label_progresso.config(text="Processando 0 de 0 arquivos")
        self.label_desempenho.config(text="Velocidade: 0 arq/s | Decorrido: 00:00 | Restante: --:--")
        self.label_status.config(text="Iniciando...")
        self._atualizar_metricas(0, 0, 0, 0)

        while True:
            try:
                self.fila.get_nowait()
            except Empty:
                break

        self.loteador = Loteador(self.fila)
        self.thread = threading.Thread(
            target=self.loteador.processar,
            args=(
                Path(self.var_origem.get().strip()),
                Path(self.var_destino.get().strip()),
                int(self.var_qtd.get()),
                self.var_modo.get(),
                self.var_recursivo.get(),
                self.var_ordenar.get(),
                self.var_copia_rapida.get(),
            ),
            daemon=True,
        )
        self.thread.start()

    def _cancelar(self) -> None:
        if self.loteador:
            self.loteador.cancelar()
        self.btn_cancelar.config(state="disabled", bg=DISABLED)
        self.label_status.config(text="Cancelando... aguarde o arquivo atual terminar.")

    def _set_processando(self, ativo: bool) -> None:
        self.processando = ativo
        estado_campos = "disabled" if ativo else "normal"
        for widget in self._campos_processamento:
            widget.config(state=estado_campos)

        self.btn_iniciar.config(state="disabled" if ativo else "normal", bg=DISABLED if ativo else ACCENT)
        self.btn_cancelar.config(state="normal" if ativo else "disabled", bg=DANGER if ativo else DISABLED)

        if ativo:
            self.btn_abrir_destino.config(state="disabled", bg=DISABLED)
            self.btn_abrir_log.config(state="disabled", bg=DISABLED)
        else:
            if self._caminho_destino:
                self.btn_abrir_destino.config(state="normal", bg=SUCCESS)
            if self._caminho_log:
                self.btn_abrir_log.config(state="normal", bg=SUCCESS)

    def _iniciar_polling(self) -> None:
        self._processar_fila()

    def _processar_fila(self) -> None:
        try:
            for _ in range(200):
                tipo, dados = self.fila.get_nowait()
                self._tratar_mensagem(tipo, dados)
        except Empty:
            pass
        finally:
            self.root.after(100, self._processar_fila)

    def _tratar_mensagem(self, tipo: str, dados) -> None:
        if tipo == "status":
            self.label_status.config(text=dados)

        elif tipo == "total":
            self.label_progresso.config(text=f"Processando 0 de {dados:,} arquivos")
            self._atualizar_metricas(encontrados=dados)

        elif tipo == "progresso":
            atual, total, pct, lote = dados
            self.progressbar["value"] = pct
            self.label_pct.config(text=f"{pct:.1f}%")
            self.label_progresso.config(text=f"Processando {atual:,} de {total:,} arquivos")
            self.label_status.config(text=f"Lote atual: {lote}")
            self._atualizar_metricas(encontrados=total, lotes=self._extrair_numero_lote(lote))

        elif tipo == "metricas":
            encontrados, processados, lotes, erros = dados
            self._atualizar_metricas(encontrados, processados, lotes, erros)

        elif tipo == "desempenho":
            decorrido, velocidade, eta = dados
            self.label_desempenho.config(
                text=(
                    f"Velocidade: {velocidade:,.1f} arq/s | "
                    f"Decorrido: {self._formatar_duracao(decorrido)} | "
                    f"Restante: {self._formatar_duracao(eta)}"
                )
            )

        elif tipo == "log":
            self._adicionar_log(dados, "info")

        elif tipo == "log_erro":
            self._adicionar_log(dados, "erro")
            self._incrementar_erros()

        elif tipo == "erro":
            self._adicionar_log(f"[ERRO] {dados}", "erro")
            messagebox.showerror("Erro", dados)
            self._set_processando(False)

        elif tipo == "erro_fatal":
            self._adicionar_log(f"[ERRO FATAL] {dados}", "erro")
            messagebox.showerror("Erro Inesperado", f"Ocorreu um erro inesperado:\n\n{dados}")
            self._set_processando(False)

        elif tipo == "resumo":
            self._mostrar_resumo(dados)

        elif tipo == "fim":
            self._set_processando(False)

    def _extrair_numero_lote(self, lote: str) -> int:
        try:
            return int(lote.rsplit("_", 1)[1])
        except (IndexError, ValueError, AttributeError):
            return 0

    def _formatar_duracao(self, segundos: float | int) -> str:
        segundos = max(int(segundos), 0)
        horas, resto = divmod(segundos, 3600)
        minutos, segundos = divmod(resto, 60)
        if horas:
            return f"{horas:02d}:{minutos:02d}:{segundos:02d}"
        return f"{minutos:02d}:{segundos:02d}"

    def _atualizar_metricas(
        self,
        encontrados: int | None = None,
        processados: int | None = None,
        lotes: int | None = None,
        erros: int | None = None,
    ) -> None:
        valores = {
            "XMLs encontrados": encontrados,
            "XMLs processados": processados,
            "Lotes criados": lotes,
            "Erros": erros,
        }
        for nome, valor in valores.items():
            if valor is not None:
                self._metric_labels[nome].config(text=f"{valor:,}")

    def _incrementar_erros(self) -> None:
        label = self._metric_labels["Erros"]
        atual = int(label.cget("text").replace(",", "") or "0")
        label.config(text=f"{atual + 1:,}")

    def _adicionar_log(self, msg: str, tag: str = "") -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        self._log_linhas.append((f"[{ts}] {msg}\n", tag))
        self._renderizar_log()

    def _renderizar_log(self) -> None:
        self.text_log.config(state="normal")
        self.text_log.delete("1.0", "end")
        for linha, tag in self._log_linhas:
            pos_inicio = self.text_log.index("end")
            self.text_log.insert("end", linha)
            pos_fim = self.text_log.index("end")
            if tag:
                self.text_log.tag_add(tag, pos_inicio, pos_fim)
        self.text_log.see("end")
        self.text_log.config(state="disabled")

    def _limpar_log(self) -> None:
        self._log_linhas.clear()
        self.text_log.config(state="normal")
        self.text_log.delete("1.0", "end")
        self.text_log.config(state="disabled")

    def _mostrar_resumo(self, resumo: dict) -> None:
        self._caminho_log = resumo.get("caminho_log", "")
        self._caminho_destino = resumo.get("destino", "")
        cancelado = resumo.get("cancelado", False)

        self._atualizar_metricas(
            encontrados=resumo["total_encontrados"],
            processados=resumo["processados"],
            lotes=resumo["lotes"],
            erros=resumo["erros"],
        )

        titulo = "Processamento cancelado" if cancelado else "Processamento finalizado com sucesso"
        linhas = [
            "",
            titulo,
            f"Total encontrado: {resumo['total_encontrados']:,}",
            f"Total processado: {resumo['processados']:,}",
            f"Total de lotes: {resumo['lotes']:,}",
            f"Total de erros: {resumo['erros']:,}",
            f"Tempo total: {self._formatar_duracao(resumo.get('tempo_total', 0))}",
            f"Caminho do log: {self._caminho_log}",
        ]
        self._adicionar_log("\n".join(linhas), "resumo")

        cor = WARNING if cancelado else (DANGER if resumo["erros"] else SUCCESS)
        texto = (
            f"{titulo}. Encontrados: {resumo['total_encontrados']:,} | "
            f"Processados: {resumo['processados']:,} | "
            f"Lotes: {resumo['lotes']:,} | Erros: {resumo['erros']:,} | "
            f"Tempo: {self._formatar_duracao(resumo.get('tempo_total', 0))} | "
            f"Log: {self._caminho_log}"
        )
        self.label_resumo.config(text=texto, foreground=cor, wraplength=680)
        self.label_status.config(text=titulo)

        if not cancelado:
            self.progressbar["value"] = 100
            self.label_pct.config(text="100%")

        if self._caminho_destino:
            self.btn_abrir_destino.config(state="normal", bg=SUCCESS)
        if self._caminho_log:
            self.btn_abrir_log.config(state="normal", bg=SUCCESS)

        messagebox.showinfo(
            "Processamento finalizado",
            f"{titulo}\n\n"
            f"Total encontrado: {resumo['total_encontrados']:,}\n"
            f"Total processado: {resumo['processados']:,}\n"
            f"Total de lotes: {resumo['lotes']:,}\n"
            f"Total de erros: {resumo['erros']:,}\n\n"
            f"Tempo total: {self._formatar_duracao(resumo.get('tempo_total', 0))}\n\n"
            f"Log CSV:\n{self._caminho_log}",
        )

    def _abrir_destino(self) -> None:
        if self._caminho_destino:
            abrir_no_explorador(self._caminho_destino)

    def _abrir_log(self) -> None:
        if self._caminho_log:
            abrir_no_explorador(self._caminho_log)
