import React, { useMemo } from 'react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell, PieChart, Pie, Legend } from 'recharts';
import { PieChart as PieIcon, BarChart3 } from 'lucide-react';

export default function AnalyticsCharts({ vehicles, analytics }) {

    // ── Pie chart: status distribution from real vehicle data ──
    const statusData = useMemo(() => {
        const counts = { Arrived: 0, WAITING: 0, Loading: 0, COMPLETED: 0, Exited: 0, ALERT: 0 };
        vehicles.forEach(v => {
            if (counts[v.status] !== undefined) {
                counts[v.status]++;
            } else {
                counts[v.status] = 1;
            }
        });

        return [
            { name: 'Arrived',   value: counts.Arrived,   color: '#3b82f6' },
            { name: 'Waiting',   value: counts.WAITING,   color: '#eab308' },
            { name: 'Loading',   value: counts.Loading,   color: '#f97316' },
            { name: 'Alert',     value: counts.ALERT,     color: '#ef4444' },
            { name: 'Completed', value: counts.COMPLETED, color: '#22c55e' },
            { name: 'Exited',    value: counts.Exited,    color: '#64748b' },
        ].filter(item => item.value > 0);
    }, [vehicles]);

    // ── Bar chart: KPI summary from analytics prop ──
    const kpiData = useMemo(() => {
        if (!analytics) return [];
        return [
            { name: 'Today',     value: analytics.vehiclesToday    || 0, color: '#3b82f6' },
            { name: 'Inside',    value: analytics.vehiclesInside   || 0, color: '#a855f7' },
            { name: 'Completed', value: analytics.completedDelivery|| 0, color: '#22c55e' },
            { name: 'Waiting',   value: analytics.waitingAtGate    || 0, color: '#eab308' },
        ];
    }, [analytics]);

    const CustomTooltip = ({ active, payload }) => {
        if (active && payload && payload.length) {
            return (
                <div className="bg-slate-900 border border-slate-700 p-2.5 rounded-lg shadow-xl backdrop-blur-md">
                    <p className="font-semibold text-slate-200 text-sm">{payload[0].name}</p>
                    <p className="text-slate-400 text-xs mt-0.5">Count: <span className="text-white font-mono font-bold">{payload[0].value}</span></p>
                </div>
            );
        }
        return null;
    };

    return (
        <div className="bg-slate-800/60 backdrop-blur-md rounded-xl border border-slate-700/50 flex flex-col flex-1 overflow-hidden min-h-[400px]">
            {/* Header */}
            <div className="p-4 border-b border-slate-700/50">
                <h2 className="font-semibold text-slate-200 flex items-center gap-2 text-sm">
                    <PieIcon className="w-4 h-4 text-purple-400" />
                    <span className="uppercase tracking-wider">Analytics</span>
                </h2>
            </div>

            <div className="flex-1 p-4 flex flex-col gap-4 min-h-0">
                {/* KPI Bar Chart — from real analytics data */}
                <div className="flex-1 min-h-[140px]">
                    <div className="flex items-center gap-1.5 mb-2">
                        <BarChart3 className="w-3 h-3 text-slate-500" />
                        <span className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold">KPI Overview</span>
                    </div>
                    {kpiData.length > 0 ? (
                        <ResponsiveContainer width="100%" height="85%">
                            <BarChart data={kpiData} barCategoryGap="20%">
                                <XAxis
                                    dataKey="name"
                                    tick={{ fill: '#64748b', fontSize: 10 }}
                                    axisLine={false}
                                    tickLine={false}
                                />
                                <YAxis
                                    tick={{ fill: '#475569', fontSize: 10 }}
                                    axisLine={false}
                                    tickLine={false}
                                    width={25}
                                    allowDecimals={false}
                                />
                                <Tooltip content={<CustomTooltip />} cursor={{ fill: 'rgba(255,255,255,0.03)' }} />
                                <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                                    {kpiData.map((entry, index) => (
                                        <Cell key={`bar-${index}`} fill={entry.color} />
                                    ))}
                                </Bar>
                            </BarChart>
                        </ResponsiveContainer>
                    ) : (
                        <div className="flex items-center justify-center h-full text-slate-600 text-xs">Loading data...</div>
                    )}
                </div>

                {/* Divider */}
                <div className="border-t border-slate-700/30" />

                {/* Status Distribution Pie — from real vehicle data */}
                <div className="flex-1 min-h-[160px]">
                    <div className="flex items-center gap-1.5 mb-2">
                        <PieIcon className="w-3 h-3 text-slate-500" />
                        <span className="text-[10px] uppercase tracking-wider text-slate-500 font-semibold">Status Distribution</span>
                    </div>
                    {statusData.length > 0 ? (
                        <ResponsiveContainer width="100%" height="85%">
                            <PieChart>
                                <Pie
                                    data={statusData}
                                    innerRadius={45}
                                    outerRadius={65}
                                    paddingAngle={4}
                                    dataKey="value"
                                    stroke="none"
                                >
                                    {statusData.map((entry, index) => (
                                        <Cell key={`cell-${index}`} fill={entry.color} />
                                    ))}
                                </Pie>
                                <Tooltip content={<CustomTooltip />} />
                                <Legend
                                    verticalAlign="bottom"
                                    height={30}
                                    iconType="circle"
                                    iconSize={6}
                                    wrapperStyle={{ fontSize: '10px', color: '#94a3b8' }}
                                />
                            </PieChart>
                        </ResponsiveContainer>
                    ) : (
                        <div className="flex items-center justify-center h-full text-slate-600 text-xs">
                            Awaiting vehicle data
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
