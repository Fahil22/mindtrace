import { TraceList } from '@/components/TraceList';
import { Header } from '@/components/Header';

export default function HomePage() {
    return (
        <main className="flex min-h-screen flex-col">
            <Header />
            <div className="flex-1 container mx-auto px-4 py-6">
                <div className="mb-6">
                    <h1 className="text-3xl font-bold bg-gradient-to-r from-blue-400 via-purple-400 to-pink-400 bg-clip-text text-transparent">
                        Agent Traces
                    </h1>
                    <p className="text-muted-foreground mt-1">
                        Explore AI agent thoughts, actions, and observations
                    </p>
                </div>
                <TraceList />
            </div>
        </main>
    );
}
