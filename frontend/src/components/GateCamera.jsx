import React, { useMemo, useState, useEffect } from 'react';
import { Camera, Crosshair, Eye, Radio } from 'lucide-react';

/** Small live timer for the camera overlay — updates every second */
const LiveTimer = ({ entryTime }) => {
    const [elapsed, setElapsed] = useState('00:00');
    useEffect(() => {
        if (!entryTime) return;
        const calc = () => {
            const diff = Math.max(0, Math.floor((Date.now() - new Date(entryTime).getTime()) / 1000));
            const m = Math.floor(diff / 60);
            const s = diff % 60;
            setElapsed(`${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`);
        };
        calc();
        const t = setInterval(calc, 1000);
        return () => clearInterval(t);
    }, [entryTime]);
    return <span>{elapsed}</span>;
};

export default function GateCamera({ vehicles }) {
    const latestArrival = useMemo(() => {
        return vehicles.find(v => v.status === 'Arrived' || v.status === 'WAITING' || v.status === 'ALERT');
    }, [vehicles]);

    const confPct = latestArrival ? Math.round((latestArrival.confidence || 0) * 100) : 0;

    return (
        <div className="bg-slate-800/60 backdrop-blur-md rounded-xl border border-slate-700/50 flex flex-col flex-1 overflow-hidden min-h-[300px]">
            {/* Header */}
            <div className="p-3 border-b border-slate-700/50 flex justify-between items-center">
                <div className="flex items-center gap-2">
                    <Camera className="w-4 h-4 text-cyan-400" />
                    <h2 className="font-semibold text-slate-200 text-sm uppercase tracking-wider">Gate Camera Feed</h2>
                </div>
                <div className="flex items-center gap-2">
                    <span className="flex h-2 w-2 relative">
                        <span className="animate-ping absolute inline-flex h-2 w-2 rounded-full bg-red-400 opacity-75"></span>
                        <span className="relative inline-flex rounded-full h-2 w-2 bg-red-500"></span>
                    </span>
                    <span className="text-xs text-red-400 font-mono font-semibold">REC</span>
                </div>
            </div>

            {/* Camera View */}
            <div className="relative flex-1 bg-black overflow-hidden flex flex-col justify-end p-4">
                {/* Grid overlay effect */}
                <div className="absolute inset-0 opacity-[0.03]"
                     style={{
                         backgroundImage: 'linear-gradient(rgba(255,255,255,0.1) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.1) 1px, transparent 1px)',
                         backgroundSize: '20px 20px'
                     }}
                />

                {/* Radial vignette */}
                <div className="absolute inset-0 opacity-30 bg-[radial-gradient(ellipse_at_center,_var(--tw-gradient-stops))] from-slate-700 via-slate-900 to-black"></div>

                {/* Scanning Line — uses keyframes from index.css */}
                <div className="absolute inset-x-0 h-0.5 bg-green-500/60 shadow-[0_0_15px_rgba(34,197,94,0.8),0_0_30px_rgba(34,197,94,0.4)] animate-[scan_3s_linear_infinite]"></div>

                {/* Corner crosshairs */}
                <div className="absolute top-3 left-3 w-8 h-8 border-l-2 border-t-2 border-green-500/50"></div>
                <div className="absolute top-3 right-3 w-8 h-8 border-r-2 border-t-2 border-green-500/50"></div>
                <div className="absolute bottom-3 left-3 w-8 h-8 border-l-2 border-b-2 border-green-500/50"></div>
                <div className="absolute bottom-3 right-3 w-8 h-8 border-r-2 border-b-2 border-green-500/50"></div>

                {/* Timestamp overlay */}
                <div className="absolute top-4 right-12 text-[10px] font-mono text-green-500/60">
                    CAM-01 | GATE-A
                </div>

                {latestArrival ? (
                    <div className="relative z-10 bg-slate-900/85 backdrop-blur-md border border-green-500/30 rounded-lg p-4 w-full shadow-[0_0_25px_rgba(34,197,94,0.12)] animate-slide-in">
                        {/* TARGET LOCKED banner */}
                        <div className="flex justify-between items-center mb-3">
                            <div className="flex items-center gap-2 text-green-400">
                                <Crosshair className="w-5 h-5 animate-pulse" />
                                <span className="font-mono text-xs tracking-[0.3em] uppercase font-bold">Target Locked</span>
                            </div>
                            <div className="flex items-center gap-1.5 text-green-500/50">
                                <Eye className="w-3.5 h-3.5" />
                                <span className="text-[10px] font-mono">TRACKING</span>
                            </div>
                        </div>

                        {/* Plate Number — large */}
                        <div className="text-3xl font-bold font-mono text-white mb-3 tracking-[0.15em] glow-text">
                            {latestArrival.plate_number}
                        </div>

                        {/* Stats row */}
                        <div className="grid grid-cols-3 gap-2 text-xs font-mono">
                            <div className="bg-slate-800/80 rounded-md px-2.5 py-2 border border-slate-700/50">
                                <div className="text-slate-500 mb-0.5 text-[10px]">CONF</div>
                                <div className={`font-bold text-sm ${confPct >= 80 ? 'text-green-400' : confPct >= 50 ? 'text-yellow-400' : 'text-red-400'}`}>
                                    {confPct}%
                                </div>
                            </div>
                            <div className="bg-slate-800/80 rounded-md px-2.5 py-2 border border-slate-700/50">
                                <div className="text-slate-500 mb-0.5 text-[10px]">STATUS</div>
                                <div className={`font-bold text-sm uppercase ${
                                    latestArrival.status === 'WAITING' ? 'text-yellow-400 animate-status-pulse' 
                                    : latestArrival.status === 'ALERT' ? 'text-red-400 animate-status-pulse' 
                                    : 'text-blue-400'
                                }`}>
                                    {latestArrival.status}
                                </div>
                            </div>
                            <div className="bg-slate-800/80 rounded-md px-2.5 py-2 border border-slate-700/50">
                                <div className="text-slate-500 mb-0.5 text-[10px]">WAIT</div>
                                <div className="font-bold text-sm text-cyan-400">
                                    <LiveTimer entryTime={latestArrival.entry_time} />
                                </div>
                            </div>
                        </div>
                    </div>
                ) : (
                    <div className="relative z-10 flex flex-col items-center justify-center h-full text-slate-600 gap-3">
                        <div className="p-4 rounded-full border border-slate-700/30 bg-slate-800/30">
                            <Radio className="w-8 h-8 opacity-40" />
                        </div>
                        <span className="text-xs uppercase tracking-[0.3em] font-medium text-slate-500">Awaiting Vehicle</span>
                        <span className="text-[10px] font-mono text-slate-600">SCANNING GATE-A</span>
                    </div>
                )}
            </div>
        </div>
    );
}
