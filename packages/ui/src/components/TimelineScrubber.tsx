'use client';

import { useState, useMemo, useRef, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';

interface Span {
    traceId: string;
    spanId: string;
    parentSpanId?: string;
    name: string;
    kind: string;
    startTimeUnixNano: number;
    endTimeUnixNano?: number;
    attributes: Record<string, any>;
    events: any[];
    status: string;
    statusMessage?: string;
    relativeStartMs: number;
    relativeEndMs: number;
    durationMs: number;
}

interface Timeline {
    startTimeUnixNano: number;
    endTimeUnixNano: number;
    durationMs: number;
}

interface TimelineScrubberProps {
    spans: Span[];
    timeline: Timeline | null;
    traceId: string;
}

function getSpanType(span: Span): 'thought' | 'action' | 'observation' | 'default' {
    const opName = span.attributes['gen_ai.operation.name'] || '';
    if (opName === 'reasoning' || span.name.includes('reasoning')) return 'thought';
    if (opName === 'execute_tool' || span.name.includes('tool')) return 'action';
    if (opName === 'observe' || span.name.includes('observe')) return 'observation';
    return 'default';
}

function getSpanColor(type: 'thought' | 'action' | 'observation' | 'default') {
    switch (type) {
        case 'thought': return 'span-thought';
        case 'action': return 'span-action';
        case 'observation': return 'span-observation';
        default: return 'bg-secondary';
    }
}

export function TimelineScrubber({ spans, timeline, traceId }: TimelineScrubberProps) {
    const [playheadPosition, setPlayheadPosition] = useState(0);
    const [selectedSpan, setSelectedSpan] = useState<Span | null>(null);
    const [isPlaying, setIsPlaying] = useState(false);
    const [zoom, setZoom] = useState(1);
    const timelineRef = useRef<HTMLDivElement>(null);

    const totalDuration = timeline?.durationMs || 1;

    // Build span hierarchy
    const { rows, maxDepth } = useMemo(() => {
        const spanMap = new Map<string, Span>();
        const childrenMap = new Map<string, string[]>();
        const depthMap = new Map<string, number>();

        spans.forEach(span => {
            spanMap.set(span.spanId, span);
            const parentId = span.parentSpanId || '';
            if (!childrenMap.has(parentId)) {
                childrenMap.set(parentId, []);
            }
            childrenMap.get(parentId)!.push(span.spanId);
        });

        // Calculate depths
        function calculateDepth(spanId: string, depth: number) {
            depthMap.set(spanId, depth);
            const children = childrenMap.get(spanId) || [];
            children.forEach(childId => calculateDepth(childId, depth + 1));
        }

        // Find root spans
        const rootSpans = spans.filter(s => !s.parentSpanId || !spanMap.has(s.parentSpanId));
        rootSpans.forEach(root => calculateDepth(root.spanId, 0));

        // Create rows based on depth
        const rows: Span[][] = [];
        spans.forEach(span => {
            const depth = depthMap.get(span.spanId) || 0;
            if (!rows[depth]) rows[depth] = [];
            rows[depth].push(span);
        });

        return { rows, maxDepth: rows.length };
    }, [spans]);

    // Handle timeline click
    const handleTimelineClick = useCallback((e: React.MouseEvent) => {
        if (!timelineRef.current) return;
        const rect = timelineRef.current.getBoundingClientRect();
        const x = e.clientX - rect.left;
        const percentage = x / rect.width;
        setPlayheadPosition(Math.max(0, Math.min(100, percentage * 100)));
    }, []);

    // Handle span click
    const handleSpanClick = useCallback((span: Span, e: React.MouseEvent) => {
        e.stopPropagation();
        setSelectedSpan(span);
        // Move playhead to span start
        const spanStart = (span.relativeStartMs / totalDuration) * 100;
        setPlayheadPosition(spanStart);
    }, [totalDuration]);

    // Play animation
    const handlePlay = useCallback(() => {
        if (isPlaying) {
            setIsPlaying(false);
            return;
        }

        setIsPlaying(true);
        const startPos = playheadPosition;
        const startTime = Date.now();
        const animDuration = 5000; // 5 seconds for full timeline

        function animate() {
            const elapsed = Date.now() - startTime;
            const progress = elapsed / animDuration;

            if (progress >= 1) {
                setPlayheadPosition(100);
                setIsPlaying(false);
                return;
            }

            setPlayheadPosition(startPos + (100 - startPos) * progress);
            requestAnimationFrame(animate);
        }

        requestAnimationFrame(animate);
    }, [isPlaying, playheadPosition]);

    // Calculate current time from playhead position
    const currentTimeMs = (playheadPosition / 100) * totalDuration;

    return (
        <div className="flex flex-col h-full bg-background">
            {/* Controls bar */}
            <div className="flex items-center gap-4 px-4 py-2 border-b border-border bg-card/50">
                <button
                    onClick={handlePlay}
                    className="w-10 h-10 rounded-full bg-primary hover:bg-primary/90 flex items-center justify-center transition-colors"
                >
                    {isPlaying ? (
                        <svg className="w-4 h-4 text-primary-foreground" fill="currentColor" viewBox="0 0 24 24">
                            <rect x="6" y="4" width="4" height="16" rx="1" />
                            <rect x="14" y="4" width="4" height="16" rx="1" />
                        </svg>
                    ) : (
                        <svg className="w-4 h-4 text-primary-foreground ml-0.5" fill="currentColor" viewBox="0 0 24 24">
                            <polygon points="5,3 19,12 5,21" />
                        </svg>
                    )}
                </button>

                {/* Time display */}
                <div className="font-mono text-sm">
                    <span className="text-foreground">{currentTimeMs.toFixed(1)}ms</span>
                    <span className="text-muted-foreground"> / {totalDuration.toFixed(1)}ms</span>
                </div>

                {/* Zoom controls */}
                <div className="flex items-center gap-2 ml-auto">
                    <button
                        onClick={() => setZoom(z => Math.max(0.5, z - 0.25))}
                        className="w-8 h-8 rounded bg-secondary hover:bg-secondary/80 flex items-center justify-center"
                    >
                        −
                    </button>
                    <span className="text-sm text-muted-foreground w-12 text-center">{(zoom * 100).toFixed(0)}%</span>
                    <button
                        onClick={() => setZoom(z => Math.min(4, z + 0.25))}
                        className="w-8 h-8 rounded bg-secondary hover:bg-secondary/80 flex items-center justify-center"
                    >
                        +
                    </button>
                </div>

                {/* Legend */}
                <div className="flex items-center gap-4 text-sm">
                    <div className="flex items-center gap-1.5">
                        <div className="w-3 h-3 rounded span-thought" />
                        <span className="text-muted-foreground">Thought</span>
                    </div>
                    <div className="flex items-center gap-1.5">
                        <div className="w-3 h-3 rounded span-action" />
                        <span className="text-muted-foreground">Action</span>
                    </div>
                    <div className="flex items-center gap-1.5">
                        <div className="w-3 h-3 rounded span-observation" />
                        <span className="text-muted-foreground">Observation</span>
                    </div>
                </div>
            </div>

            {/* Timeline area */}
            <div className="flex-1 overflow-auto">
                <div
                    ref={timelineRef}
                    className="relative min-h-full p-4 cursor-crosshair"
                    style={{ width: `${100 * zoom}%` }}
                    onClick={handleTimelineClick}
                >
                    {/* Time ruler */}
                    <div className="h-6 border-b border-border mb-4 relative">
                        {[0, 25, 50, 75, 100].map((pct) => (
                            <div
                                key={pct}
                                className="absolute h-full flex flex-col justify-end"
                                style={{ left: `${pct}%`, transform: 'translateX(-50%)' }}
                            >
                                <div className="h-2 w-px bg-muted-foreground" />
                                <span className="text-[10px] text-muted-foreground mt-0.5">
                                    {((pct / 100) * totalDuration).toFixed(0)}ms
                                </span>
                            </div>
                        ))}
                    </div>

                    {/* Span rows */}
                    <div className="space-y-2">
                        {rows.map((row, rowIndex) => (
                            <div key={rowIndex} className="relative h-10">
                                {row.map((span) => {
                                    const left = (span.relativeStartMs / totalDuration) * 100;
                                    const width = Math.max(0.5, (span.durationMs / totalDuration) * 100);
                                    const type = getSpanType(span);
                                    const isSelected = selectedSpan?.spanId === span.spanId;

                                    return (
                                        <motion.div
                                            key={span.spanId}
                                            className={`absolute h-8 rounded cursor-pointer ${getSpanColor(type)} ${isSelected ? 'ring-2 ring-white ring-offset-2 ring-offset-background' : ''
                                                } hover:brightness-110 transition-all`}
                                            style={{
                                                left: `${left}%`,
                                                width: `${width}%`,
                                                minWidth: '8px',
                                            }}
                                            onClick={(e) => handleSpanClick(span, e)}
                                            whileHover={{ scale: 1.02 }}
                                            layoutId={span.spanId}
                                        >
                                            <div className="h-full px-2 flex items-center overflow-hidden">
                                                <span className="text-xs text-white font-medium truncate drop-shadow-md">
                                                    {span.name.split(' ').slice(1).join(' ') || span.name}
                                                </span>
                                            </div>
                                        </motion.div>
                                    );
                                })}
                            </div>
                        ))}
                    </div>

                    {/* Playhead */}
                    <motion.div
                        className="absolute top-0 bottom-0 w-0.5 playhead pointer-events-none z-10"
                        style={{ left: `${playheadPosition}%` }}
                        animate={{ left: `${playheadPosition}%` }}
                        transition={{ type: 'spring', stiffness: 300, damping: 30 }}
                    >
                        <div className="absolute -top-1 -left-2 w-4 h-4 bg-primary rounded-full" />
                    </motion.div>
                </div>
            </div>

            {/* Selected span preview */}
            <AnimatePresence>
                {selectedSpan && (
                    <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: 'auto', opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        className="border-t border-border bg-card overflow-hidden"
                    >
                        <div className="p-4">
                            <div className="flex items-center justify-between mb-2">
                                <h3 className="font-semibold">{selectedSpan.name}</h3>
                                <button
                                    onClick={() => setSelectedSpan(null)}
                                    className="text-muted-foreground hover:text-foreground"
                                >
                                    ×
                                </button>
                            </div>
                            <div className="grid grid-cols-4 gap-4 text-sm">
                                <div>
                                    <span className="text-muted-foreground">Duration</span>
                                    <p className="font-mono">{selectedSpan.durationMs.toFixed(2)}ms</p>
                                </div>
                                <div>
                                    <span className="text-muted-foreground">Type</span>
                                    <p className="capitalize">{getSpanType(selectedSpan)}</p>
                                </div>
                                <div>
                                    <span className="text-muted-foreground">Status</span>
                                    <p>{selectedSpan.status}</p>
                                </div>
                                <div>
                                    <span className="text-muted-foreground">Span ID</span>
                                    <p className="font-mono text-xs">{selectedSpan.spanId.slice(0, 16)}...</p>
                                </div>
                            </div>
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>
        </div>
    );
}
