import { Injectable, signal } from "@angular/core";
import { environment } from "../../../environments/environment";
import { Subject } from "rxjs";

@Injectable({
    providedIn: 'root'
})
export class WebSocketService {
    private socket: WebSocket | null = null;
    private reconnectAttempts = 0;
    private maxReconnectAttempts = 5;
    lastMessage: any = null;

    private messageQueue: any[] = [];

    connectionStatus = signal<'connected' | 'disconnected' | 'connecting'>('disconnected');
    messages$ = new Subject<any>();

    connect() {
        if (this.socket && this.socket.readyState === WebSocket.OPEN) {
            return;
        }
        if (this.socket) {
            this.socket.close();
            this.socket = null;
        }
        this.connectionStatus.set('connecting');
        this.socket = new WebSocket(environment.wsUrl)

        this.socket.onopen = () => {
            console.log('WebSocket connected')
            this.reconnectAttempts = 0;

            this.messageQueue.forEach(msg => this.socket?.send(JSON.stringify(msg)));
            this.messageQueue = [];

        }

        this.socket.onmessage = (event) => {
            console.log('Message from server: ', JSON.parse(event.data))
            this.messages$.next(JSON.parse(event.data))
        }

        this.socket.onclose = () => {
            console.warn('WebSocket disconnected');
            this.connectionStatus.set('disconnected');
            this.tryReconnect();
        }

        this.socket.onerror = (error) => {
            console.log('WebSocket error: ', error)
        }
    }
    private tryReconnect() {
        if (this.reconnectAttempts >= this.maxReconnectAttempts) {
            console.error('Max reconnect attempts reached');
            return;
        }

        this.reconnectAttempts++;

        const delay = Math.min(1000 * this.reconnectAttempts, 5000);

        console.log(`Reconnecting in ${delay}ms...`);

        setTimeout(() => {
            this.connect();
        }, delay);
    }
    send(message: any) {
        this.lastMessage = message;
        if (this.socket?.readyState === WebSocket.OPEN) {
            this.socket.send(JSON.stringify(message));
        } else {
            console.warn('Socket not connected, queueing message');
            this.messageQueue.push(message);
        }
    }
    disconnect() {
        this.socket?.close();
        this.socket = null;
    }
}