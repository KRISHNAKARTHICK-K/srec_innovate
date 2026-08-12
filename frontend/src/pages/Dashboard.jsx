import React, { useEffect, useState, useRef, useCallback, useMemo } from 'react';
import Header from '../components/Header';
import KPIStats from '../components/KPIStats';
import GateCamera from '../components/GateCamera';
import VehicleTable from '../components/VehicleTable';
import FactoryLayout from '../components/FactoryLayout';
import AnalyticsCharts from '../components/AnalyticsCharts';
import AlertsPanel from '../components/AlertsPanel';
import SystemStatus from '../components/SystemStatus';
import { fetchVehicles, fetchAnalytics, fetchAlerts, fetchSystemStatus } from '../services/api';
import { WebSocketService } from '../services/websocket';

export default function Dashboard() {
    const [vehicles, setVehicles] = useState([]);
    const [analytics, setAnalytics] = useState({
        vehiclesToday: 0,
        vehiclesInside: 0,
        completedDelivery: 0,
        waitingAtGate: 0
    });
    const [alerts, setAlerts] = useState([]);
    const [systemStatus, setSystemStatus] = useState(null);
    const [wsConnected, setWsConnected] = useState(false);

    // Ref to avoid stale closures in the WS handler
    const vehiclesRef = useRef(vehicles);
    vehiclesRef.current = vehicles;

    // ── Initial Data Load ───────────────────────────────────────
    useEffect(() => {
        const loadInitialData = async () => {
            const [vData, aData, alData, sData] = await Promise.all([
                fetchVehicles(),
                fetchAnalytics(),
                fetchAlerts(),
                fetchSystemStatus(),
            ]);
            setVehicles(vData || []);
            setAnalytics(aData || {});
            setAlerts(alData || []);
            setSystemStatus(sData || null);
        };
        loadInitialData();
    }, []);

    // ── System Status polling — every 30 s ──────────────────────
    useEffect(() => {
        const interval = setInterval(async () => {
            const sData = await fetchSystemStatus();
            setSystemStatus(sData || null);
        }, 30000);
        return () => clearInterval(interval);
    }, []);

    // ── WebSocket Integration ───────────────────────────────────
    useEffect(() => {
        const wsService = new WebSocketService('ws://localhost:8000/ws/live');
        wsService.connect();

        // Track connection status for the Header indicator
        const unsubStatus = wsService.onStatusChange((connected) => {
            setWsConnected(connected);
        });

        const unsubMessage = wsService.subscribe((message) => {
            console.log("[DEBUG FRONTEND] Received WebSocket message:", message.type, message);
            switch (message.type) {
                case 'VEHICLE_UPDATE': {
                    const incoming = message.vehicle;
                    setVehicles(prev => {
                        const idx = prev.findIndex(v => v.id === incoming.id);
                        if (idx >= 0) {
                            // Replace in-place — avoids full refetch
                            const updated = [...prev];
                            updated[idx] = { ...updated[idx], ...incoming };
                            return updated;
                        }
                        // New vehicle — prepend
                        return [incoming, ...prev];
                    });
                    break;
                }

                case 'ANALYTICS_UPDATE': {
                    setAnalytics(message.analytics);
                    break;
                }

                case 'NEW_ALERT': {
                    setAlerts(prev => [message.alert, ...prev].slice(0, 50));
                    break;
                }

                default:
                    break;
            }
        });

        return () => {
            unsubMessage();
            unsubStatus();
            wsService.disconnect();
        };
    }, []);

    // Memoize analytics so KPI rerenders only when data changes
    const memoAnalytics = useMemo(() => analytics, [
        analytics.vehiclesToday,
        analytics.vehiclesInside,
        analytics.completedDelivery,
        analytics.waitingAtGate,
    ]);

    return (
        <div className="flex flex-col min-h-screen bg-slate-900 text-slate-100 p-4 gap-4">
            <Header
                alertsCount={alerts.filter(a => a.severity === 'Red').length}
                wsConnected={wsConnected}
            />

            {/* System Status Bar */}
            <SystemStatus status={systemStatus} />

            <KPIStats data={memoAnalytics} />

            <div className="flex-1 grid grid-cols-12 gap-4 min-h-0">
                {/* Left Column */}
                <div className="col-span-3 flex flex-col gap-4">
                    <GateCamera vehicles={vehicles} />
                    <AlertsPanel alerts={alerts} />
                </div>

                {/* Center Column */}
                <div className="col-span-6 flex flex-col gap-4">
                    <FactoryLayout vehicles={vehicles} />
                    <VehicleTable vehicles={vehicles} />
                </div>

                {/* Right Column */}
                <div className="col-span-3 flex flex-col gap-4">
                    <AnalyticsCharts vehicles={vehicles} analytics={memoAnalytics} />
                </div>
            </div>
        </div>
    );
}
