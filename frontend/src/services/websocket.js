export class WebSocketService {
    constructor(url) {
        this.url = url;
        this.socket = null;
        this.listeners = [];
        this.statusListeners = [];
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 10;
        this._connected = false;
    }

    get connected() {
        return this._connected;
    }

    connect() {
        this.socket = new WebSocket(this.url);

        this.socket.onopen = () => {
            console.log('WebSocket Connected');
            this.reconnectAttempts = 0;
            this._connected = true;
            this._notifyStatus(true);
        };

        this.socket.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                this.listeners.forEach(listener => listener(data));
            } catch (err) {
                console.error("Failed to parse websocket message", err);
            }
        };

        this.socket.onclose = () => {
            console.log('WebSocket Disconnected');
            this._connected = false;
            this._notifyStatus(false);
            this.attemptReconnect();
        };

        this.socket.onerror = (error) => {
            console.error('WebSocket Error:', error);
            this._connected = false;
            this._notifyStatus(false);
            this.socket.close();
        };
    }

    attemptReconnect() {
        if (this.reconnectAttempts < this.maxReconnectAttempts) {
            this.reconnectAttempts++;
            console.log(`Attempting reconnect... (${this.reconnectAttempts}/${this.maxReconnectAttempts})`);
            setTimeout(() => this.connect(), 2000 * this.reconnectAttempts);
        }
    }

    subscribe(callback) {
        this.listeners.push(callback);
        return () => {
            this.listeners = this.listeners.filter(l => l !== callback);
        };
    }

    onStatusChange(callback) {
        this.statusListeners.push(callback);
        // Immediately inform the listener of the current state
        callback(this._connected);
        return () => {
            this.statusListeners = this.statusListeners.filter(l => l !== callback);
        };
    }

    _notifyStatus(connected) {
        this.statusListeners.forEach(cb => cb(connected));
    }

    disconnect() {
        if (this.socket) {
            this.maxReconnectAttempts = 0; // prevent reconnect on intentional close
            this.socket.close();
        }
    }
}
