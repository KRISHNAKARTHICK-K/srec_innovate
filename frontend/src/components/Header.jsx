import React, { useState, useEffect } from 'react';
import { Bell, User, Truck, Wifi, WifiOff } from 'lucide-react';

export default function Header({ alertsCount = 0, wsConnected = false }) {
    const [now, setNow] = useState(new Date());

    // Real-time clock — updates every 1000 ms
    useEffect(() => {
        const timer = setInterval(() => setNow(new Date()), 1000);
        return () => clearInterval(timer);
    }, []);

    const dateStr = now.toLocaleDateString('en-US', {
        weekday: 'short',
        month: 'short',
        day: 'numeric',
    });
    const timeStr = now.toLocaleTimeString('en-US', {
        hour12: false,
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
    });

    return (
        <header className="flex justify-between items-center bg-slate-800/60 backdrop-blur-md p-4 rounded-xl shadow-lg border border-slate-700/50">
            <div className="flex items-center gap-3">
                <div className="p-2.5 bg-gradient-to-br from-blue-500/20 to-cyan-500/20 rounded-xl border border-blue-500/20">
                    <Truck className="w-6 h-6 text-blue-400" />
                </div>
                <div>
                    <h1 className="text-xl font-bold text-white tracking-wide">
                        Smart Vehicle Tracking
                    </h1>
                    <p className="text-[10px] text-slate-500 uppercase tracking-[0.25em] font-medium">
                        Industrial Logistics Monitor
                    </p>
                </div>
            </div>

            <div className="flex items-center gap-6">
                {/* WebSocket Connection Indicator */}
                <div className="flex items-center gap-2 px-3 py-1.5 rounded-full border border-slate-700/50 bg-slate-800/80">
                    {wsConnected ? (
                        <>
                            <span className="relative flex h-2 w-2">
                                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75" />
                                <span className="relative inline-flex rounded-full h-2 w-2 bg-green-500" />
                            </span>
                            <span className="text-xs text-green-400 font-mono uppercase font-semibold">Live</span>
                        </>
                    ) : (
                        <>
                            <WifiOff className="w-3.5 h-3.5 text-red-400" />
                            <span className="text-xs text-red-400 font-mono uppercase font-semibold">Offline</span>
                        </>
                    )}
                </div>

                {/* Real-Time Clock */}
                <div className="text-right">
                    <div className="text-xs font-medium text-slate-400">{dateStr}</div>
                    <div className="text-lg font-mono text-white glow-text tracking-wider">{timeStr}</div>
                </div>

                {/* Alerts Bell */}
                <div className="relative cursor-pointer hover:bg-slate-700/50 p-2 rounded-full transition-colors">
                    <Bell className="w-5 h-5 text-slate-300" />
                    {alertsCount > 0 && (
                        <span className="absolute -top-0.5 -right-0.5 w-5 h-5 bg-red-500 text-white text-[10px] flex items-center justify-center rounded-full animate-pulse shadow-[0_0_10px_rgba(239,68,68,0.7)] font-bold">
                            {alertsCount}
                        </span>
                    )}
                </div>

                {/* User Avatar */}
                <div className="flex items-center gap-2 cursor-pointer hover:bg-slate-700/50 p-1.5 pr-3 rounded-full transition-colors">
                    <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-cyan-500 rounded-full flex items-center justify-center shadow-lg">
                        <User className="w-4 h-4 text-white" />
                    </div>
                    <span className="text-sm font-medium text-slate-300">Admin</span>
                </div>
            </div>
        </header>
    );
}
