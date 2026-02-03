'use client';

import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';

interface SpanDetails {
    traceId: string;
    spanId: string;
    name: string;
    attributes: Record<string, any>;
    events: any[];
    status: string;
}

export function SpanDetails() {
    const [span, setSpan] = useState<SpanDetails | null>(null);
    const [activeTab, setActiveTab] = useState<'attributes' | 'events' | 'raw'>('attributes');

    // Listen for span selection events (would come from TimelineScrubber)
    useEffect(() => {
        const handler = (e: CustomEvent<SpanDetails>) => {
            setSpan(e.detail);
        };

        window.addEventListener('span-selected' as any, handler);
        return () => window.removeEventListener('span-selected' as any, handler);
    }, []);

    if (!span) {
        return (
            <div className="h-full flex items-center justify-center p-6 text-center">
                <div>
                    <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-muted flex items-center justify-center">
                        <svg className="w-8 h-8 text-muted-foreground" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M15 15l-2 5L9 9l11 4-5 2zm0 0l5 5M7.188 2.239l.777 2.897M5.136 7.965l-2.898-.777M13.95 4.05l-2.122 2.122m-5.657 5.656l-2.12 2.122" />
                        </svg>
                    </div>
                    <h3 className="font-medium">No span selected</h3>
                    <p className="text-sm text-muted-foreground mt-1">
                        Click on a span in the timeline to view its details
                    </p>
                </div>
            </div>
        );
    }

    return (
        <div className="h-full flex flex-col">
            {/* Header */}
            <div className="p-4 border-b border-border">
                <h2 className="font-semibold truncate" title={span.name}>
                    {span.name}
                </h2>
                <p className="text-xs text-muted-foreground font-mono mt-1">
                    {span.spanId}
                </p>
            </div>

            {/* Tabs */}
            <div className="flex border-b border-border">
                {(['attributes', 'events', 'raw'] as const).map((tab) => (
                    <button
                        key={tab}
                        onClick={() => setActiveTab(tab)}
                        className={`flex-1 px-4 py-2 text-sm font-medium transition-colors ${activeTab === tab
                                ? 'text-primary border-b-2 border-primary'
                                : 'text-muted-foreground hover:text-foreground'
                            }`}
                    >
                        {tab.charAt(0).toUpperCase() + tab.slice(1)}
                    </button>
                ))}
            </div>

            {/* Content */}
            <div className="flex-1 overflow-y-auto p-4">
                <AnimatePresence mode="wait">
                    {activeTab === 'attributes' && (
                        <motion.div
                            key="attributes"
                            initial={{ opacity: 0, x: -10 }}
                            animate={{ opacity: 1, x: 0 }}
                            exit={{ opacity: 0, x: 10 }}
                            className="space-y-3"
                        >
                            {Object.entries(span.attributes).map(([key, value]) => (
                                <div key={key} className="group">
                                    <div className="text-xs text-muted-foreground mb-0.5">{key}</div>
                                    <div className="text-sm font-mono bg-muted rounded px-2 py-1 break-all">
                                        {typeof value === 'object' ? JSON.stringify(value) : String(value)}
                                    </div>
                                </div>
                            ))}
                            {Object.keys(span.attributes).length === 0 && (
                                <p className="text-sm text-muted-foreground">No attributes</p>
                            )}
                        </motion.div>
                    )}

                    {activeTab === 'events' && (
                        <motion.div
                            key="events"
                            initial={{ opacity: 0, x: -10 }}
                            animate={{ opacity: 1, x: 0 }}
                            exit={{ opacity: 0, x: 10 }}
                            className="space-y-3"
                        >
                            {span.events.map((event, idx) => (
                                <div key={idx} className="border border-border rounded-lg p-3">
                                    <div className="font-medium text-sm">{event.name}</div>
                                    {event.attributes && (
                                        <pre className="text-xs text-muted-foreground mt-2 overflow-x-auto">
                                            {JSON.stringify(event.attributes, null, 2)}
                                        </pre>
                                    )}
                                </div>
                            ))}
                            {span.events.length === 0 && (
                                <p className="text-sm text-muted-foreground">No events</p>
                            )}
                        </motion.div>
                    )}

                    {activeTab === 'raw' && (
                        <motion.div
                            key="raw"
                            initial={{ opacity: 0, x: -10 }}
                            animate={{ opacity: 1, x: 0 }}
                            exit={{ opacity: 0, x: 10 }}
                        >
                            <pre className="text-xs p-3 bg-muted rounded-lg overflow-auto max-h-[calc(100vh-300px)]">
                                {JSON.stringify(span, null, 2)}
                            </pre>
                        </motion.div>
                    )}
                </AnimatePresence>
            </div>

            {/* Actions */}
            <div className="p-4 border-t border-border">
                <button className="w-full py-2 px-4 rounded-lg bg-primary/10 text-primary hover:bg-primary/20 transition-colors text-sm font-medium">
                    Fork from this point
                </button>
            </div>
        </div>
    );
}
