"""
SDK do Consumidor — localiza e interage com o host do operador via WebSocket.

Descoberta: resolve ws://MAQUINA:8765 pelo nome do host, sem IP fixo.
Protocolo:
  Envio:   { "task_id": "...", "host": "...", "process": "...", "message": "..." }
  Retorno: { "task_id": "...", "type": "credentials", "user": "...", "password": "..." }
           { "task_id": "...", "type": "code", "code": "..." }
"""
import asyncio
import json
import uuid
import websockets


DEFAULT_PORT = 8765


class OperadorSDK:
    def __init__(self, machine: str, port: int = DEFAULT_PORT):
        self.uri = f"ws://{machine}:{port}"

    async def solicitar_login(
        self,
        host: str,
        process: str,
        message: str = "Solicitação de login",
        timeout: float = 120.0,
    ) -> dict:
        """
        Envia uma solicitação de login e aguarda as respostas do operador.
        Retorna dict com 'user', 'password' e opcionalmente 'code'.
        """
        task_id = str(uuid.uuid4())
        result = {}

        async with websockets.connect(self.uri) as ws:
            await ws.send(json.dumps({
                "task_id": task_id,
                "host": host,
                "process": process,
                "message": message,
            }))

            async def _listen():
                async for raw in ws:
                    data = json.loads(raw)
                    if data.get("task_id") != task_id:
                        continue
                    rtype = data.get("type")
                    if rtype == "credentials":
                        result["user"] = data.get("user", "")
                        result["password"] = data.get("password", "")
                    elif rtype == "code":
                        result["code"] = data.get("code", "")
                        return  # código é o último passo esperado

            await asyncio.wait_for(_listen(), timeout=timeout)

        return result

    def solicitar_login_sync(
        self,
        host: str,
        process: str,
        message: str = "Solicitação de login",
        timeout: float = 120.0,
    ) -> dict:
        """Versão síncrona para uso em scripts/RPA sem async."""
        return asyncio.run(self.solicitar_login(host, process, message, timeout))
