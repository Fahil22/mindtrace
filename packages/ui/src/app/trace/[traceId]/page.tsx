import { notFound } from 'next/navigation';
import { TimelineScrubber } from '@/components/TimelineScrubber';
import { SpanDetails } from '@/components/SpanDetails';

interface TracePageProps {
    params: {
        traceId: string;
    };
}

async function getTraceTimeline(traceId: string) {
    const apiUrl = process.env.MINDTRACE_SERVER_URL || 'http://localhost:8000';

    try {
        const res = await fetch(`${apiUrl}/api/traces/${traceId}/timeline`, {
            cache: 'no-store',
        });

        if (!res.ok) {
            return null;
        }

        return res.json();
    } catch (error) {
        console.error('Failed to fetch trace:', error);
        return null;
    }
}

export default async function TracePage({ params }: TracePageProps) {
    const timeline = await getTraceTimeline(params.traceId);

    if (!timeline) {
        notFound();
    }

    return (
        <main className="flex flex-col h-screen">
            {/* Header */}
            <header className="border-b border-border px-4 py-3 flex items-center justify-between">
                <div className="flex items-center gap-4">
                    <a href="/" className="text-muted-foreground hover:text-foreground transition-colors">
                        ← Back
                    </a>
                    <h1 className="text-lg font-semibold">
                        Trace: <code className="text-primary">{params.traceId.slice(0, 16)}...</code>
                    </h1>
                </div>
                <div className="text-sm text-muted-foreground">
                    {timeline.spans?.length || 0} spans • {timeline.timeline?.durationMs?.toFixed(2)}ms
                </div>
            </header>

            {/* Main content */}
            <div className="flex-1 flex overflow-hidden">
                {/* Timeline */}
                <div className="flex-1 flex flex-col">
                    <TimelineScrubber
                        spans={timeline.spans || []}
                        timeline={timeline.timeline}
                        traceId={params.traceId}
                    />
                </div>

                {/* Span details panel */}
                <aside className="w-96 border-l border-border overflow-y-auto">
                    <SpanDetails />
                </aside>
            </div>
        </main>
    );
}
