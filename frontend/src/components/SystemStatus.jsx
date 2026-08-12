import React from 'react';
import { Camera, Cpu, FileText, Database, Activity } from 'lucide-react';

const statusItems = [
    { key: 'camera',       label: 'Camera',       icon: Camera,   okValue: 'Connected' },
    { key: 'ai_detection', label: 'AI Detection',  icon: Cpu,      okValue: 'Active' },
    { key: 'ocr_engine',   label: 'OCR Engine',    icon: FileText, okValue: 'Running' },
    { key: 'database',     label: 'Database',      icon: Database, okValue: 'Connected' },
];

export default function SystemStatus({ status }) {
    return (
        <div className="bg-slate-800/60 backdrop-blur-md rounded-xl border border-slate-700/50 p-4">
            <div className="flex items-center gap-2 mb-3">
                <Activity className="w-4 h-4 text-cyan-400" />
                <h2 className="text-sm font-semibold text-slate-200 uppercase tracking-wider">System Status</h2>
            </div>
            <div className="grid grid-cols-4 gap-3">
                {statusItems.map(item => {
                    const value = status?.[item.key] || 'Unknown';
                    const isOk = value === item.okValue;
                    const Icon = item.icon;
                    return (
                        <div
                            key={item.key}
                            className={`flex items-center gap-2.5 px-3 py-2 rounded-lg border transition-all ${
                                isOk
                                    ? 'bg-green-500/5 border-green-500/20'
                                    : 'bg-red-500/5 border-red-500/20'
                            }`}
                        >
                            <div className={`p-1.5 rounded-md ${isOk ? 'bg-green-500/10' : 'bg-red-500/10'}`}>
                                <Icon className={`w-3.5 h-3.5 ${isOk ? 'text-green-400' : 'text-red-400'}`} />
                            </div>
                            <div className="flex flex-col">
                                <span className="text-[10px] text-slate-500 uppercase tracking-wider font-medium">{item.label}</span>
                                <span className={`text-xs font-semibold ${isOk ? 'text-green-400' : 'text-red-400'}`}>
                                    {value}
                                </span>
                            </div>
                            <div className={`ml-auto ${isOk ? 'status-dot-connected' : 'status-dot-disconnected'}`} />
                        </div>
                    );
                })}
            </div>
        </div>
    );
}
