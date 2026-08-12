import React, { useState, useEffect, memo } from 'react';
import { Clock, CheckCircle, Navigation, Loader, AlertTriangle, LogOut, Shield, Timer } from 'lucide-react';

/** Live wait time — recalculates every second from entry_time.
 *  Never stores a static value; always: current_time - entry_time. */
const LiveWaitTime = memo(({ entryTime, status }) => {
    const [display, setDisplay] = useState('00:00');

    useEffect(() => {
        if (!entryTime || status === 'Exited' || status === 'COMPLETED') {
            setDisplay('--:--');
            return;
        }

        const calc = () => {
            const entry = new Date(entryTime);
            const nowMs = Date.now();
            const diffSec = Math.max(0, Math.floor((nowMs - entry.getTime()) / 1000));
            const hrs = Math.floor(diffSec / 3600);
            const mins = Math.floor((diffSec % 3600) / 60);
            const secs = diffSec % 60;
            if (hrs > 0) {
                setDisplay(`${String(hrs).padStart(2, '0')}:${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`);
            } else {
                setDisplay(`${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`);
            }
        };

        calc();
        const timer = setInterval(calc, 1000);
        return () => clearInterval(timer);
    }, [entryTime, status]);

    return <span>{display}</span>;
});

const StatusBadge = ({ status }) => {
    const config = {
        'Arrived':   { bg: 'bg-blue-500/20',   text: 'text-blue-400',   border: 'border-blue-500/30',   icon: Navigation },
        'WAITING':   { bg: 'bg-yellow-500/20',  text: 'text-yellow-400', border: 'border-yellow-500/30', icon: Clock, pulse: true },
        'Loading':   { bg: 'bg-orange-500/20',  text: 'text-orange-400', border: 'border-orange-500/30', icon: Loader },
        'COMPLETED': { bg: 'bg-green-500/20',   text: 'text-green-400',  border: 'border-green-500/30',  icon: CheckCircle },
        'Exited':    { bg: 'bg-slate-500/20',   text: 'text-slate-400',  border: 'border-slate-500/30',  icon: LogOut },
        'ALERT':     { bg: 'bg-red-500/20',     text: 'text-red-400',    border: 'border-red-500/30',    icon: AlertTriangle, pulse: true }
    };

    const c = config[status] || { bg: 'bg-slate-500/20', text: 'text-slate-400', border: 'border-slate-500/30', icon: Navigation };
    const Icon = c.icon;

    return (
        <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold border ${c.bg} ${c.text} ${c.border} ${c.pulse ? 'animate-status-pulse' : ''}`}>
            <Icon className="w-3 h-3" />
            <span className="uppercase tracking-wider text-[10px]">{status}</span>
        </span>
    );
};

const ConfidenceBadge = ({ confidence }) => {
    if (confidence == null) return <span className="text-slate-600 text-xs">—</span>;
    const pct = Math.round(confidence * 100);
    const color = pct >= 80 ? 'text-green-400' : pct >= 50 ? 'text-yellow-400' : 'text-red-400';
    const bg    = pct >= 80 ? 'bg-green-500/10' : pct >= 50 ? 'bg-yellow-500/10' : 'bg-red-500/10';
    const border = pct >= 80 ? 'border-green-500/20' : pct >= 50 ? 'border-yellow-500/20' : 'border-red-500/20';
    return (
        <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-mono font-bold border ${color} ${bg} ${border}`}>
            <Shield className="w-3 h-3" />
            {pct}%
        </span>
    );
};

export default function VehicleTable({ vehicles }) {
    return (
        <div className="bg-slate-800/60 backdrop-blur-md rounded-xl border border-slate-700/50 flex flex-col flex-1 overflow-hidden min-h-[300px]">
            {/* Header */}
            <div className="p-4 border-b border-slate-700/50 flex justify-between items-center">
                <div className="flex items-center gap-2">
                    <Timer className="w-4 h-4 text-cyan-400" />
                    <h2 className="font-semibold text-slate-200 text-sm uppercase tracking-wider">Live Vehicle Tracking</h2>
                </div>
                <span className="text-[10px] text-slate-500 font-mono bg-slate-900/50 px-2 py-0.5 rounded-full border border-slate-700/50">
                    {vehicles.length} records
                </span>
            </div>

            {/* Table */}
            <div className="flex-1 overflow-auto">
                <table className="w-full text-left border-collapse">
                    <thead className="bg-slate-900/60 sticky top-0 z-10 backdrop-blur-md">
                        <tr>
                            <th className="py-3 px-4 text-[10px] font-bold text-slate-500 uppercase tracking-[0.15em]">Plate Number</th>
                            <th className="py-3 px-4 text-[10px] font-bold text-slate-500 uppercase tracking-[0.15em] hidden md:table-cell">Driver / Carrier</th>
                            <th className="py-3 px-4 text-[10px] font-bold text-slate-500 uppercase tracking-[0.15em]">Entry Time</th>
                            <th className="py-3 px-4 text-[10px] font-bold text-slate-500 uppercase tracking-[0.15em] hidden lg:table-cell">Dock</th>
                            <th className="py-3 px-4 text-[10px] font-bold text-slate-500 uppercase tracking-[0.15em]">Wait Time</th>
                            <th className="py-3 px-4 text-[10px] font-bold text-slate-500 uppercase tracking-[0.15em]">Confidence</th>
                            <th className="py-3 px-4 text-[10px] font-bold text-slate-500 uppercase tracking-[0.15em]">Status</th>
                        </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-700/30">
                        {vehicles.length === 0 ? (
                            <tr>
                                <td colSpan="7" className="py-12 text-center text-slate-500">
                                    <div className="flex flex-col items-center gap-2">
                                        <Timer className="w-8 h-8 opacity-30" />
                                        <span className="text-sm">No active vehicles recorded today.</span>
                                    </div>
                                </td>
                            </tr>
                        ) : (
                            vehicles.map((vehicle) => (
                                <tr
                                    key={vehicle.id}
                                    className={`hover:bg-slate-700/20 transition-colors duration-200 group ${
                                        vehicle.status === 'WAITING' ? 'animate-row-pulse' : ''
                                    } ${vehicle.status === 'ALERT' ? 'bg-red-500/[0.02]' : ''}`}
                                >
                                    <td className="py-3 px-4">
                                        <div className="font-mono text-sm font-bold text-slate-200 group-hover:text-white transition-colors tracking-wide">
                                            {vehicle.plate_number}
                                        </div>
                                    </td>
                                    <td className="py-3 px-4 hidden md:table-cell">
                                        <div className="text-sm text-slate-400">{vehicle.driver_name || 'Unassigned'}</div>
                                    </td>
                                    <td className="py-3 px-4">
                                        <div className="text-sm text-slate-300 font-mono">
                                            {new Date(vehicle.entry_time).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                                        </div>
                                    </td>
                                    <td className="py-3 px-4 hidden lg:table-cell">
                                        <div className="text-sm text-slate-400">{vehicle.dock || '---'}</div>
                                    </td>
                                    <td className="py-3 px-4">
                                        <div className="text-sm font-mono font-bold text-cyan-400">
                                            <LiveWaitTime entryTime={vehicle.entry_time} status={vehicle.status} />
                                        </div>
                                    </td>
                                    <td className="py-3 px-4">
                                        <ConfidenceBadge confidence={vehicle.confidence} />
                                    </td>
                                    <td className="py-3 px-4">
                                        <StatusBadge status={vehicle.status} />
                                    </td>
                                </tr>
                            ))
                        )}
                    </tbody>
                </table>
            </div>
        </div>
    );
}
