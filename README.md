# Loteador de XML

Aplicação desktop em Python para separar grandes volumes de arquivos XML em subpastas por lote, com interface moderna, progresso em tempo real e log CSV completo.

## O que o sistema faz

- Lê arquivos `.xml` de uma pasta de origem.
- Distribui os XMLs em subpastas numeradas: `lote_001`, `lote_002`, `lote_003`, etc.
- Respeita o limite configurado de arquivos por pasta, com padrão de 950.
- Permite copiar ou mover os arquivos.
- Pode buscar XMLs em subpastas.
- Pode ordenar os arquivos por nome antes do processamento.
- Gera log CSV detalhado com todas as operações.
- Mantém a interface responsiva usando `threading` e `queue`.
- Mostra velocidade, tempo decorrido e tempo estimado restante.
- Inclui opção de cópia rápida para acelerar o modo Copiar.

## Interface

A tela foi organizada em seções:

- Seleção de pastas
- Configurações do processamento
- Progresso
- Log
- Resumo final

Também há cards de status para:

- XMLs encontrados
- XMLs processados
- Lotes criados
- Erros

O painel de log da interface mostra apenas os últimos eventos para evitar lentidão com muitos arquivos. O histórico completo fica salvo no CSV.

A área de progresso mostra:

- Porcentagem concluída.
- Arquivo atual e total.
- Velocidade média em arquivos por segundo.
- Tempo decorrido.
- Tempo estimado restante.

## Requisitos

- Python 3.13 ou superior
- Windows
- Bibliotecas padrão do Python:
  - `tkinter`
  - `pathlib`
  - `shutil`
  - `csv`
  - `threading`
  - `queue`

Não é necessário instalar dependências externas.

## Como executar

Abra um terminal na pasta raiz do projeto e execute:

```bash
python main.py
```

## Estrutura do projeto

```text
xml_loteador_gui/
├── main.py
├── app/
│   ├── __init__.py
│   ├── interface.py
│   ├── loteador.py
│   └── utils.py
└── README.md
```

## Como usar

1. Selecione a pasta de origem.
2. Selecione a pasta de destino.
3. Defina a quantidade de arquivos por pasta.
4. Escolha o modo:
   - Copiar: mantém os XMLs originais na origem.
   - Mover: transfere os XMLs para o destino.
5. Marque as opções desejadas:
   - Buscar em subpastas.
   - Ordenar por nome.
   - Cópia rápida no modo Copiar.
6. Clique em `Iniciar Processamento`.
7. Acompanhe os cards, a barra de progresso e o log.
8. Ao finalizar, use `Abrir Destino` ou `Abrir Log CSV`.

Ao usar o modo `Mover`, o sistema mostra uma confirmação antes de iniciar, pois os arquivos são removidos da pasta de origem.

## Desempenho

Por padrão, o modo `Copiar` usa `shutil.copy2`, que preserva metadados dos arquivos, como datas originais. Para maior velocidade, marque `Cópia rápida no modo Copiar`. Nesse caso, o sistema usa `shutil.copyfile`, copiando o conteúdo do XML sem preservar metadados.

Recomendação:

- Use a cópia padrão quando precisar manter datas e metadados.
- Use cópia rápida para grandes volumes quando o importante for apenas separar os XMLs nos lotes.
- Em SSD, a cópia rápida tende a ajudar mais.
- Em HD externo, rede ou OneDrive, o gargalo pode continuar sendo o dispositivo ou sincronização.

## Resultado gerado

Na pasta de destino, o sistema cria os lotes e a pasta de logs:

```text
destino/
├── lote_001/
│   ├── arquivo_001.xml
│   └── arquivo_002.xml
├── lote_002/
│   └── ...
└── logs/
    └── log_20260505_203000.csv
```

## Log CSV

O CSV é salvo em:

```text
<pasta-de-destino>/logs/
```

Colunas geradas:

| Coluna | Descrição |
| --- | --- |
| `data_hora` | Data e hora da operação |
| `caminho_original` | Caminho completo do arquivo original |
| `novo_caminho` | Caminho completo do arquivo no lote |
| `lote` | Nome do lote |
| `modo` | `copiar` ou `mover` |
| `status` | `ok` ou `erro` |
| `erro` | Mensagem de erro, quando houver |

## Nomes duplicados

Quando dois arquivos com o mesmo nome caem no mesmo lote, o sistema evita sobrescrita criando nomes únicos:

```text
relatorio.xml
relatorio_1.xml
relatorio_2.xml
```

## Observações para grandes volumes

- O processamento pode levar vários minutos em pastas muito grandes.
- A interface permanece responsiva durante a execução.
- O botão `Cancelar` solicita a parada no próximo ponto seguro.
- O log visual é limitado para preservar desempenho.
- O log CSV completo sempre é mantido.
