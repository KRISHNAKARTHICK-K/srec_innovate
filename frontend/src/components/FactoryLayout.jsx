import React, { useMemo } from 'react';
import { Truck, MapPin } from 'lucide-react';

const positions = {
    'Arrived':   { x: 10, y: 50 },
    'WAITING':   { x: 30, y: 50 },
    'Loading':   { x: 60, y: 25 },
    'COMPLETED': { x: 88, y: 50 },
    'Exited':    { x: 100, y: 50, hidden: true },
    'ALERT':     { x: 30, y: 78 },
};

const statusColors = {
    'Arrived':   { truck: 'text-blue-400',   bg: 'bg-blue-400/15',   border: 'border-blue-500/40' },
    'WAITING':   { truck: 'text-yellow-400', bg: 'bg-yellow-400/15', border: 'border-yellow-500/40' },
    'Loading':   { truck: 'text-orange-400', bg: 'bg-orange-400/15', border: 'border-orange-500/40' },
    'COMPLETED': { truck: 'text-green-400',  bg: 'bg-green-400/15',  border: 'border-green-500/40' },
    'ALERT':     { truck: 'text-red-400',    bg: 'bg-red-400/15',    border: 'border-red-500/40' },
};

export default function FactoryLayout({ vehicles }) {
    const activeVehicles = useMemo(() => {
        return vehicles
            .filter(v => v.status !== 'Exited' && v.status !== 'COMPLETED')
            .slice(0, 6);
    }, [vehicles]);

    return (
        <div className="bg-slate-800/60 backdrop-blur-md rounded-xl border border-slate-700/50 flex flex-col overflow-hidden min-h-[200px] relative">
            {/* Header */}
            <div className="p-3 border-b border-slate-700/50 absolute top-0 w-full z-10 flex items-center gap-2">
                <MapPin className="w-4 h-4 text-cyan-400" />
                <h2 className="font-semibold text-slate-200 text-sm uppercase tracking-wider">Zone Visualization</h2>
                <span className="ml-auto text-[10px] text-slate-500 font-mono">{activeVehicles.length} active</span>
            </div>

            {/* Map Area */}
            <div className="flex-1 relative mt-12 mb-4 mx-4 border border-slate-700/30 rounded-lg overflow-hidden bg-slate-900/40">
                {/* Road lane */}
                <div className="absolute top-1/2 left-0 w-full h-10 -translate-y-1/2 bg-slate-800/40 border-y border-dashed border-slate-600/40"></div>

                {/* Zone labels */}
                <div className="absolute left-[5%] top-3 text-[9px] font-bold text-slate-500/70 uppercase tracking-[0.2em] bg-slate-900/60 px-2 py-0.5 rounded">
                    Entry
                </div>
                <div className="absolute left-[24%] top-3 text-[9px] font-bold text-yellow-500/50 uppercase tracking-[0.2em] bg-yellow-900/10 px-2 py-0.5 rounded border border-yellow-500/10">
                    Wait Zone
                </div>
                <div className="absolute right-[32%] top-0 text-[9px] font-bold text-blue-400/60 uppercase tracking-[0.2em] bg-blue-900/15 px-2.5 py-1 rounded-b border-x border-b border-blue-500/20">
                    Loading Docks
                </div>
                <div className="absolute right-[3%] top-3 text-[9px] font-bold text-slate-500/70 uppercase tracking-[0.2em] bg-slate-900/60 px-2 py-0.5 rounded">
                    Exit
                </div>

                {/* Dock bays */}
                <div className="absolute right-[33%] top-[8%] w-14 h-16 border border-blue-500/20 rounded flex items-center justify-center bg-blue-900/5">
                    <span className="text-blue-500/25 font-bold text-xs">D1</span>
                </div>
                <div className="absolute right-[33%] bottom-[8%] w-14 h-16 border border-blue-500/20 rounded flex items-center justify-center bg-blue-900/5">
                    <span className="text-blue-500/25 font-bold text-xs">D2</span>
                </div>

                {/* Render active vehicles */}
                {activeVehicles.map((v, i) => {
                    const pos = positions[v.status] || positions['Arrived'];
                    if (pos.hidden) return null;

                    const colors = statusColors[v.status] || statusColors['Arrived'];
                    const yOffset = pos.y + (i * 8 - (activeVehicles.length * 4));
                    const clampedY = Math.min(88, Math.max(12, yOffset));

                    return (
                        <div
                            key={v.id}
                            className="absolute transition-all duration-1000 ease-in-out transform -translate-x-1/2 -translate-y-1/2 flex flex-col items-center group"
                            style={{ left: `${pos.x}%`, top: `${clampedY}%` }}
                        >
                            <div className={`p-1.5 rounded-md border backdrop-blur-sm ${colors.bg} ${colors.border} ${colors.truck} shadow-lg relative ${
                                v.status === 'WAITING' || v.status === 'ALERT' ? 'animate-status-pulse' : ''
                            }`}>
                                {v.status === 'ALERT' && (
                                    <span className="animate-ping absolute -top-1 -right-1 inline-flex h-3 w-3 rounded-full bg-red-400 opacity-75"></span>
                                )}
                                <Truck className="w-4 h-4" />
                            </div>
                            {/* Tooltip on hover */}
                            <div className="mt-1 opacity-0 group-hover:opacity-100 transition-opacity bg-slate-900/95 backdrop-blur px-2 py-1 rounded text-[9px] font-mono whitespace-nowrap border border-slate-700/50 z-20 shadow-xl">
                                <span className="text-slate-300 font-semibold">{v.plate_number}</span>
                                <span className={`ml-1.5 ${colors.truck}`}>● {v.status}</span>
                            </div>
                        </div>
                    );
                })}
            </div>
        </div>
    );
}
