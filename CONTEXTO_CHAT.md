# Contexto para próximo chat — Operação Assistida

## O que é esse projeto

App Windows que roda silencioso em background. A máquina do operador vira um **host WebSocket** que recebe tarefas de servidores RPA remotos. O operador supervisiona, autoriza credenciais e acompanha a execução pelo popup no canto inferior direito.

---

## Stack

- **Python 3.14.2** — `C:\Program Files\python-global\python.exe`
- **PyQt6** — UI + system tray
- **websockets** — WebSocket host (porta 8765)
- **cryptography (Fernet)** — criptografia em memória das credenciais
- **pywin32** — atalho no Desktop + startup do Windows
- **qrcode + pillow** — geração de QR Code (base64 PNG)

---

## Estrutura de arquivos

```txt
c:\projetos\operacao_assistida\
├── agente_operador/                       # App do operador (esta máquina)
│   ├── main.py                          # Entry point — AppBridge Qt ↔ WebSocket
│   ├── app/
│   │   ├── notification_window.py       # UI completa (popup, lista, detalhe)
│   │   └── tray.py                      # Ícone na system tray
│   ├── service/
│   │   └── host.py                      # WebSocket server (porta 8765)
│   └── install/
│       └── create_shortcut.py           # Atalho no Desktop + HKCU Run
│
├── agente_consumidor/                     # SDK para o agente no servidor de operação
│   ├── sdk.py                           # OperadorSDK — abstrai comunicação
│   └── example.py                       # Simulador completo do fluxo RPA
│
├── agente_supervisor/                     # Lista hosts ativos
│   ├── main.py                          # Relatório: sessão, WebSocket, PIDs, IPs
│   └── status.txt                       # Gerado automaticamente a cada 60s
│
├── requirements.txt
├── README.md
└── CONTEXTO_CHAT.md
```

---

## Como rodar

```powershell
# Desenvolvimento (com console)
cd c:\projetos\operacao_assistida
python -m agente_operador.main

# Produção
# Clicar no atalho "Operação Assistida" no Desktop
```

### Primeira instalação

```powershell
pip install -r requirements.txt
python agente_operador/install/create_shortcut.py
```

O atalho usa `pythonw.exe -m agente_operador.main` com `WorkingDirectory` na raiz do projeto (`c:\projetos\operacao_assistida\`). Isso é necessário para os imports `from agente_operador...` e `from agente_supervisor...` funcionarem.

---

## Sessão do operador

- **Usuário**: `fmoli`
- **Máquina**: `LAPTOP-M608PGJE`
- **WebSocket**: `ws://192.168.3.40:8765`

---

## O que está funcionando

- [x] WebSocket host porta 8765, instância única — segunda chamada via atalho envia `show_window` e reabre popup sem duplicar
- [x] Botão `—` no header minimiza o popup (`.hide()`); reabre pelo atalho ou pelo ícone na tray
- [x] Botão "Encerrar tudo" chama `QApplication.quit()` diretamente
- [x] Ícone na system tray, atalho no Desktop sem console, auto-start Windows
- [x] Lista de tarefas com badge de status colorido por estado:
  - Amarelo: "Aguardando login", "Aguardando QR Code", "Aguardando código"
  - Azul: "Em processamento"
  - Verde: "Em execução"
- [x] Detalhe da tarefa com fluxo completo:
  - Formulário usuário/senha → OK → some, badge verde "✓ Sessão: [usuario]" aparece
  - QR Code exibido 130×130 ao chegar do consumidor
  - Campo de código 4 dígitos → OK → volta à lista automaticamente
  - Caixa cinza placeholder "Em processamento..." (reservada para uso futuro)
- [x] Criptografia Fernet das credenciais em memória durante a sessão
- [x] Comportamento por tipo de retorno:
  - `login_error` (opção 2): QR permanece carregado, badge permanece, código reabilita
  - `credentials_error` (opção 3): tudo limpo, formulário volta do zero
  - `execution_started` (opção 4): status "Em execução", credenciais limpas
- [x] Tarefa removida automaticamente quando consumidor desconecta
- [x] `agente_supervisor` gera `status.txt` a cada 60s

---

## Protocolo WebSocket

### Consumidor → Operador

| `type`              | Efeito na UI                                   |
|---------------------|------------------------------------------------|
| *(sem type)*        | Nova tarefa na lista                           |
| `show_window`       | Reabre o popup (atalho com instância já ativa) |
| `qr_code`           | Exibe QR Code no detalhe                       |
| `login_error`       | QR permanece, código reabilita                 |
| `credentials_error` | Formulário volta do zero, badge some           |
| `execution_started` | Status "Em execução", creds limpas             |

### Operador → Consumidor

| `type`        | Campos                   |
|---------------|--------------------------|
| `credentials` | `user`, `password`       |
| `code`        | `code` (4 dígitos)       |

---

## Simulador

```powershell
cd c:\projetos\operacao_assistida
python agente_consumidor/example.py
```

Menu após envio do código:

- `[1]` Sucesso — desconecta, tarefa some da lista
- `[2]` Login error — QR permanece, operador redigita código
- `[3]` Credentials error — formulário volta do zero
- `[4]` Execução iniciada → sub-menu:
  - `[0]` Sucesso e fim — desconecta, tarefa some
  - `[5]` Validação QR — novo QR enviado, aguarda código

---

## Convenções

- Ao terminar código novo: **pedir ao operador para executar o atalho no Desktop**, não rodar pelo terminal
- O supervisor (`agente_supervisor/main.py`) é a fonte de verdade do estado do host

---

## Próximos passos

- [ ] Conteúdo da caixa cinza "Em processamento" (placeholder reservado na UI)

- [ ] Autenticação no WebSocket host
- [ ] Suporte a múltiplas tarefas abertas simultaneamente
- [ ] Empacotamento corporativo (PyInstaller + NSIS/MSI)
