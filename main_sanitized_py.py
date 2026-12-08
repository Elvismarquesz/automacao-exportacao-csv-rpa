import threading
import time
from datetime import datetime
import tkinter as tk
from tkinter import messagebox
import keyboard
import pyautogui
import pyperclip

# ==============================================================================
# Projeto : Automação de Exportação CSV (Exemplo Genérico)
# Autor   : Elvis Marques
# Versão  : 1.0
# ==============================================================================

__author__ = "Elvis Marques"
__version__ = "1.0"

pyautogui.FAILSAFE = False

CLIENTES_DISPONIVEIS = [
    "CLIENTE_A",
    "CLIENTE_B",
    "CLIENTE_C",
    "CLIENTE_D",
]

# Caminho de destino configurável para exportação dos arquivos CSV
CAMINHO_DESTINO_TSCLIENT = r"C:\Exportacoes\CSV\Destino"

SQL_TEMPLATE = """SELECT
    TO_CHAR(REG.DT_REFERENCIA, 'YYYY/MM') AS COMPETENCIA,
    TO_DATE(REG.DT_REFERENCIA) AS DATA_REFERENCIA,
    REG.ID_REGISTRO AS PROTOCOLO,
    CLI.COD_CLIENTE,
    CLI.NOME_CLIENTE,
    PLN.DESCRICAO AS PLANO,
    SUM(ITEM.VALOR) AS TOTAL,
    CASE
        WHEN SUM(ITEM.VALOR) <= 200 THEN 1
        WHEN SUM(ITEM.VALOR) <= 1000 THEN 2
        ELSE 3
    END AS PESO
FROM
    TAB_REGISTROS REG
    INNER JOIN TAB_ITENS ITEM ON ITEM.ID_REGISTRO = REG.ID_REGISTRO
    INNER JOIN TAB_CLIENTES CLI ON CLI.COD_CLIENTE = REG.COD_CLIENTE
    LEFT JOIN TAB_PLANOS PLN ON PLN.COD_PLANO = CLI.COD_PLANO
WHERE
    TO_CHAR(REG.DT_REFERENCIA, 'YYYY/MM') = '{COMPETENCIA}'
    AND REG.STATUS_REGISTRO = 'ABERTO'
GROUP BY
    TO_CHAR(REG.DT_REFERENCIA, 'YYYY/MM'),
    TO_DATE(REG.DT_REFERENCIA),
    REG.ID_REGISTRO,
    CLI.COD_CLIENTE,
    CLI.NOME_CLIENTE,
    PLN.DESCRICAO
ORDER BY
    PESO,
    DATA_REFERENCIA,
    PROTOCOLO"""

# --- COORDENADAS DO MONITOR SECUNDÁRIO (AJUSTE CONFORME SUA RESOLUÇÃO) ---
COORD_INICIAR = (1947, 1050)
COORD_EDITOR_SQL = (2177, 160)

# Deslocamentos relativos ao editor para aba de exportação e botão CSV
DX_ABA = 84
DY_ABA = -109
DX_CSV = -35
DY_CSV = -75


class ExecucaoInterrompida(Exception):
    pass


def aguardar_ou_pausar(
    segundos: float,
    cancelar_evento: threading.Event,
    pausar_evento: threading.Event,
) -> None:
    fim = time.monotonic() + segundos
    while True:
        if cancelar_evento.is_set():
            raise ExecucaoInterrompida()

        if pausar_evento.is_set():
            inicio_pausa = time.monotonic()
            while pausar_evento.is_set():
                if cancelar_evento.is_set():
                    raise ExecucaoInterrompida()
                time.sleep(0.15)
            fim += time.monotonic() - inicio_pausa

        restante = fim - time.monotonic()
        if restante <= 0:
            break
        time.sleep(min(0.2, restante))


def ponto_de_controle(
    cancelar_evento: threading.Event,
    pausar_evento: threading.Event,
) -> None:
    aguardar_ou_pausar(0.0, cancelar_evento, pausar_evento)


