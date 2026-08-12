const API_URL = 'http://localhost:8000';

export const fetchVehicles = async () => {
    try {
        const response = await fetch(`${API_URL}/vehicles/`);
        if (!response.ok) throw new Error('Network response was not ok');
        return await response.json();
    } catch (error) {
        console.error("Error fetching vehicles:", error);
        return [];
    }
};

export const fetchAnalytics = async () => {
    try {
        const response = await fetch(`${API_URL}/analytics/`);
        if (!response.ok) throw new Error('Network response was not ok');
        return await response.json();
    } catch (error) {
        console.error("Error fetching analytics:", error);
        return {
            vehiclesToday: 0,
            vehiclesInside: 0,
            completedDelivery: 0,
            waitingAtGate: 0
        };
    }
};

export const fetchAlerts = async () => {
    try {
        const response = await fetch(`${API_URL}/alerts/`);
        if (!response.ok) throw new Error('Network response was not ok');
        return await response.json();
    } catch (error) {
        console.error("Error fetching alerts:", error);
        return [];
    }
};

export const fetchSystemStatus = async () => {
    try {
        const response = await fetch(`${API_URL}/system-status`);
        if (!response.ok) throw new Error('Network response was not ok');
        return await response.json();
    } catch (error) {
        console.error("Error fetching system status:", error);
        return {
            camera: "Disconnected",
            ai_detection: "Inactive",
            ocr_engine: "Stopped",
            database: "Disconnected",
        };
    }
};
