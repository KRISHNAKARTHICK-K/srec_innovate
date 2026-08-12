import React from 'react';
import { AlertCircle, AlertTriangle, Info, CheckCircle, ShieldAlert } from 'lucide-react';

export default function AlertsPanel({ alerts }) {
    return (
        <div className="bg-slate-800/60 backdrop-blur-md rounded-xl border border-slate-700/50 flex flex-col flex-1 overflow-hidden min-h-[300px]">
            {/* Header */}
            <div className="p-3 border-b border-slate-700/50 flex justify-between items-center">
                <div className="flex items-center gap-2">
                    <ShieldAlert className="w-4 h-4 text-red-400" />
                    <h2 className="font-semibold text-slate-200 text-sm uppercase tracking-wider">System Alerts</h2>
                </div>
                {alerts.length > 0 && (
                    <span className="bg-red-500/20 text-red-400 text-[10px] px-2.5 py-0.5 rounded-full font-bold border border-red-500/30">
                        {alerts.length}
                    </span>
                )}
            </div>

            {/* Alert List */}
            <div className="flex-1 overflow-y-auto p-3 space-y-2.5">
                {alerts.length === 0 ? (
                    <div className="flex flex-col items-center justify-center h-full text-slate-500 gap-2 opacity-40 pt-10">
                        <CheckCircle className="w-10 h-10" />
                        <span className="text-sm font-medium">All Systems Nominal</span>
                        <span className="text-[10px] font-mono text-slate-600">NO ACTIVE ALERTS</span>
                    </div>
                ) : (
                    alerts.map((alert, i) => (
                        <div
                            key={alert.id || i}
                            className={`p-3 rounded-lg border flex gap-3 animate-slide-in transition-all ${
                                alert.severity === 'Red'
                                    ? 'bg-red-500/[0.06] border-red-500/25'
                                    : 'bg-yellow-500/[0.06] border-yellow-500/25'
                            }`}
                        >
                            <div className="mt-0.5 flex-shrink-0">
                                {alert.severity === 'Red' ? (
                                    <div className="p-1 rounded bg-red-500/10">
                                        <AlertCircle className="w-4 h-4 text-red-400" />
                                    </div>
                                ) : (
                                    <div className="p-1 rounded bg-yellow-500/10">
                                        <Info className="w-4 h-4 text-yellow-400" />
                                    </div>
                                )}
                            </div>
                            <div className="flex-1 min-w-0">
                                <div className="flex justify-between items-start gap-2">
                                    <h4 className={`text-sm font-bold ${
                                        alert.severity === 'Red' ? 'text-red-400' : 'text-yellow-400'
                                    }`}>
                                        {alert.alert_type}
                                    </h4>
                                    <span className="text-[10px] text-slate-500 font-mono flex-shrink-0">
                                        {new Date(alert.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                                    </span>
                                </div>
                                <p className="text-xs text-slate-400 mt-1 leading-relaxed">
                                    {alert.message}
                                </p>
                                {alert.plate_number && (
                                    <div className="mt-2 text-[10px] font-mono bg-slate-900/50 inline-block px-2 py-0.5 rounded text-slate-500 border border-slate-700/50">
                                        VEHICLE: <span className="text-slate-300 font-semibold">{alert.plate_number}</span>
                                    </div>
                                )}
                            </div>
                        </div>
                    ))
                )}
            </div>
        </div>
    );
}