def ctrl_combo(
    tecla: str,
    cancelar_evento: threading.Event,
    pausar_evento: threading.Event,
) -> None:
    ponto_de_controle(cancelar_evento, pausar_evento)
    pyautogui.keyDown("ctrl")
    aguardar_ou_pausar(0.05, cancelar_evento, pausar_evento)
    pyautogui.press(tecla)
    aguardar_ou_pausar(0.08, cancelar_evento, pausar_evento)
    pyautogui.keyUp("ctrl")
    aguardar_ou_pausar(0.15, cancelar_evento, pausar_evento)


def fechar_janela_ativa(
    cancelar_evento: threading.Event,
    pausar_evento: threading.Event,
    pausa_apos: float = 0.6,
) -> None:
    ponto_de_controle(cancelar_evento, pausar_evento)
    pyautogui.keyDown("alt")
    aguardar_ou_pausar(0.08, cancelar_evento, pausar_evento)
    pyautogui.press("f4")
    aguardar_ou_pausar(0.08, cancelar_evento, pausar_evento)
    pyautogui.keyUp("alt")
    aguardar_ou_pausar(pausa_apos, cancelar_evento, pausar_evento)


def dispensar_popups_aviso(
    cancelar_evento: threading.Event,
    pausar_evento: threading.Event,
) -> None:
    ponto_de_controle(cancelar_evento, pausar_evento)
    pyautogui.press("enter")
    aguardar_ou_pausar(0.25, cancelar_evento, pausar_evento)
    pyautogui.press("escape")
    aguardar_ou_pausar(0.3, cancelar_evento, pausar_evento)


def colar_no_campo_nome(
    texto: str,
    cancelar_evento: threading.Event,
    pausar_evento: threading.Event,
    pressionar_enter: bool = True,
    pausa_apos: float = 5.0,
) -> None:
    ponto_de_controle(cancelar_evento, pausar_evento)
    pyautogui.keyDown("alt")
    aguardar_ou_pausar(0.05, cancelar_evento, pausar_evento)
    pyautogui.press("n")
    aguardar_ou_pausar(0.05, cancelar_evento, pausar_evento)
    pyautogui.keyUp("alt")
    aguardar_ou_pausar(0.25, cancelar_evento, pausar_evento)

    ctrl_combo("a", cancelar_evento, pausar_evento)
    pyperclip.copy(texto)
    aguardar_ou_pausar(0.25, cancelar_evento, pausar_evento)
    ctrl_combo("v", cancelar_evento, pausar_evento)
    aguardar_ou_pausar(0.3, cancelar_evento, pausar_evento)

    if pressionar_enter:
        ponto_de_controle(cancelar_evento, pausar_evento)
        pyautogui.press("enter")
        aguardar_ou_pausar(pausa_apos, cancelar_evento, pausar_evento)


def montar_sql(competencia: str) -> str:
    return SQL_TEMPLATE.replace("{COMPETENCIA}", competencia)


