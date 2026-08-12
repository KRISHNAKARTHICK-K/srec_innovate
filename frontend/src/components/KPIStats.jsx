import React from 'react';
import { LogIn, PackageCheck, AlertCircle, Warehouse, TrendingUp } from 'lucide-react';

const StatCard = ({ title, value, icon: Icon, colorClass, glowClass, highlight = false }) => (
    <div className={`relative p-4 rounded-xl flex items-center gap-4 border overflow-hidden transition-all duration-300 hover:scale-[1.02] hover:shadow-lg ${
        highlight 
            ? 'bg-slate-800/80 border-yellow-500/30 shadow-[0_0_15px_rgba(234,179,8,0.08)]' 
            : 'bg-slate-800/60 backdrop-blur-md border-slate-700/50'
    }`}>
        {/* Accent bar */}
        <div className={`absolute top-0 left-0 w-1 h-full rounded-r ${colorClass.replace('text-', 'bg-')}`} />
        
        {/* Subtle gradient background */}
        <div className={`absolute inset-0 opacity-[0.03] bg-gradient-to-br ${colorClass.replace('text-', 'from-')} to-transparent`} />
        
        <div className={`relative p-3 rounded-xl ${colorClass.replace('text-', 'bg-').replace('-500', '-500/15')} border ${colorClass.replace('text-', 'border-').replace('-500', '-500/20')} flex-shrink-0`}>
            <Icon className={`w-7 h-7 ${colorClass}`} />
        </div>
        <div className="relative">
            <div className="text-[11px] text-slate-400 font-medium uppercase tracking-wider">{title}</div>
            <div className="text-3xl font-bold tracking-tight mt-0.5 text-white">{value}</div>
        </div>
        {highlight && (
            <div className="absolute top-2 right-2">
                <span className="flex h-2 w-2">
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-yellow-400 opacity-75" />
                    <span className="relative inline-flex rounded-full h-2 w-2 bg-yellow-500" />
                </span>
            </div>
        )}
    </div>
);

export default function KPIStats({ data }) {
    return (
        <div className="grid grid-cols-4 gap-4">
            <StatCard
                title="Total Vehicles Today"
                value={data.vehiclesToday}
                icon={LogIn}
                colorClass="text-blue-500"
            />
            <StatCard
                title="Currently Inside"
                value={data.vehiclesInside}
                icon={Warehouse}
                colorClass="text-purple-500"
            />
            <StatCard
                title="Completed Delivery"
                value={data.completedDelivery}
                icon={PackageCheck}
                colorClass="text-green-500"
            />
            <StatCard
                title="Waiting at Gate"
                value={data.waitingAtGate}
                icon={AlertCircle}
                colorClass="text-yellow-500"
                highlight={data.waitingAtGate > 0}
            />
        </div>
    );
}
