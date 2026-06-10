from fastapi import WebSocket

class ConnectionManager:
    def __init__(self):
        self.active_connections : list[WebSocket] = []

    async def connect(self,webscoket : WebSocket):
        await webscoket.accept()
        
        self.active_connections.append(webscoket)

    def disconnect(self,websocket :WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self,websocket :WebSocket,message : str):
        await websocket.send_json(message)

    async def broadcast(self, message):
        disconnected = []

        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                disconnected.append(connection)

        for connection in disconnected:
            self.disconnect(connection)

manager = ConnectionManager()

    