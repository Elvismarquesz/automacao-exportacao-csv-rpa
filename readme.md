# Automação de Exportação CSV em Lote (Python RPA)

Aplicação local em Python com interface gráfica em **Tkinter** desenvolvida para automatizar a geração e exportação de relatórios/bases em formato `.csv` por cliente e competência (`AAAA/MM`), reduzindo trabalho manual repetitivo em rotinas recorrentes.

## Funcionalidades

* **Seleção em lote:** Escolha múltiplos clientes por caixa de seleção, com botões **Todos** e **Limpar**.
* **Competência configurável:** Campo para informar o período no formato `AAAA/MM` (iniciando com o mês/ano atual).
* **Execução em thread separada:** Evita que a interface congele durante a automação e minimiza a janela ao iniciar.
* **Controle durante a execução:**
  * **Pausar / Retomar:** botão na tela ou tecla **`P`**.
  * **Interromper:** botão na tela ou tecla **`I`**.
* **Consulta SQL parametrizada:** Monta a consulta filtrando pela competência informada e organiza os resultados antes da exportação.

## Tecnologias utilizadas

* **Python** (`tkinter`, `threading`, `time`, `datetime`)
* **PyAutoGUI** (interação com mouse, teclado e janelas)
* **Pyperclip** (cópia/cola via área de transferência)
* **Keyboard** (atalhos globais de pausa e interrupção)

## Como executar

1. Clone o repositório e acesse a pasta do projeto:
   ```bash
   git clone https://github.com/Elvismarquesz/automacao-exportacao-csv-rpa.git
   cd automacao-exportacao-csv-rpa
   ```
2. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```
3. Ajuste as configurações no código antes de rodar:
   * `CLIENTES_DISPONIVEIS` e `CAMINHO_DESTINO_TSCLIENT`
   * `COORD_INICIAR`, `COORD_EDITOR_SQL`, `DX_ABA`, `DY_ABA`, `DX_CSV`, `DY_CSV` conforme a resolução e posição das janelas no seu monitor
   * `SQL_TEMPLATE` conforme a estrutura do seu banco/consulta
4. Execute a aplicação:
   ```bash
   python main_sanitized.py
   ```

## Observações importantes

* Automação baseada em coordenadas de tela e atalhos de interface depende da resolução do monitor, escala de exibição do Windows, foco de janela e tempo de resposta da aplicação alvo.
* Utilize sempre dados, caminhos e consultas adequados às políticas de segurança do seu ambiente.

## Autor

Desenvolvido por **Elvis Marques**.
