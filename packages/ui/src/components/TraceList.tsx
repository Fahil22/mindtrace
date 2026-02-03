'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import { motion } from 'framer-motion';

interface Trace {
    traceId: string;
    startTime: string;
    durationMs: number | null;
    spanCount: number;
    agentId: string | null;
    rootSpanName: string | null;
    hasErrors: boolean;
}

export function TraceList() {
    const [traces, setTraces] = useState<Trace[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        async function fetchTraces() {
            try {
                const res = await fetch('/api/proxy/api/traces');
                if (!res.ok) throw new Error('Failed to fetch traces');
                const data = await res.json();
                setTraces(data.traces || []);
            } catch (err) {
                setError(err instanceof Error ? err.message : 'Unknown error');
            } finally {
                setLoading(false);
            }
        }
        fetchTraces();
    }, []);

    if (loading) {
        return (
            <div className="flex items-center justify-center h-64">
                <div className="flex flex-col items-center gap-4">
                    <div className="w-8 h-8 border-2 border-primary border-t-transparent rounded-full animate-spin" />
                    <p className="text-muted-foreground">Loading traces...</p>
                </div>
            </div>
        );
    }

    if (error) {
        return (
            <div className="rounded-lg border border-destructive/50 bg-destructive/10 p-6 text-center">
                <p className="text-destructive font-medium">Error loading traces</p>
                <p className="text-sm text-muted-foreground mt-1">{error}</p>
                <p className="text-xs text-muted-foreground mt-4">
                    Make sure the MindTrace server is running on port 8000
                </p>
            </div>
        );
    }

    if (traces.length === 0) {
        return (
            <div className="rounded-lg border border-border bg-card p-12 text-center">
                <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-muted flex items-center justify-center">
                    <svg className="w-8 h-8 text-muted-foreground" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                    </svg>
                </div>
                <h3 className="text-lg font-medium mb-2">No traces yet</h3>
                <p className="text-muted-foreground text-sm max-w-md mx-auto">
                    Start instrumenting your AI agent with the MindTrace SDK to see traces appear here.
                </p>
                <pre className="mt-6 p-4 rounded-lg bg-muted text-left text-xs overflow-x-auto max-w-md mx-auto">
                    <code>{`from mindtrace import thought, action

@thought("Planning response")
async def think(query):
    # Your agent logic
    pass`}</code>
                </pre>
            </div>
        );
    }

    return (
        <div className="space-y-3">
            {traces.map((trace, index) => (
                <motion.div
                    key={trace.traceId}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: index * 0.05 }}
                >
                    <Link
                        href={`/trace/${trace.traceId}`}
                        className="block rounded-lg border border-border bg-card p-4 hover:border-primary/50 hover:bg-card/80 transition-all group"
                    >
                        <div className="flex items-center justify-between">
                            <div className="flex items-center gap-4">
                                {/* Status indicator */}
                                <div className={`w-3 h-3 rounded-full ${trace.hasErrors ? 'bg-destructive' : 'bg-green-500'}`} />

                                {/* Trace info */}
                                <div>
                                    <h3 className="font-medium group-hover:text-primary transition-colors">
                                        {trace.rootSpanName || 'Unknown Operation'}
                                    </h3>
                                    <p className="text-sm text-muted-foreground">
                                        {trace.agentId && <span className="text-primary">{trace.agentId}</span>}
                                        {trace.agentId && ' • '}
                                        <code className="text-xs">{trace.traceId.slice(0, 16)}...</code>
                                    </p>
                                </div>
                            </div>

                            <div className="flex items-center gap-6 text-sm text-muted-foreground">
                                {/* Span count */}
                                <div className="flex items-center gap-2">
                                    <span className="font-medium text-foreground">{trace.spanCount}</span>
                                    <span>spans</span>
                                </div>

                                {/* Duration */}
                                {trace.durationMs !== null && (
                                    <div className="w-24 text-right">
                                        <span className="font-medium text-foreground">
                                            {trace.durationMs < 1000
                                                ? `${trace.durationMs.toFixed(1)}ms`
                                                : `${(trace.durationMs / 1000).toFixed(2)}s`}
                                        </span>
                                    </div>
                                )}

                                {/* Time */}
                                <div className="w-32 text-right">
                                    {new Date(trace.startTime).toLocaleTimeString()}
                                </div>

                                {/* Arrow */}
                                <svg
                                    className="w-5 h-5 opacity-0 group-hover:opacity-100 transition-opacity"
                                    fill="none"
                                    viewBox="0 0 24 24"
                                    stroke="currentColor"
                                >
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                                </svg>
                            </div>
                        </div>
                    </Link>
                </motion.div>
            ))}
        </div>
    );
}