def exportar_cliente_monitor_2(
    cliente: str,
    competencia: str,
    sql_texto: str,
    cancelar_evento: threading.Event,
    pausar_evento: threading.Event,
) -> None:
    mes_ponto = competencia.replace("/", ".")
    nome_arquivo = f"EXPORT_{cliente.upper()}_{mes_ponto}"
    caminho_cliente = rf"C:\Aplicacoes\{cliente.upper()}\FerramentaConsulta"

    dispensar_popups_aviso(cancelar_evento, pausar_evento)

    # 1. Abre a aplicação do cliente
    ponto_de_controle(cancelar_evento, pausar_evento)
    pyautogui.click(*COORD_INICIAR)
    aguardar_ou_pausar(0.3, cancelar_evento, pausar_evento)
    pyperclip.copy(caminho_cliente)
    aguardar_ou_pausar(0.5, cancelar_evento, pausar_evento)
    ctrl_combo("v", cancelar_evento, pausar_evento)
    aguardar_ou_pausar(0.6, cancelar_evento, pausar_evento)
    pyautogui.press("enter")
    aguardar_ou_pausar(4.0, cancelar_evento, pausar_evento)
    dispensar_popups_aviso(cancelar_evento, pausar_evento)

    # 2. Cola o SQL e executa a consulta
    ponto_de_controle(cancelar_evento, pausar_evento)
    pyperclip.copy(sql_texto)
    aguardar_ou_pausar(0.5, cancelar_evento, pausar_evento)
    pyautogui.click(*COORD_EDITOR_SQL)
    aguardar_ou_pausar(0.25, cancelar_evento, pausar_evento)
    ctrl_combo("a", cancelar_evento, pausar_evento)
    ctrl_combo("v", cancelar_evento, pausar_evento)
    aguardar_ou_pausar(0.25, cancelar_evento, pausar_evento)
    ctrl_combo("enter", cancelar_evento, pausar_evento)
    aguardar_ou_pausar(3.0, cancelar_evento, pausar_evento)

    # 3. Abre a aba de exportação e aciona a exportação CSV
    ponto_de_controle(cancelar_evento, pausar_evento)
    pyautogui.moveTo(*COORD_EDITOR_SQL, duration=0.1)
    aguardar_ou_pausar(0.1, cancelar_evento, pausar_evento)
    pyautogui.moveRel(DX_ABA, DY_ABA, duration=0.15)
    aguardar_ou_pausar(0.1, cancelar_evento, pausar_evento)
    pyautogui.click()
    aguardar_ou_pausar(0.4, cancelar_evento, pausar_evento)

    pyautogui.moveTo(*COORD_EDITOR_SQL, duration=0.1)
    aguardar_ou_pausar(0.1, cancelar_evento, pausar_evento)
    pyautogui.moveRel(DX_CSV, DY_CSV, duration=0.15)
    aguardar_ou_pausar(0.1, cancelar_evento, pausar_evento)
    pyautogui.click()
    aguardar_ou_pausar(5.0, cancelar_evento, pausar_evento)

    # 4. Navega para a pasta de destino configurada
    colar_no_campo_nome(
        CAMINHO_DESTINO_TSCLIENT,
        cancelar_evento,
        pausar_evento,
        pressionar_enter=True,
        pausa_apos=5.0,
    )

    # 5. Cola o nome do arquivo e confirma salvar
    colar_no_campo_nome(
        nome_arquivo,
        cancelar_evento,
        pausar_evento,
        pressionar_enter=True,
        pausa_apos=5.0,
    )

    # 6. Se aparecer janela de confirmação de substituição, confirma com Enter
    ponto_de_controle(cancelar_evento, pausar_evento)
    pyautogui.press("enter")
    aguardar_ou_pausar(1.5, cancelar_evento, pausar_evento)

    # 7. Dispensa diálogo pós-exportação e fecha janela auxiliar se aberta
    ponto_de_controle(cancelar_evento, pausar_evento)
    pyautogui.keyDown("alt")
    aguardar_ou_pausar(0.08, cancelar_evento, pausar_evento)
    pyautogui.press("n")
    aguardar_ou_pausar(0.08, cancelar_evento, pausar_evento)
    pyautogui.keyUp("alt")
    aguardar_ou_pausar(1.2, cancelar_evento, pausar_evento)
    fechar_janela_ativa(cancelar_evento, pausar_evento, pausa_apos=0.6)

    # 8. Foca na janela principal e fecha com Alt + F4
    ponto_de_controle(cancelar_evento, pausar_evento)
    pyautogui.click(*COORD_EDITOR_SQL)
    aguardar_ou_pausar(0.3, cancelar_evento, pausar_evento)
    fechar_janela_ativa(cancelar_evento, pausar_evento, pausa_apos=1.2)


