"""
Simulador de processo RPA — testa o fluxo completo de login com o operador.

Uso:
    python temp_consumidor/example.py
    python temp_consumidor/example.py --machine OUTRO-HOST
"""
import argparse
import asyncio
import base64
import io
import json
import socket
import uuid

import qrcode
import websockets

DEFAULT_PORT = 8765


def gerar_qr_base64(conteudo: str) -> str:
    img = qrcode.make(conteudo)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def prompt(msg="") -> str:
    return input(msg)


async def ainput(prompt_text="") -> str:
    return await asyncio.get_event_loop().run_in_executor(None, input, prompt_text)


async def simular_login(machine: str):
    uri = f"ws://{machine}:{DEFAULT_PORT}"
    task_id = str(uuid.uuid4())

    print(f"\nConectando ao operador em {machine}:{DEFAULT_PORT} ...")
    await ainput("Pressione Enter para iniciar a tarefa no operador...")

    async with websockets.connect(uri) as ws:
        await ws.send(json.dumps({
            "task_id": task_id,
            "host": "PRD-RPA-R00",
            "process": "RPA000_TESTE",
            "message": "Solicitação de login recebida. Preencha as credenciais.",
        }))
        print("Tarefa enviada. Aguardando credenciais do operador...\n")

        result = {}
        tentativa = 1

        async for raw in ws:
            data = json.loads(raw)
            if data.get("task_id") != task_id:
                continue

            rtype = data.get("type")

            # --- Credenciais recebidas ---
            if rtype == "credentials":
                result["user"] = data.get("user", "")
                result["password"] = data.get("password", "")
                print(f"  [tentativa {tentativa}] Credenciais: usuário={result['user']}")
                await ainput("Pressione Enter para enviar QR Code...")

                qr_b64 = gerar_qr_base64(f"OTP:{task_id[:8].upper()}-T{tentativa}")
                await ws.send(json.dumps({
                    "task_id": task_id,
                    "type": "qr_code",
                    "image": qr_b64,
                }))
                print("QR Code enviado. Aguardando código...\n")

            # --- Código recebido ---
            elif rtype == "code":
                result["code"] = data.get("code", "")
                print(f"  Código recebido: {result['code']}")
                print()
                print("  [1] Sucesso")
                print("  [2] Erro de login (retry com mesmas credenciais)")
                print("  [3] Usuário e senha errados (volta do início)")
                print("  [4] Início de execução")
                print("  [5] Erro não esperado")
                escolha = await ainput("> ")

                if escolha.strip() == "1":
                    print("\nSucesso! Encerrando sessão...")
                    break

                elif escolha.strip() == "5":
                    await ws.send(json.dumps({
                        "task_id": task_id,
                        "type": "execution_error",
                        "message": "Falha inesperada no processo RPA.",
                    }))
                    print("Erro inesperado enviado. Encerrando sessão...")
                    break

                elif escolha.strip() == "2":
                    tentativa += 1
                    await ws.send(json.dumps({
                        "task_id": task_id,
                        "type": "login_error",
                        "message": "Credenciais inválidas. Tente novamente.",
                    }))
                    print("Erro de login enviado.\n")

                elif escolha.strip() == "3":
                    tentativa += 1
                    await ws.send(json.dumps({
                        "task_id": task_id,
                        "type": "credentials_error",
                        "message": "Usuário ou senha incorretos. Insira novamente.",
                    }))
                    print("Erro de credenciais enviado.\n")

                elif escolha.strip() == "4":
                    await ws.send(json.dumps({
                        "task_id": task_id,
                        "type": "execution_started",
                        "message": "Processo em execução.",
                    }))
                    print("Execução iniciada. Aguardando próxima ação...\n")

                    # Sub-menu de execução
                    while True:
                        print("  [0] Sucesso e fim da sessão")
                        print("  [6] Realizar validação do QR Code")
                        sub = await ainput("> ")

                        if sub.strip() == "0":
                            print("\nSessão encerrada com sucesso.")
                            break

                        elif sub.strip() == "6":
                            qr_b64 = gerar_qr_base64(f"VALIDATE:{task_id[:8].upper()}")
                            await ws.send(json.dumps({
                                "task_id": task_id,
                                "type": "qr_code",
                                "image": qr_b64,
                            }))
                            print("QR de validação enviado. Aguardando código...\n")
                            # espera o código
                            async for raw2 in ws:
                                d2 = json.loads(raw2)
                                if d2.get("task_id") == task_id and d2.get("type") == "code":
                                    result["code"] = d2.get("code", "")
                                    print(f"  Código de validação: {result['code']}\n")
                                    break

                    break  # encerra o loop principal após sub-menu

        print("\n--- Resultado final ---")
        print(f"  Usuário    : {result.get('user', '-')}")
        print(f"  Senha      : {'*' * len(result.get('password', ''))}")
        print(f"  Código     : {result.get('code', '-')}")
        print(f"  Tentativas : {tentativa}")
        print("-----------------------\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--machine",
        default=socket.gethostname(),
        help="Nome da máquina do operador (padrão: máquina local)",
    )
    args = parser.parse_args()
    asyncio.run(simular_login(args.machine))


if __name__ == "__main__":
    main()