class AppExportacao:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(f"CSV | {__author__}")
        self.root.resizable(False, False)

        self.vars_clientes: dict[str, tk.BooleanVar] = {}
        self.executando = False
        self.cancelar_evento = threading.Event()
        self.pausar_evento = threading.Event()
        self._ultimo_toque_p = 0.0
        self._ultimo_toque_i = 0.0

        self._construir_ui()
        self._registrar_atalhos_globais()
        self.root.protocol("WM_DELETE_WINDOW", self._ao_fechar)

    def _registrar_atalhos_globais(self) -> None:
        try:
            keyboard.add_hotkey("p", self._on_tecla_p, suppress=False)
            keyboard.add_hotkey("i", self._on_tecla_i, suppress=False)
        except Exception:
            pass

    def _on_tecla_p(self) -> None:
        if not self.executando:
            return
        agora = time.monotonic()
        if agora - self._ultimo_toque_p < 0.35:
            return
        self._ultimo_toque_p = agora
        self.root.after(0, self.alternar_pausa)

    def _on_tecla_i(self) -> None:
        if not self.executando:
            return
        agora = time.monotonic()
        if agora - self._ultimo_toque_i < 0.35:
            return
        self._ultimo_toque_i = agora
        self.root.after(0, self.interromper_execucao)

    def _ao_fechar(self) -> None:
        try:
            keyboard.unhook_all_hotkeys()
        except Exception:
            pass
        self.root.destroy()

    def _construir_ui(self) -> None:
        frame = tk.Frame(self.root, padx=16, pady=14)
        frame.pack()

        tk.Label(
            frame,
            text="Selecione os clientes para exportar",
            font=("Segoe UI", 11, "bold"),
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))

        for idx, cliente in enumerate(CLIENTES_DISPONIVEIS, start=1):
            var = tk.BooleanVar(value=False)
            self.vars_clientes[cliente] = var
            cb = tk.Checkbutton(frame, text=cliente, variable=var, font=("Segoe UI", 10))
            cb.grid(row=idx, column=0, columnspan=3, sticky="w", pady=2)

        linha_botoes_sel = len(CLIENTES_DISPONIVEIS) + 1
        tk.Button(
            frame, text="Todos", width=11, command=self.selecionar_todos
        ).grid(row=linha_botoes_sel, column=0, sticky="w", pady=(8, 10))
        tk.Button(
            frame, text="Limpar", width=11, command=self.limpar_selecao
        ).grid(row=linha_botoes_sel, column=2, sticky="e", pady=(8, 10))

        linha_comp = linha_botoes_sel + 1
        tk.Label(frame, text="Competência (AAAA/MM):", font=("Segoe UI", 10)).grid(
            row=linha_comp, column=0, columnspan=2, sticky="w", pady=(0, 12)
        )
        self.entry_comp = tk.Entry(frame, width=12, font=("Segoe UI", 10))
        self.entry_comp.insert(0, datetime.now().strftime("%Y/%m"))
        self.entry_comp.grid(row=linha_comp, column=2, sticky="e", pady=(0, 12))

        linha_acao = linha_comp + 1
        self.btn_executar = tk.Button(
            frame,
            text="Executar",
            font=("Segoe UI", 9, "bold"),
            height=2,
            width=10,
            command=self.iniciar_execucao,
        )
        self.btn_executar.grid(row=linha_acao, column=0, sticky="w", padx=(0, 3))

        self.btn_pausar = tk.Button(
            frame,
            text="Pausar (P)",
            font=("Segoe UI", 9, "bold"),
            height=2,
            width=10,
            state="disabled",
            command=self.alternar_pausa,
        )
        self.btn_pausar.grid(row=linha_acao, column=1, padx=3)

        self.btn_interromper = tk.Button(
            frame,
            text="Interromper (I)",
            font=("Segoe UI", 9, "bold"),
            height=2,
            width=10,
            state="disabled",
            command=self.interromper_execucao,
        )
        self.btn_interromper.grid(row=linha_acao, column=2, sticky="e", padx=(3, 0))

        self.lbl_status = tk.Label(
            frame,
            text="Pronto. Atalhos: [P] Pausar/Retomar | [I] Interromper",
            font=("Segoe UI", 8),
            fg="#444444",
        )
        self.lbl_status.grid(row=linha_acao + 1, column=0, columnspan=3, sticky="w", pady=(8, 0))

        tk.Label(
            frame,
            text=f"Por {__author__}",
            font=("Segoe UI", 8, "italic"),
            fg="#666666",
        ).grid(row=linha_acao + 2, column=0, columnspan=3, sticky="w", pady=(2, 0))

    def selecionar_todos(self) -> None:
        for var in self.vars_clientes.values():
            var.set(True)

    def limpar_selecao(self) -> None:
        for var in self.vars_clientes.values():
            var.set(False)

    def iniciar_execucao(self) -> None:
        if self.executando:
            return

        selecionados = [c for c, v in self.vars_clientes.items() if v.get()]
        if not selecionados:
            messagebox.showwarning("Aviso", "Selecione pelo menos um cliente.")
            return

        competencia = self.entry_comp.get().strip()
        if len(competencia) != 7 or competencia[4] != "/":
            messagebox.showwarning("Aviso", "Informe a competência no formato AAAA/MM (ex.: 2026/12).")
            return

        self.cancelar_evento.clear()
        self.pausar_evento.clear()
        self.executando = True
        self.btn_executar.config(state="disabled")
        self.btn_pausar.config(state="normal", text="Pausar (P)")
        self.btn_interromper.config(state="normal")
        self.lbl_status.config(text="A aguardar 3s... [P] Pausar | [I] Interromper")
        self.root.iconify()

        threading.Thread(
            target=self._executar_lote,
            args=(selecionados, competencia),
            daemon=True,
        ).start()

    def alternar_pausa(self) -> None:
        if not self.executando:
            return

        if not self.pausar_evento.is_set():
            self.pausar_evento.set()
            self.btn_pausar.config(text="Retomar (P)")
            self.lbl_status.config(text="Pausado. Pressione [P] para retomar ou [I] para parar.")
        else:
            self.pausar_evento.clear()
            self.btn_pausar.config(text="Pausar (P)")
            self.lbl_status.config(text="A retomar execução...")

    def interromper_execucao(self) -> None:
        if not self.executando:
            return
        self.cancelar_evento.set()
        self.pausar_evento.clear()
        self.btn_pausar.config(state="disabled", text="Pausar (P)")
        self.btn_interromper.config(state="disabled")
        self.lbl_status.config(text="A interromper execução...")

    def _executar_lote(self, clientes: list[str], competencia: str) -> None:
        sql_texto = montar_sql(competencia)

        try:
            aguardar_ou_pausar(3, self.cancelar_evento, self.pausar_evento)
            for cliente in clientes:
                ponto_de_controle(self.cancelar_evento, self.pausar_evento)
                self.root.after(
                    0,
                    lambda c=cliente: self.lbl_status.config(
                        text=f"Exportando {c}... [P] Pausar | [I] Interromper"
                    ),
                )
                exportar_cliente_monitor_2(
                    cliente,
                    competencia,
                    sql_texto,
                    self.cancelar_evento,
                    self.pausar_evento,
                )

            self.root.after(0, self._finalizar_sucesso, clientes, competencia)
        except ExecucaoInterrompida:
            self.root.after(0, self._finalizar_interrompido)
        except Exception as exc:
            self.root.after(0, self._finalizar_erro, str(exc))

    def _finalizar_sucesso(self, clientes: list[str], competencia: str) -> None:
        self.executando = False
        self.pausar_evento.clear()
        self.btn_executar.config(state="normal")
        self.btn_pausar.config(state="disabled", text="Pausar (P)")
        self.btn_interromper.config(state="disabled")
        self.lbl_status.config(text="Concluído. Atalhos: [P] Pausar/Retomar | [I] Interromper")
        self.root.deiconify()
        messagebox.showinfo(
            "Concluído",
            f"Exportação concluída para {len(clientes)} cliente(s) ({competencia}).",
        )

    def _finalizar_interrompido(self) -> None:
        self.executando = False
        self.pausar_evento.clear()
        self.btn_executar.config(state="normal")
        self.btn_pausar.config(state="disabled", text="Pausar (P)")
        self.btn_interromper.config(state="disabled")
        self.lbl_status.config(text="Interrompido. Atalhos: [P] Pausar/Retomar | [I] Interromper")
        self.root.deiconify()
        messagebox.showinfo("Interrompido", "A exportação foi interrompida pelo usuário.")

    def _finalizar_erro(self, mensagem: str) -> None:
        self.executando = False
        self.pausar_evento.clear()
        self.btn_executar.config(state="normal")
        self.btn_pausar.config(state="disabled", text="Pausar (P)")
        self.btn_interromper.config(state="disabled")
        self.lbl_status.config(text="Erro. Atalhos: [P] Pausar/Retomar | [I] Interromper")
        self.root.deiconify()
        messagebox.showerror("Erro", f"Ocorreu um erro durante a exportação:\n{mensagem}")


if __name__ == "__main__":
    raiz = tk.Tk()
    app = AppExportacao(raiz)
    raiz.mainloop()